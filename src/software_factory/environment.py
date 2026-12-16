"""Each issue's worktree and its slot: the target's own ports, database and so on.

What a slot consists of, and how it is set up, is the target profile's.
"""

import os
import shutil
import stat
import subprocess
import threading
from pathlib import Path

import psutil

from software_factory import config, store
from software_factory.target import SetupStep
from software_factory.targets import TARGET

# Two jobs adding worktrees to one repository at once can trip over git's locks
_worktree_lock = threading.Lock()


class ProvisioningError(RuntimeError):
    pass


def worktree_path(identifier: str) -> Path:
    return config.WORKTREE_DIR / identifier


def branch_name(identifier: str) -> str:
    return f"fix/{identifier}"


def slot_env(slot: int, identifier: str) -> dict[str, str]:
    """The environment an issue's agents and provisioning run with."""
    env = TARGET.slot_env(slot, identifier)
    # Agents inherit the factory's environment; options.env entries override it
    env.update({name: "" for name in config.FACTORY_SECRETS})
    return env


def agent_env(issue) -> dict[str, str]:
    if issue["slot"] is None:
        raise ProvisioningError(f"{issue['identifier']} has no slot")
    return {
        **slot_env(issue["slot"], issue["identifier"]),
        # The workspace (reproduction.json, replays, evidence) is outside the worktree
        "SF_WORKSPACE": str(store.issue_dir(issue["id"])),
        **TARGET.tools(worktree_path(issue["identifier"])),
    }


def stop_servers(slot: int) -> list[int]:
    """Stop whatever listens on the slot's ports: servers an agent left running.

    They keep the ports taken and, on Windows, files in the worktree open, so it can't be
    removed. Kills each listener's whole process tree. Returns the pids stopped.
    """
    ports = TARGET.slot_ports(slot)
    listeners = {
        c.pid
        for c in psutil.net_connections(kind="inet")
        if c.status == psutil.CONN_LISTEN and c.laddr and c.laddr.port in ports and c.pid
    }
    stopped = []
    for pid in listeners - {os.getpid()}:
        try:
            process = psutil.Process(pid)
            tree = [*process.children(recursive=True), process]
        except psutil.NoSuchProcess:
            continue
        for p in tree:
            try:
                p.kill()
                stopped.append(p.pid)
            except psutil.NoSuchProcess:
                pass
        psutil.wait_procs(tree, timeout=10)
    return stopped


def _inside(path: str | None, root: str) -> bool:
    if not path:
        return False
    path = os.path.normcase(os.path.abspath(path))
    return path == root or path.startswith(root + os.sep)


def stop_worktree_processes(worktree: Path) -> list[int]:
    """Stop every process running from the worktree or in it, with its whole tree.

    For a teardown only: an issue still being worked runs its agent there too. stop_servers
    finds a dev server by its port, but an orphan of one doesn't listen: a uvicorn --reload
    worker whose reloader died holds the .venv's fastapi.exe open and listens on nothing,
    so on Windows the worktree can't be deleted. Returns the pids stopped.
    """
    root = os.path.normcase(os.path.abspath(worktree))
    tree = {}
    for process in psutil.process_iter(["pid", "exe", "cwd"]):
        if process.pid == os.getpid():
            continue
        if _inside(process.info["exe"], root) or _inside(process.info["cwd"], root):
            try:
                for p in [*process.children(recursive=True), process]:
                    tree.setdefault(p.pid, p)
            except psutil.NoSuchProcess:
                continue
    tree.pop(os.getpid(), None)
    stopped = []
    for p in tree.values():
        try:
            p.kill()
            stopped.append(p.pid)
        except psutil.NoSuchProcess:
            pass
    psutil.wait_procs(list(tree.values()), timeout=10)
    return stopped


def _git(*args: str) -> subprocess.CompletedProcess:
    return subprocess.run(["git", "-C", str(config.TARGET_REPO), *args], check=True, capture_output=True, text=True)


