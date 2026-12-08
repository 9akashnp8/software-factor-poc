"""Watch the PRs the factory opened: clean up after merges, send PRs that conflict with the
base branch, fail their build or get a reviewer's /factory command back to their agent, and
follow merged fixes to deployment."""

import logging
import re
from datetime import datetime, timedelta

import httpx

from software_factory import cleanup, config, deployments, factory_log, review_comments, store
from software_factory.environment import branch_name
from software_factory.utils import ado_time as _time, ssl_context

log = logging.getLogger(__name__)

# The project's API root; the repo API sits under it at /_apis/git/repositories/<repo>
ADO_PROJECT_API = config.ADO_REPO_API.split("/_apis/")[0] + "/_apis"
# Enough of a failed build's errors and logs for the agent to start from
MAX_BUILD_ERRORS = 20
MAX_FAILED_LOGS = 2
LOG_TAIL_LINES = 60
# The deploy run for a merge is queued around when the PR completes, not exactly after it
DEPLOY_QUEUE_SLACK = timedelta(minutes=5)
# Azure Pipelines prefixes every log line with its time
TIMESTAMP_RE = re.compile(r"^\d{4}-\d{2}-\d{2}T[\d:.]+Z ")


def build_url(build_id: int) -> str:
    """A pipeline run's page in Azure DevOps."""
    return f"{ADO_PROJECT_API.removesuffix('/_apis')}/_build/results?buildId={build_id}"


def ado_client() -> httpx.AsyncClient:
    return httpx.AsyncClient(
        auth=("", config.ado_pat()),
        params={"api-version": config.ADO_API_VERSION},
        verify=ssl_context(),
        timeout=30,
    )


async def get_pull_request(client: httpx.AsyncClient, pr_id: int) -> dict:
    result = await client.get(f"{config.ADO_REPO_API}/pullrequests/{pr_id}")
    result.raise_for_status()
    return result.json()


async def latest_build(client: httpx.AsyncClient, pr_id: int) -> dict | None:
    """The newest build of the PR's merge ref, which is what build validation runs."""
    result = await client.get(
        f"{ADO_PROJECT_API}/build/builds",
        params={"branchName": f"refs/pull/{pr_id}/merge", "$top": 1, "queryOrder": "queueTimeDescending"},
    )
    result.raise_for_status()
    builds = result.json()["value"]
    return builds[0] if builds else None


async def build_failure(client: httpx.AsyncClient, build_id: int) -> str:
    """The failed steps' error messages and log tails.

    The messages alone are usually "Bash exited with code '1'"; the test or lint output
    that explains it is at the end of the step's log.
    """
    result = await client.get(f"{ADO_PROJECT_API}/build/builds/{build_id}/timeline")
    result.raise_for_status()
    if not result.content:
        # A build that fails before any job runs (a YAML error, a full agent disk) has no
        # timeline; its errors are the build's validation results
        build = await client.get(f"{ADO_PROJECT_API}/build/builds/{build_id}")
        build.raise_for_status()
        messages = [
            f"- {v.get('message', '').strip()}"
            for v in build.json().get("validationResults") or []
            if v.get("result") == "error"
        ]
        return "Errors:\n" + ("\n".join(messages) or "(none reported)")
    failed = [r for r in result.json().get("records") or [] if r.get("result") == "failed"]
    errors = [
        f"- {record.get('name')}: {issue.get('message')}"
        for record in failed
        for issue in record.get("issues") or []
        if issue.get("type") == "error"
    ][:MAX_BUILD_ERRORS]
    sections = ["Errors:\n" + ("\n".join(errors) or "(none reported)")]

    # Jobs and phases repeat their tasks' logs; the task is where the output is
    tasks = [r for r in failed if r.get("type") == "Task" and (r.get("log") or {}).get("url")]
    for task in tasks[:MAX_FAILED_LOGS]:
        log = await client.get(task["log"]["url"])
        log.raise_for_status()
        tail = [TIMESTAMP_RE.sub("", line) for line in log.text.splitlines()[-LOG_TAIL_LINES:]]
        sections.append(f"End of the {task.get('name')} log:\n```\n" + "\n".join(tail) + "\n```")
    return "\n\n".join(sections)


async def set_description(client: httpx.AsyncClient, pr_id: int, description: str):
    result = await client.patch(f"{config.ADO_REPO_API}/pullrequests/{pr_id}", json={"description": description})
    result.raise_for_status()


def _commit(pr: dict, key: str) -> str | None:
    return (pr.get(key) or {}).get("commitId")


ABANDON_COMMENT = (
    "**Software Factory:** Abandoned: the issue was released in the factory, so this fix "
    "is no longer needed. Its branch is deleted."
)


