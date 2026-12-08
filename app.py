import asyncio
import json
import os
from datetime import datetime

import httpx
import nh3
from markdown_it import MarkdownIt
from dotenv import load_dotenv
from flask import Flask, Response, abort, flash, render_template, redirect, send_from_directory, url_for, request
from flask_wtf.csrf import CSRFProtect
from markupsafe import Markup
from werkzeug.security import check_password_hash, generate_password_hash

from software_factory import (
    assessment, config, dev_changes, evidence, factory_log, home, linear, metrics, plan_questions, pull_requests,
    reproduction, store,
)
from software_factory import run_transcript as transcripts
from software_factory.environment import branch_name
from software_factory.overlap import overlaps

load_dotenv()
# Requests, and the traceback of any page that fails, also go to web.log
factory_log.setup("web")

app = Flask(__name__)
app.config["SECRET_KEY"] = os.getenv("FLASK_SECRET_KEY")
app.config["SESSION_COOKIE_SAMESITE"] = "Lax"
CSRFProtect(app)
# Pages draw statuses and ages the way the home page does
app.add_template_filter(home.ago, "ago")
app.add_template_global(home.look, "look")
app.add_template_filter(metrics.duration, "duration")
app.add_template_global(linear.NAME, "tracker")


def _load_users(spec: str) -> dict[str, str]:
    """Parse SF_USERS, "name:hash,name:hash", where each hash comes from generate_password_hash."""
    users = {}
    for entry in filter(None, (e.strip() for e in spec.split(","))):
        name, _, password_hash = entry.partition(":")
        users[name] = password_hash
    return users


USERS = _load_users(os.getenv("SF_USERS", ""))
# Checked for unknown users too, so a wrong name takes as long as a wrong password
_DUMMY_HASH = generate_password_hash("unused")

@app.context_processor
def worker_pause():
    # The worker holds off while a rate limit is in force; every page says until when
    until = store.paused_until()
    return {"paused_until": datetime.fromtimestamp(until).strftime("%H:%M") if until else None}


# CommonMark, as agents write it: a list may follow a paragraph line directly, and nested
# lists indent by two spaces. Tables and strikethrough as in GitHub's flavour.
_MARKDOWN = MarkdownIt("commonmark").enable(["table", "strikethrough"])


def render_md(text: str) -> Markup:
    # issue.md holds QA text and users' chat messages, and Markdown passes raw HTML
    # through, so strip anything that could run script before marking it safe
    return Markup(nh3.clean(_MARKDOWN.render(text)))


# Agents write their messages, plans and reports in Markdown
app.add_template_filter(render_md, "md")


def _read(issue_id: str, name: str) -> str | None:
    path = store.issue_dir(issue_id) / name
    return path.read_text(encoding="utf-8") if path.exists() else None


def _issue_or_404(issue_id: str):
    issue = store.get_issue(issue_id)
    if issue is None:
        abort(404)
    return issue


@app.before_request
def require_login():
    # Fail closed: approving starts an agent that commits and pushes code
    if not USERS or not app.config["SECRET_KEY"]:
        return Response("Set SF_USERS and FLASK_SECRET_KEY in .env", 503)
    auth = request.authorization
    if auth and auth.type == "basic":
        password_hash = USERS.get(auth.username or "", _DUMMY_HASH)
        if check_password_hash(password_hash, auth.password or "") and auth.username in USERS:
            return None
    return Response(
        "Login required", 401, {"WWW-Authenticate": 'Basic realm="Software Factory"'}
    )


@app.route("/")
def issue_home():
    issues = store.list_issues()
    failures = home.deploy_failures(issues)
    return render_template(
        "issue_list.html",
        issues=issues,
        groups=home.build_groups(issues, failures=failures),
        failed_deploys=home.failed_deploys(failures),
        build_url=pull_requests.build_url,
        load=home.load(issues),
        activity=home.activity(),
        todo_state=config.LINEAR_TODO_STATE,
        bug_label=config.LINEAR_BUG_LABEL,
    )

