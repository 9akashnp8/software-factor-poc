"""A slot of CPCGPT: ports, a database and a Redis queue of its own.

The variables are the ones the target repo reads for running several worktrees at once
(docs/agents/running-the-app.md there).
"""

import os
import re
from pathlib import Path

import psycopg
import redis
from dotenv import dotenv_values
from psycopg import sql

from software_factory import config
from software_factory.target import SetupStep, TeardownStep

REPLAY_SCRIPT = Path(__file__).with_name("replay_turn.py")


def database_name(identifier: str) -> str:
    return "app_" + re.sub(r"[^a-z0-9]+", "_", identifier.lower()).strip("_")


def slot_env(slot: int, identifier: str) -> dict[str, str]:
    web_port = config.SLOT_WEB_PORT_BASE + slot
    env = {
        "API_PORT": str(config.SLOT_API_PORT_BASE + slot),
        "WEB_PORT": str(web_port),
        "WEB_ORIGIN": f"http://localhost:{web_port}",
        "API_DATABASE_DB_NAME": database_name(identifier),
        "REDIS_DB": str(slot + 1),
        # uv's bundled certificates don't include the proxy's CA; the system store does
        "UV_SYSTEM_CERTS": os.environ.get("UV_SYSTEM_CERTS", "1"),
    }
    if config.SLOT_ERP_MOCK:
        # Overrides the worktree's .env, which pydantic-settings reads after the environment
        env["CPC_ERP_MOCK_ENABLED"] = "true"
    return env


def slot_ports(slot: int) -> set[int]:
    return {config.SLOT_API_PORT_BASE + slot, config.SLOT_WEB_PORT_BASE + slot}


def replay_command(worktree: Path) -> str:
    """$SF_REPLAY: the replay script, run in the worktree's environment rather than the factory's."""
    return (
        f'uv run --all-packages --project "{worktree}" python "{REPLAY_SCRIPT}" --worktree "{worktree}"'
    )


def tools(worktree: Path) -> dict[str, str]:
    return {"SF_REPLAY": replay_command(worktree)}


# The target is a uv workspace: psycopg and the shared package belong to its members,
# which a plain `uv run` at the root doesn't install (its bootstrap runs
# `uv sync --all-packages`). This also gives the agent a complete .venv.
UV = ("uv", "run", "--all-packages")

# As the target's own commands would. The database and its migrations are needed for
# anything to run. Seeding (policy questions) and the web app's packages (the browser)
# aren't: the issue can go on without them.
SETUP = (
    # `just init-local` and `just migrate`, with the slot's database name from the environment
    SetupStep("local_init.py", (*UV, "python", "apps/api/local_init.py")),
    SetupStep("Migrations", (*UV, "alembic", "upgrade", "head"), cwd="apps/api"),
    # `just seed`: the sample policies, ingested into the slot's own database
    SetupStep("Seeding the policy collection", (*UV, "python", "apps/api/seed.py"), required=False),
    SetupStep(
        "Installing the web app's packages",
        ("npm", "ci", "--no-audit", "--no-fund", "--prefer-offline"),
        cwd="apps/web",
        required=False,
    ),
)


def _target_env() -> dict:
    """The target repo's .env, which holds the shared Postgres and Redis credentials."""
    return dotenv_values(config.TARGET_REPO / ".env")


def drop_databases(identifier: str, slot: int | None = None):
    env = _target_env()
    name = database_name(identifier)
    with psycopg.connect(
        host=env.get("POSTGRES_HOST") or "localhost",
        port=int(env.get("POSTGRES_PORT") or 5432),
        user=env.get("POSTGRES_USER") or "postgres",
        password=env.get("POSTGRES_PASSWORD") or "postgres",
        dbname="postgres",
        # DROP DATABASE can't run inside a transaction block
        autocommit=True,
    ) as conn:
        # The target's tests use <name>_test; FORCE ends sessions a dev server left open
        for db in (name, f"{name}_test"):
            conn.execute(sql.SQL("DROP DATABASE IF EXISTS {} WITH (FORCE)").format(sql.Identifier(db)))


def flush_redis(identifier: str, slot: int):
    env = _target_env()
    client = redis.Redis(
        host=env.get("REDIS_HOST") or "localhost",
        port=int(env.get("REDIS_PORT") or 6379),
        password=env.get("REDIS_PASSWORD") or None,
        db=slot + 1,
    )
    try:
        client.flushdb()
    finally:
        client.close()


TEARDOWN = (
    TeardownStep("dropping the databases", drop_databases),
    TeardownStep("flushing the Redis DB", flush_redis, needs_slot=True),
)