def force_rmtree(path: Path):
    """Delete a directory tree, read-only files (git objects, .venv) included."""

    def clear_readonly(func, failed_path, _exc):
        os.chmod(failed_path, stat.S_IWRITE)
        func(failed_path)

    shutil.rmtree(path, onexc=clear_readonly)


def _add_worktree(identifier: str, path: Path):
    """Branch from the remote tip so the fix starts on the latest base. Fetching leaves the
    main checkout's working tree and local branches untouched."""
    branch = branch_name(identifier)
    base = f"origin/{config.BASE_BRANCH}"
    _git("fetch", "origin", config.BASE_BRANCH)
    # Whatever an earlier worktree of this issue left must not be mistaken for a live one
    _git("worktree", "prune")
    if path.exists():
        # A removal that failed part-way (a locked .venv, say) leaves the untracked files
        # behind with no .git: git doesn't know the directory, and uv, finding no workspace
        # root in it, runs in the target repo's workspace that the directory sits inside.
        force_rmtree(path)
    if _git("branch", "--list", branch).stdout.strip() and _git("rev-list", "--count", f"{base}..{branch}").stdout.strip() != "0":
        # Commits of an earlier attempt that never merged: carry on from them
        _git("worktree", "add", str(path), branch)
    else:
        # A new issue, or a branch already merged: (re)start it at the base's tip
        _git("worktree", "add", "-B", branch, str(path), base)


def fetch_base():
    """Fetch origin's base branch into the target repo; its worktrees share the ref."""
    with _worktree_lock:
        _git("fetch", "origin", config.BASE_BRANCH)


def _setup_step(step: str, args: list[str], cwd: Path, env: dict[str, str]):
    try:
        subprocess.run(args, cwd=cwd, env=env, check=True, capture_output=True, text=True, timeout=900)
    except subprocess.CalledProcessError as e:
        output = (e.stderr or e.stdout or "").strip()
        raise ProvisioningError(f"{step} failed: {output[-1500:]}") from e
    except subprocess.TimeoutExpired as e:
        raise ProvisioningError(f"{step} timed out") from e


def _startable(step: SetupStep) -> list[str]:
    program, *args = step.command
    found = shutil.which(program)
    if found is None:
        raise ProvisioningError(f"{step.name} failed: {program} isn't installed")
    # A .cmd script (npm on Windows) starts only by its full path
    return [found if Path(found).suffix.lower() in (".cmd", ".bat") else program, *args]


def provision(worktree: Path, env: dict[str, str]) -> list[str]:
    """Set the slot up with the target's setup steps.

    A required step that fails is raised: nothing runs without it. An optional one is
    returned as a problem instead, and the issue goes on.
    """
    run_env = {**os.environ, **env}
    # The factory's virtualenv isn't the worktree's
    run_env.pop("VIRTUAL_ENV", None)
    problems = []
    for step in TARGET.setup:
        try:
            _setup_step(step.name, _startable(step), worktree / step.cwd, run_env)
        except ProvisioningError as e:
            if step.required:
                raise
            problems.append(str(e))
    return problems


def prepare_worktree(issue) -> Path:
    """The issue's worktree, created and its slot set up on first use."""
    identifier = issue["identifier"]
    path = worktree_path(identifier)
    with _worktree_lock:
        # A live worktree has a .git file; a directory without one is a leftover
        if not (path / ".git").exists():
            _add_worktree(identifier, path)

    marker = store.issue_dir(issue["id"]) / ".provisioned"
    if not marker.exists():
        for name in TARGET.copied_files:
            source = config.TARGET_REPO / name
            if source.exists() and not (path / name).exists():
                shutil.copyfile(source, path / name)
        for problem in provision(path, agent_env(issue)):
            store.add_event(issue["id"], f"Slot setup: {problem}")
        marker.parent.mkdir(parents=True, exist_ok=True)
        marker.write_text(identifier, encoding="utf-8")
    return path