@app.route("/api/attention")
def attention():
    # Issues waiting on a person; the page polls this to raise browser notifications
    items = [
        {
            "key": f"{i['id']}:{i['status']}",
            "status": i["status"],
            "identifier": i["identifier"],
            "title": i["title"],
            "reason": i["needs_attention_reason"],
            "url": url_for("issue_detail", issue_id=i["id"]),
        }
        for i in store.list_issues()
        if i["status"] in (store.PLAN_READY, store.NEEDS_ATTENTION)
    ]
    return {"issues": items}


METRIC_WINDOWS = (7, 30, 90)


@app.route("/metrics")
def factory_metrics():
    days = request.args.get("days", 30, type=int)
    if days not in METRIC_WINDOWS:
        days = 30
    return render_template("metrics.html", m=metrics.summary(days), windows=METRIC_WINDOWS)


@app.route("/issue/<issue_id>/plan")
def issue_detail(issue_id):
    issue = _issue_or_404(issue_id)
    plan = _read(issue_id, "plan.md")
    actions = store.allowed_actions(issue)
    events = store.events(issue_id)
    runs = store.runs(issue_id)
    ws = store.issue_dir(issue_id)
    repro = reproduction.load(ws)
    # Only a fix plan is sized; findings with nothing to fix keep whatever an earlier plan left
    sized = assessment.load(ws) if repro and repro["status"] not in reproduction.NO_FIX else None
    # The implementer's checks, once it has recorded them; until then nothing counts as verification
    verified = evidence.verification(ws) is not None
    checks = evidence.table(ws, for_pr=False) if verified else None

    return render_template(
        "issue_detail.html",
        issue=issue,
        html_content=render_md(plan) if plan else None,
        actions=actions,
        # Only worth the git calls while the plan can still be approved
        overlaps=overlaps(issue) if "approve" in actions else [],
        dev_moved=dev_changes.summary(issue) if "refresh" in actions else None,
        runs=runs,
        # A planning run that saved its plan ends the way the CLI reports an error
        outcomes={r["id"]: transcripts.outcome(r, events) for r in runs},
        # Runs from before transcripts were kept have none
        transcripts={r["id"] for r in runs if factory_log.transcript_path(issue_id, r["id"], r["phase"]).exists()},
        events=events,
        flow=home.flow(issue, events),
        pr=_pull_request(issue),
        repro=repro,
        no_fix=bool(repro) and repro["status"] in reproduction.NO_FIX,
        reviewer_ask=render_md(repro["reviewer_ask"]) if repro and (repro.get("reviewer_ask") or "").strip() else None,
        sized=sized,
        kind_label=assessment.KIND_LABELS.get(sized["kind"]) if sized else None,
        sizes=assessment.SIZES,
        verified=verified,
        verification=render_md(checks) if checks else None,
        questions=plan_questions.load(ws),
        # The question the planner is answering now, shown until its answer is recorded
        open_question={"question": issue["pending_feedback"], "asked_by": plan_questions.asked_by(events)}
        if issue["status"] in (store.ASK_QUEUED, store.ASKING) else None,
        verification_shots=evidence.screenshots(ws, evidence.VERIFICATION) if verified else [],
        reproduction_shots=evidence.screenshots(ws, evidence.REPRODUCTION),
        repro_look=REPRODUCTION_LOOK.get(repro["status"]) if repro else None,
        # A chat bug can be replayed, so anything else is weaker evidence
        replay_missing=plan is not None and (ws / "conversation.json").exists()
        and (repro is None or repro.get("method") != "replay"),
        linear_writeback=config.LINEAR_WRITEBACK,
        clarification_label=config.LINEAR_CLARIFICATION_LABEL,
        base_branch=config.BASE_BRANCH,
    )


REPRODUCTION_LOOK = {
    reproduction.REPRODUCED: ("done", "reproduced"),
    reproduction.NOT_REPRODUCED: ("attn", "not reproduced"),
    reproduction.WORKS_AS_DESIGNED: ("ship", "works as designed"),
    reproduction.NOT_ATTEMPTED: ("ship", "not attempted"),
}

MERGED_STATUSES = frozenset({store.MERGED, store.DEPLOY_PENDING, store.DEPLOYED})


