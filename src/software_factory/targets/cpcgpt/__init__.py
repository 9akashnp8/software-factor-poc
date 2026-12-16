"""CPCGPT's chat platform (cpc-agentic-workplace-platform): the first target.

slot.py is how a slot of it is set up and removed, replay_turn.py is the script agents
replay a chat turn with, and the prompt parts below are what agents are told about it.
"""

from software_factory.target import Target
from software_factory.targets.cpcgpt import slot

UNDERSTAND = """\
2 For conversation/agent related bugs:
  2.1 The Langfuse trace of the entire conversation is provided in <bug_context>
  2.2 Explain why the agent answered as it did: routing, the standalone query rewrite,
   tool calls and results, or the prompt."""

REPRODUCE = """\
  - a chat answer: replay the failing turn with `$SF_REPLAY --turn N --label before`
  - anything else: a failing test, the app in the browser (the Playwright tools), or a
    call to the api"""

RUNNING = """\
Your worktree has a slot of its own: its ports, database and Redis queue are already set in
your environment. To run the app, follow docs/agents/running-the-app.md. The api reads its
model keys and other settings from the worktree's .env, so they aren't in your environment.
The web app's test account is in AWP_TEST_USERNAME and AWP_TEST_PASSWORD (AWP_TEST_APPROVER_*
for a policy approver); never write their values anywhere."""

RULES = """\
Prompts named like awp/... are managed in Langfuse, not in this repo. If the fix is a
prompt change, write the prompt's full new system message, in Langfuse's template syntax
({{variable}}), to prompt-changes/<prompt-name>.md (prompt-changes/awp/classifier.md for
awp/classifier) and report it. $SF_REPLAY uses it in place of Langfuse's, and so does the
api started with PROMPT_OVERRIDE_DIR=prompt-changes. Do not edit prompts in Langfuse."""

REPLAY_HINT = """To reproduce it, replay a turn of this conversation against your worktree's code:
`$SF_REPLAY --turn N --label before`. It sends that turn's question with the history before
it (trimmed as production does), 3 times, and saves the answers to replays/ in the workspace.
The turns are in {path}; turn {turn} looks like the failing one. Fixtures stand in for ERP,
so answers that depend on one employee's real data may not reproduce. Prompt fixes in
prompt-changes/ are used in place of Langfuse's."""

MERGE_STEPS = (
    """If both sides added Alembic migrations, run `uv run alembic heads` in apps/api. With more
   than one head, add a merge migration (`uv run alembic merge heads -m "merge heads"`).""",
)

TARGET = Target(
    product="CPCGPT's chat platform",
    slot_env=slot.slot_env,
    slot_ports=slot.slot_ports,
    tools=slot.tools,
    # .env is untracked, so a new worktree has none
    copied_files=(".env",),
    setup=slot.SETUP,
    teardown=slot.TEARDOWN,
    chat_label="cpcgpt-chat",
    understand=UNDERSTAND,
    reproduce=REPRODUCE,
    running=RUNNING,
    rules=RULES,
    replay_hint=REPLAY_HINT,
    log_notes="Each line starts with the service that logged it: [api], [worker] or [beat].",
    browser_start=(
        "start the api and the web app (docs/agents/running-the-app.md), sign in with the test account"
    ),
    merge_steps=MERGE_STEPS,
)
