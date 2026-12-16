# Product

<!-- impeccable:product-schema 1 -->

## Platform

web

## Users

A solo operator who runs the worker and the web app for one target codebase. They review agent-written bug-fix plans, decide what ships, and watch each change through PR, merge and deploy. QA reports bugs and answers the planner's questions in Linear, not in this UI. Login is a small fixed user list (`SF_USERS`).

## Product Purpose

Software Factory turns bugs QA files in Linear into reviewed, deployed fixes. A background worker triages each bug, gathers context, reproduces it on a worktree of the latest `dev`, and writes a fix plan. The operator reviews that plan in the web app and approves it, sends it back for rework, refreshes it, or releases the issue. Approved plans are implemented, verified, and opened as PRs. The factory then tracks merge and deploy and writes back to Linear. Success is a fix the operator can trust from the evidence on the page, with little time spent chasing agents or statuses. It is currently a proof of concept, internal-only, built to work on bugs for one repo (the "target") with Linear as the tracker.

Direction (confirmed): it will mature into a generic bug-fixing tool that integrates with any existing repo and any issue tracker. Today's Linear and single-target specifics are the first integration, not the product's identity. Future work should keep them from leaking into the product's concepts, copy and UI where that is cheap, and should not build multi-repo or multi-tracker features before they are asked for.

## Positioning

Two claims together: the factory reproduces the bug and records evidence before it proposes a fix, and the plan page says plainly whether it was reproduced, not reproduced or works as designed. It also carries the whole loop (bug, plan, PR, merge, deploy, QA comment) with Linear kept in step. A human approval gates every implementation.

## Operating Context

- Two processes share `bug_workspace/factory.db`: the worker (`uv run software-factory`) is the only one that runs agents, and the Flask app (`uv run flask run`) is for review.
- Runs are limited: `SF_MAX_CONCURRENT_RUNS` slots, and `SF_MAX_PLANS_IN_REVIEW` plans waiting on the operator before triage pauses.
- Work is organised by Linear issue keys (e.g. BEI-27) and shown as a board of groups: needs you, running, queued, ship, done.
- Plans link to evidence: reproduction records, run transcripts, metrics, PRs and deploy state.
- Details are in `docs/running.md` and `docs/agent-permissions.md`.

## Capabilities and Constraints

- Issue list with a filter, load meters (runs, slots, plans in review), and issue detail with plan, reproduction, evidence and actions.
- Run transcript view, metrics view, and an issue context view.
- Server-rendered Flask and Jinja, with plain CSS (`static/factory.css`) and small JS files; Flask-WTF CSRF; sanitised Markdown rendering.
- Terms to preserve: plan, reproduction (reproduced, not reproduced, works as designed), slot, rework, refresh, release, needs attention.
- The target's specifics (its slot, setup, test accounts, prompt rules) are in a target profile (`src/software_factory/targets/`). Today it is still coupled to one target per process and to Linear (issue keys, states, writeback, labels). The planned generalisation means the tracker and repo are integrations. Tracker-specific words (Linear, In Review, Pending Deployment) and repo-specific details (the target's paths, ERP, Keycloak accounts) belong to the integration, not to the product vocabulary.
- Open: who the users will be once it is generic (other teams' developers, likely multiple operators), and whether it will be shown outside the operator. Neither is decided, so don't design for them yet.

## Evidence on Hand

Real issues, plans, reproductions and transcripts live in `bug_workspace/`. Documentation is in `docs/`. No testimonials, customers or benchmarks exist; future work must not invent any.

## Product Principles

1. Evidence first: every plan shows how it was reproduced and how strong that proof is, before it asks for approval.
2. The operator's attention is the scarce resource: put what needs them ahead of what is merely running.
3. Say honestly what the factory does not know (not reproduced, not replayed, blocked) rather than smoothing it over.
4. A human approves every change that gets implemented, and the UI never makes that gate feel automatic.
5. Status must be legible at a glance and consistent across the board, the issue page and the tracker.
6. Build for one repo and one tracker now, but keep the product's own concepts (plan, reproduction, slot, ship) independent of any particular tracker or codebase.

## Accessibility & Inclusion

Internal tool, held to WCAG 2.2 AA. Light and dark follow the system setting. Status must never rely on colour alone. Everything must work by keyboard (the filter already uses `/`).