def _pull_request(issue) -> dict | None:
    """The PR card: what the worker opened, with the root cause and fix it reported."""
    if not issue["pr_url"]:
        return None
    report = _read(issue["id"], "report.md")
    summary = _read(issue["id"], "qa.json")
    qa = json.loads(summary) if summary else {}
    return {
        "url": issue["pr_url"],
        "number": issue["pr_id"],
        "title": f"{issue['identifier']}: {issue['title']}".rstrip(": "),
        # The worker opens PRs as drafts; a person marks them ready and merges
        "state": "merged" if issue["status"] in MERGED_STATUSES else "draft",
        "branch": branch_name(issue["identifier"]),
        "base": config.BASE_BRANCH,
        "root_cause": qa.get("root_cause"),
        "fix": qa.get("fix"),
        "checked": qa.get("checked"),
        "report": render_md(report) if report else None,
    }


@app.route("/issue/<issue_id>/issue_context")
def issue_context(issue_id):
    issue = _issue_or_404(issue_id)
    issue_ctx = _read(issue_id, "issue.md")

    return render_template(
        "issue_ctx_detail.html",
        issue=issue,
        html_content=render_md(issue_ctx) if issue_ctx else None,
    )


def _queue(issue_id: str, action: str, **fields):
    """Put the issue on the worker's queue for action; the worker runs it."""
    issue = _issue_or_404(issue_id)
    # Fields first, so the worker never claims the issue without them
    if action in store.allowed_actions(issue) and fields:
        store.set_fields(issue_id, **fields)
    # The status change claims the issue, so a second click can't queue it twice
    if action not in store.allowed_actions(issue) or not store.transition(
        issue_id, store.ACTION_QUEUES[action], expected=store.ACTIONS[action], actor=request.authorization.username
    ):
        flash(f"Can't {action} while the issue is {issue['status']}.")
    return redirect(url_for("issue_detail", issue_id=issue_id))


@app.route("/issue/<issue_id>/approve", methods=["POST"])
def approve_plan(issue_id: str):
    return _queue(
        issue_id,
        "approve",
        plan_reviewed_by=request.authorization.username,
        browser_check=int(request.form.get("browser_check") == "1"),
        # The planner's size unless the reviewer changed it; it picks the implementer's model and caps
        **({"size": request.form["size"]} if request.form.get("size") in assessment.SIZES else {}),
    )

@app.route("/issue/<issue_id>/rework-plan", methods=["POST"])
def rework_plan(issue_id: str):
    feedback = request.form.get("feedback", "").strip()
    return _queue(issue_id, "rework", plan_reviewed_by=request.authorization.username, pending_feedback=feedback)

@app.route("/issue/<issue_id>/ask-question", methods=["POST"])
def ask_question(issue_id: str):
    """Ask the planner about its plan; the plan stays as it is and comes back with the answer."""
    question = request.form.get("question", "").strip()
    if not question:
        _issue_or_404(issue_id)
        flash("Write the question before asking it.")
        return redirect(url_for("issue_detail", issue_id=issue_id))
    return _queue(issue_id, "ask", pending_feedback=question)

@app.route("/issue/<issue_id>/refresh-plan", methods=["POST"])
def refresh_plan(issue_id: str):
    return _queue(issue_id, "refresh")

@app.route("/issue/<issue_id>/retry", methods=["POST"])
def retry_triage(issue_id: str):
    return _queue(issue_id, "retry")

@app.route("/issue/<issue_id>/open-pr", methods=["POST"])
def open_pr(issue_id: str):
    return _queue(issue_id, "publish")

@app.route("/issue/<issue_id>/release", methods=["POST"])
def release_issue(issue_id: str):
    return _queue(issue_id, "release")