async def abandon_pull_request(client: httpx.AsyncClient, pr_id: int):
    """Say why on the PR, then abandon it."""
    result = await client.post(
        f"{config.ADO_REPO_API}/pullRequests/{pr_id}/threads",
        # status 4 is closed: a note, not something for anyone to resolve
        json={"comments": [{"content": ABANDON_COMMENT, "commentType": 1}], "status": 4},
    )
    result.raise_for_status()
    result = await client.patch(f"{config.ADO_REPO_API}/pullrequests/{pr_id}", json={"status": "abandoned"})
    result.raise_for_status()


async def release(issue_id: str) -> bool:
    """Give up on the issue: abandon its PR if it's still open, delete its branch on origin
    and tear down what it holds. Linear is left as it is.

    A PR that merged before the release got to it is a real merge, so the issue is cleaned
    up as merged instead. Returns whether the teardown finished.
    """
    issue = store.get_issue(issue_id)
    if issue["pr_id"] is None:
        return await cleanup.release(issue_id)
    async with ado_client() as client:
        pr = await get_pull_request(client, issue["pr_id"])
        # A PR id that points at another branch is a bug somewhere: touch neither
        ours = f"refs/heads/{branch_name(issue['identifier'])}"
        if pr.get("sourceRefName") != ours:
            raise RuntimeError(
                f"PR {issue['pr_id']} is from {pr.get('sourceRefName')}, not {ours}; "
                "left it and its branch alone"
            )
        if pr["status"] == "completed":
            store.add_event(issue_id, f"Not released: PR {issue['pr_id']} merged first")
            return await cleanup.cleanup_after_merge(issue_id, _commit(pr, "lastMergeCommit"), pr.get("closedDate"))
        if pr["status"] == "active":
            await abandon_pull_request(client, issue["pr_id"])
            store.add_event(issue_id, f"PR {issue['pr_id']} abandoned")
    # Nothing else uses the branch once its PR is abandoned. Delete it only at the commit
    # the PR last had; without one, keep it
    tip = _commit(pr, "lastMergeSourceCommit")
    if tip is None:
        store.add_event(issue_id, f"Kept {ours} on origin: PR {issue['pr_id']} doesn't say which commit it had")
    return await cleanup.release(issue_id, remote_tip=tip)


async def check_pull_request(client: httpx.AsyncClient, issue) -> str | None:
    """Act on one PR's state. Returns what was done, for the log."""
    pr = await get_pull_request(client, issue["pr_id"])
    if pr["status"] == "completed":
        # The merge commit is what the deploy pipeline builds; closedDate is when it landed
        await cleanup.cleanup_after_merge(issue["id"], _commit(pr, "lastMergeCommit"), pr.get("closedDate"))
        return "merged"
    if pr["status"] == "abandoned":
        store.transition(issue["id"], store.NEEDS_ATTENTION, reason="The PR was abandoned in Azure DevOps")
        return "abandoned"
    # Waiting for its agent already; only a merge or an abandon changes that
    if issue["status"] != store.PR_OPENED:
        return None

    source, target = _commit(pr, "lastMergeSourceCommit"), _commit(pr, "lastMergeTargetCommit")
    if pr.get("mergeStatus") == "conflicts":
        # The same pair of commits conflicts the same way; act on each pair once
        key = f"{source}:{target}"
        if key != issue["pr_conflict_key"]:
            store.queue_update(
                issue["id"],
                f"Azure DevOps reports merge conflicts between this branch and {config.BASE_BRANCH}.",
                pr_conflict_key=key,
            )
            return "conflicts"
        return None

    try:
        if outcome := await check_build(client, issue, source):
            return outcome
    except httpx.HTTPStatusError as e:
        if "/_apis/build/" not in e.request.url.path or e.response.status_code not in (401, 403):
            raise
        log.warning(
            "Can't read PR %s's builds. Failed builds go unnoticed until AZURE_DEVOPS_PAT has "
            "the Build (Read) scope.",
            issue["pr_id"],
        )
    return await review_comments.check(client, issue)


async def check_build(client: httpx.AsyncClient, issue, source: str | None) -> str | None:
    """Send the PR back if the newest build of its current commit failed and is new to us."""
    build = await latest_build(client, issue["pr_id"])
    if not build or build.get("status") != "completed" or build.get("result") != "failed":
        return None
    if build["id"] == issue["pr_build_id"]:
        return None
    # A build of an older push says nothing about the branch as it is now. Not every server
    # reports the built commit; there, acting once per build id is what keeps a failure
    # from being sent back again after the agent pushed its fix.
    built_sha = (build.get("triggerInfo") or {}).get("pr.sourceSha")
    if built_sha and source and built_sha != source:
        return None
    details = await build_failure(client, build["id"])
    link = ((build.get("_links") or {}).get("web") or {}).get("href", "")
    store.queue_update(issue["id"], f"The PR build failed: {link}\n\n{details}", pr_build_id=build["id"])
    return "build failed"


