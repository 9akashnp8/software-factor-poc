"""A target profile: what the factory has to be told about the codebase it fixes.

The pipeline (reproduce, plan, approve, implement, verify, open a PR) is the same for any
codebase. How to run this one, what a slot of it consists of, how its bugs are reproduced
and what its agents must know are not, and they live in one profile under
software_factory/targets/. SF_TARGET names the profile to use.
"""

from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class SetupStep:
    """One command that sets a new worktree's slot up, run with the slot's environment."""

    name: str
    command: tuple[str, ...]
    # Where it runs, relative to the worktree
    cwd: str = ""
    # A required step that fails stops the issue; an optional one is noted on it
    required: bool = True


@dataclass(frozen=True)
class TeardownStep:
    """One thing to remove when an issue is done, besides its worktree and branch."""

    # Finishes "cleanup failed at ...": "dropping the databases"
    name: str
    # Takes the issue's identifier and its slot. Must be safe to repeat.
    run: Callable[[str, int | None], None]
    # Skipped for an issue that holds no slot
    needs_slot: bool = False


@dataclass(frozen=True)
class Target:
    # How the prompts name it: "You fix bugs in <product>"
    product: str

    # The slot: what one issue's copy of the app runs with
    # The app's own variables for a slot, by slot number and issue identifier
    slot_env: Callable[[int, str], dict[str, str]]
    # The ports its servers listen on, so ones an agent left running can be stopped
    slot_ports: Callable[[int], set[int]]
    # Commands agents get as variables ($SF_REPLAY), by worktree
    tools: Callable[[Path], dict[str, str]]
    # Untracked files a new worktree needs from the main checkout
    copied_files: tuple[str, ...]
    setup: tuple[SetupStep, ...]
    teardown: tuple[TeardownStep, ...]

    # Triage: the tracker label of a bug with a recorded conversation to fetch and replay
    chat_label: str | None

    # Prompt parts. Each is whole lines of the prompt it goes into.
    # Step 2 of the planner's workflow, with its number: how to read <bug_context>
    understand: str
    # The ways to reproduce a bug, as the bullets under step 3
    reproduce: str
    # How to run the app in a slot, and its test accounts
    running: str
    # Rules of this codebase the agents can't see from the code
    rules: str
    # Follows a chat bug's <bug_context>; takes {path} (replay.json) and {turn} (the failing one)
    replay_hint: str
    # What the lines of the app's logs look like
    log_notes: str
    # How to get to the point where the browser can walk through the bug; starts lower-case
    browser_start: str
    # Extra steps when the base branch is merged into a PR's branch, after conflicts are resolved
    merge_steps: tuple[str, ...]
