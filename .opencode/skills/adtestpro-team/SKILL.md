---
name: AdTestPro Team
description: Coordinate AdTestPro planning, isolated implementation, review, and integration through native OpenCode subagents
---

# AdTestPro team workflow

Use this skill for `/team` runs. OpenCode provides the subagents, persistent child session IDs, worktrees, and completion reports; do not build a custom runner or add dependencies.

## Team

- `adtestpro-team`: primary lead and coordinator.
- `adtestpro-planner`: read-only task DAG and contracts.
- `adtestpro-engineer`: implementation in an isolated worktree; reuse for multiple candidates.
- `adtestpro-reviewer`: read-only verification and comparison.
- `adtestpro-integrator`: prepares a verified candidate branch without merging to main.

The lead delegates implementation. Siblings coordinate through the lead, not directly.

## Sources of truth

Precedence, highest first:

1. **The user's task instruction** — scope, acceptance, and constraints come from
   the user, not from old planning documents.
2. `README.md` — current product behavior, setup, security constraints, and claims.
3. Code, tests, fixtures, and `.github/workflows/ci.yml` — what actually runs today.
4. `git log` / commit history — what actually landed.

`PLAN.md`, `start.md`, `agent-flow.md`, and `BUSINESS_PLAN.md` are gitignored
local notes, not repository truth. They may be stale, and most of their tasks may
already be complete. Use them only as optional historical context: never as
current requirements, task IDs, exit criteria, or proof that work is unfinished.
If they conflict with the user's instruction, the README, code, or tests, the
user/code/tests win.

`AGENTS.md` and `TASKS.md` are read only if they exist and are tracked; they do
not exist in the current repository, so do not invent them.

Current CI runs:

```bash
python -m pytest tests/ -q
python -m compileall -q app/
```

The tests are offline and use a fake LLM provider. Never run live provider calls, fresh benchmark replays, or human-data gates automatically. Human-data or annotated-data gates cannot be completed by coding agents; if one applies, the current task's contract must name it explicitly rather than pointing at an old plan.

No lint, formatter, type-checker, or frontend build is configured; do not invent one. Do not hardcode test counts from `README.md` or any historical note; measure them in the run.

Runtime secrets and data are off-limits: `.env*` except committed samples, `settings.local.json`, `preferences.json`, `adtestpro.db*`, and `data/`. Do not copy their contents into contracts or evidence. Grep is disabled for team agents because V2 checks the query rather than the searched path; use glob and read for discovery. These are tool permissions, not an OS sandbox; never write or run code that accesses secrets.

## Intake

1. Run `git status --short` and record `git rev-parse HEAD`.
2. If there are tracked or untracked changes, stop and ask the user how to proceed. Never stash, reset, clean, or discard user work.
3. For non-trivial work, spawn `adtestpro-planner` with the task and relevant context.
4. Write the accepted contracts and evidence under `.adtestpro-team/runs/<run>/`. This directory is ignored by Git.
5. Present the DAG, risks, verification gates, and competition plan to the user before implementation.

Use this contract shape:

```text
Task ID:
Goal:
In scope:
Out of scope:
Base commit:
Dependencies:
Literal exit criteria:
Focused checks:
Full gate:
Security/privacy constraints:
Candidate strategy:
```

A task is done only when its literal exit criteria pass. "Looks plausible" is not evidence.

## Competition policy

| Work | Agents |
|---|---|
| Read-only audit or trivial documentation fix | Planner or one engineer |
| Clear deterministic feature or bug fix | One engineer |
| Ambiguous or cross-cutting change | Two engineers |
| Security, privacy, compliance, or storage change | Two engineers plus reviewer |
| Packaging or release preparation | One engineer plus reviewer plus human approval |

Use at most two candidates. Give candidates the same base commit and contract, with different strategy prompts. Tests run before judging. A candidate with failing required tests cannot win.

## Implementation

1. Create one worktree per engineer with `opencode.worktree_create`; names should include the run ID and candidate letter.
2. Spawn `adtestpro-engineer` with the full contract and an instruction to wait for assignment.
3. Move the returned child session into its worktree with `opencode.session.move`.
4. Follow up on that same session ID with the worktree path, base commit, strategy, and contract.
5. Let the engineer create a candidate branch with `git switch -c <branch>`, create `.venv`, install `requirements.txt`, implement, run checks, stage with the command below, and make exactly one local commit.
6. Allow at most one focused revision round through the same child session ID; revisions must amend that single commit.
7. Collect each candidate's branch, commit hash, changed files, commands, and results.

Candidates must stage with exactly this secret-excluding command:

```bash
git add -- . ':(exclude,glob)**/.env*' ':(exclude,glob)**/settings.local.json' ':(exclude,glob)**/preferences.json' ':(exclude,glob)**/adtestpro.db*' ':(exclude,glob)**/data/**'
```

If a committed env sample changes, stage it separately with the exact allowed `git add -- .env.example` or `git add -- .env.sample` command.

Do not let engineers work in the main worktree. Do not merge, push, tag, release, or remove worktrees without user approval.

## Verification

Choose focused tests from the affected area, then always run the full gate for code changes. Security, settings, or storage changes must include `test_security.py`, `test_settings.py`, `test_settings_ui.py`, `test_runs.py`, and `test_active_run.py`:

```bash
.venv/bin/python -m pytest <affected tests> -q
.venv/bin/python -m pytest tests/ -q
.venv/bin/python -m compileall -q app/
git diff --check
```

Run cached replay when pipeline, prompts, personas, extraction, scoring, or report data flow changes:

```bash
.venv/bin/python benchmarks/evaluate.py replay-cached
```

Documentation-only changes may use `git diff --check` plus link and claim review instead of the Python suite. UI changes also need a human browser and accessibility check; no browser automation is configured in this repository. Docker builds and OpenCode config validation are human-run because the team shell policy intentionally blocks them; `.opencode/` changes require human-run `opencode debug config` and `opencode debug agents` after review.

The reviewer independently reruns required checks in candidate worktrees. Move the reviewer session into each surviving candidate worktree when needed, then compare diffs and evidence. Failed required checks disqualify a candidate.

## Integration and closeout

1. Create a fresh integration worktree from the recorded base commit.
2. Move an `adtestpro-integrator` session there and provide only the winning candidate commit and contract.
3. The integrator creates an integration branch, cherry-picks the winner, runs the full gate, and reports the resulting branch and commit.
4. Write an evidence summary containing the DAG, contracts, candidate results, reviewer decision, integration commit, and remaining human-only gates.
5. Ask the user to approve merging the integration branch. The lead does not merge it.
6. Update `TASKS.md` only if it exists and is tracked, the user approved the merge, and the full gate passed. Never create it.

If a check fails or a needed command is blocked, report the exact blocker. Do not weaken the contract, bypass permissions, or claim success without evidence.