def failure_reason(details: str) -> str:
    """One line saying why a build failed, from build_failure's text.

    Its error list starts with whatever the step wrote to stderr (Docker's progress lines,
    for one), so the explanation is the log's last ERROR line, or failing that the last
    error message.
    """
    lines = [line.removeprefix("##[error]").strip() for line in details.splitlines()]
    reason = next((line for line in reversed(lines) if "ERROR:" in line), None)
    if reason is None:
        errors = [line[2:].strip() for line in lines if line.startswith("- ") and line[2:].strip()]
        reason = errors[-1] if errors else "no error reported"
    return reason.rstrip(".")[:300]


async def deploy_runs(client: httpx.AsyncClient, since: datetime) -> list[dict]:
    """Runs of the deploy pipeline on the base branch queued from since on, oldest first."""
    result = await client.get(
        f"{ADO_PROJECT_API}/build/builds",
        params={
            "definitions": config.DEPLOY_PIPELINE_ID,
            "branchName": f"refs/heads/{config.BASE_BRANCH}",
            "minTime": since.isoformat(),
            "queryOrder": "queueTimeAscending",
            "$top": 50,
        },
    )
    result.raise_for_status()
    return result.json()["value"]


async def check_deploy(client: httpx.AsyncClient, issue) -> str | None:
    """Move a merged issue on once a deploy has shipped it. Returns what was done, for the log.

    The pipeline runs once per merge, so the fix ships with its merge commit's run or any
    later one: a failed run of ours is superseded by the next that succeeds.
    """
    merged_at = _time(issue["merged_at"])
    if merged_at is None:
        return None
    # The run for the merge commit is queued as the PR completes, give or take a little
    runs = await deploy_runs(client, merged_at - DEPLOY_QUEUE_SLACK)
    ours = [
        run for run in runs
        if run.get("sourceVersion") == issue["merge_commit"] or (_time(run.get("queueTime")) or merged_at) >= merged_at
    ]
    for run in ours:
        if run.get("status") != "completed":
            continue
        if run.get("result") == "succeeded":
            if store.transition(issue["id"], store.DEPLOYED, expected={store.DEPLOY_PENDING}):
                store.add_event(issue["id"], f"Deployed by build {run['id']}")
                await deployments.announce(issue["id"], run)
            return f"deployed by build {run['id']}"
        if run["id"] > (issue["deploy_build_seen"] or 0):
            details = await build_failure(client, run["id"])
            reason = failure_reason(details)
            store.add_event(issue["id"], f"Deploy build {run['id']} failed: {reason}. Waiting for the next deploy.")
            store.set_fields(issue["id"], deploy_build_seen=run["id"])
    return None


async def retry_cleanups():
    """Finish teardowns that failed after a merge: the issue holds its slot until they do."""
    for status in (store.MERGED, store.DEPLOY_PENDING, store.DEPLOYED):
        for issue in store.list_issues(status):
            if issue["slot"] is not None:
                await cleanup.teardown(issue["id"], None, "PR merged", delete_remote=True, flag=False)


async def check_pull_requests():
    """Check every PR the factory opened that isn't merged yet, and every merged fix that
    isn't deployed yet."""
    await retry_cleanups()
    issues = [
        issue
        for status in (store.PR_OPENED, store.UPDATE_QUEUED)
        for issue in store.list_issues(status)
        if issue["pr_id"] is not None
    ]
    awaiting_deploy = store.list_issues(store.DEPLOY_PENDING) if config.DEPLOY_PIPELINE_ID else []
    if not issues and not awaiting_deploy:
        return
    try:
        client = ado_client()
    except RuntimeError as e:
        log.warning("Can't check PRs: %s", e)
        return
    async with client:
        for issue in issues:
            with factory_log.issue_context(issue["identifier"], "pr-check"):
                try:
                    if outcome := await check_pull_request(client, issue):
                        log.info("PR %s %s", issue["pr_id"], outcome)
                except httpx.HTTPError as e:
                    log.warning("Couldn't check PR %s: %s", issue["pr_id"], e)
        for issue in awaiting_deploy:
            with factory_log.issue_context(issue["identifier"], "deploy-check"):
                try:
                    if outcome := await check_deploy(client, issue):
                        log.info("%s", outcome)
                except httpx.HTTPError as e:
                    log.warning("Couldn't check its deploy: %s", e)