@app.route("/issue/<issue_id>/post-qa-question", methods=["POST"])
def post_qa_question(issue_id: str):
    """Post the planner's question or explanation for QA to Linear, as edited by the person who clicked."""
    _issue_or_404(issue_id)
    question = request.form.get("question", "").strip()
    if not question:
        flash("Write the comment before posting it.")
    elif not config.LINEAR_WRITEBACK:
        flash("Posting to Linear is off (SF_LINEAR_WRITEBACK=0).")
    else:
        try:
            reporter = asyncio.run(linear.comment_to_reporter(issue_id, question))
        except (linear.LinearError, httpx.HTTPError) as e:
            flash(f"Couldn't post the comment to Linear: {e}")
        else:
            actor = request.authorization.username
            if reporter is None:
                flash("The Linear issue has no reporter to mention, so the comment went without one.")
            # Off the review count, so new bugs aren't held up while QA answers. A follow-up
            # question, posted while already waiting, is only recorded.
            if not store.transition(
                issue_id, store.AWAITING_QA, expected={store.PLAN_READY}, actor=actor, reason=metrics.QA_QUESTION
            ):
                store.add_event(issue_id, metrics.QA_QUESTION, actor=actor)
            flash("Posted to Linear. When QA answers, send the answer as rework.")
            # The question is already posted, so a missing label is reported, not fatal
            label = config.LINEAR_CLARIFICATION_LABEL
            try:
                asyncio.run(linear.add_label(issue_id, label))
            except (linear.LinearError, httpx.HTTPError) as e:
                store.add_event(issue_id, f"Couldn't add the Linear label {label}: {e}", actor=actor)
                flash(f"Couldn't add the {label!r} label in Linear: {e}")
            else:
                store.add_event(issue_id, f"Linear label {label} added", actor=actor)
    return redirect(url_for("issue_detail", issue_id=issue_id))


def _run_or_404(issue_id: str, run_id: int):
    run = next((r for r in store.runs(issue_id) if r["id"] == run_id), None)
    if run is None:
        abort(404)
    path = factory_log.transcript_path(issue_id, run_id, run["phase"])
    if not path.exists():
        abort(404)
    return run, path


def _clock(iso: str | None) -> str:
    """'6 Nov, 08:20 UTC'"""
    if not iso:
        return ""
    moment = datetime.fromisoformat(iso)
    return f"{moment.day} {moment:%b}, {moment:%H:%M:%S} UTC"


@app.route("/issue/<issue_id>/runs/<int:run_id>/transcript")
def run_transcript(issue_id: str, run_id: int):
    """Everything an agent run did: what the agent said, each tool call and its result."""
    issue = _issue_or_404(issue_id)
    run, path = _run_or_404(issue_id, run_id)
    ws = store.issue_dir(issue_id)
    events = store.events(issue_id)
    transcript = transcripts.parse(path, ws)
    shots = {stage: evidence.screenshots(ws, stage) for stage in evidence.STAGES}
    images = {c.id: found for c in transcript["calls"] if (found := transcripts.evidence_image(c, ws, shots))}
    runs = store.runs(issue_id)
    return render_template(
        "run_transcript.html",
        issue=issue,
        run=run,
        t=transcript,
        outcome=transcripts.outcome(run, events),
        view="all" if request.args.get("view") == "all" else "steps",
        images=images,
        started=_clock(run["started_at"]),
        ended=_clock(run["ended_at"]),
        # Newest first, the way the issue page's history reads
        runs=[
            {"run": r, "outcome": transcripts.outcome(r, events),
             "has_transcript": factory_log.transcript_path(issue_id, r["id"], r["phase"]).exists()}
            for r in reversed(runs)
        ],
    )


@app.route("/issue/<issue_id>/runs/<int:run_id>/transcript.jsonl")
def run_transcript_raw(issue_id: str, run_id: int):
    """The transcript file as the worker wrote it, one JSON object per line."""
    _issue_or_404(issue_id)
    _, path = _run_or_404(issue_id, run_id)
    # Plain text, so the browser shows it rather than downloading it
    return send_from_directory(path.parent, path.name, mimetype="text/plain")


@app.route("/issue/<issue_id>/evidence/<stage>/<name>")
def evidence_file(issue_id: str, stage: str, name: str):
    """A screenshot an agent saved while reproducing the bug (stage "reproduction") or
    checking the fix ("verification")."""
    _issue_or_404(issue_id)
    # Only files the evidence module lists for that stage, so nothing else can be asked for
    path = evidence.screenshot_path(store.issue_dir(issue_id), stage, name)
    if path is None:
        abort(404)
    return send_from_directory(path.parent, path.name)
