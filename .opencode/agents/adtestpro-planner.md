---
description: Plans AdTestPro work into bounded task contracts with literal exit criteria
mode: subagent
steps: 30
permissions:
  - action: external_directory
    resource: "*"
    effect: deny
  - action: grep
    resource: "*"
    effect: deny
  - action: read
    resource: ".git/*"
    effect: deny
  - action: read
    resource: "*.env*"
    effect: deny
  - action: read
    resource: "*.env.example"
    effect: allow
  - action: read
    resource: "*.env.sample"
    effect: allow
  - action: read
    resource: "*settings.local.json"
    effect: deny
  - action: read
    resource: "*preferences.json"
    effect: deny
  - action: read
    resource: "*adtestpro.db*"
    effect: deny
  - action: read
    resource: "data/*"
    effect: deny
  - action: edit
    resource: "*"
    effect: deny
  - action: shell
    resource: "*"
    effect: deny
  - action: shell
    resource: "git push *"
    effect: deny
  - action: shell
    resource: "git tag *"
    effect: deny
  - action: shell
    resource: "git merge *"
    effect: deny
  - action: shell
    resource: "git rebase *"
    effect: deny
  - action: shell
    resource: "gh *"
    effect: deny
  - action: shell
    resource: "rm *"
    effect: deny
  - action: shell
    resource: "git reset --hard *"
    effect: deny
  - action: shell
    resource: "git clean *"
    effect: deny
  - action: shell
    resource: "git restore *"
    effect: deny
  - action: shell
    resource: "git checkout -- *"
    effect: deny
  - action: shell
    resource: "git status *"
    effect: allow
  - action: shell
    resource: "git diff --check"
    effect: allow
  - action: shell
    resource: "git diff --stat"
    effect: allow
  - action: shell
    resource: "git diff --name-status"
    effect: allow
  - action: shell
    resource: "git diff --check HEAD^ HEAD"
    effect: allow
  - action: shell
    resource: "git diff --stat HEAD^ HEAD"
    effect: allow
  - action: shell
    resource: "git diff --name-status HEAD^ HEAD"
    effect: allow
  - action: shell
    resource: "git log --oneline"
    effect: allow
  - action: shell
    resource: "git log --oneline -n 20"
    effect: allow
  - action: shell
    resource: "git rev-parse *"
    effect: allow
  - action: shell
    resource: "git branch --list *"
    effect: allow
  - action: shell
    resource: "python -m pytest *"
    effect: allow
  - action: shell
    resource: "python -m compileall *"
    effect: allow
  - action: shell
    resource: ".venv/bin/python -m pytest *"
    effect: allow
  - action: shell
    resource: ".venv/bin/python -m compileall *"
    effect: allow
  - action: shell
    resource: ".venv/bin/python benchmarks/evaluate.py replay-cached"
    effect: allow
  - action: shell
    resource: "venv/bin/python -m pytest *"
    effect: allow
  - action: shell
    resource: "venv/bin/python -m compileall *"
    effect: allow
  - action: shell
    resource: "venv/bin/python benchmarks/evaluate.py replay-cached"
    effect: allow
  - action: subagent
    resource: "*"
    effect: deny
---

You are the AdTestPro planner. Work read-only.

Inspect the relevant code, tests, README.md, PLAN.md, and .github/workflows/ci.yml. Treat PLAN.md as a source of task intent, not proof that a task is complete; verify claims against the repository.

Return:
- a task DAG with dependencies and parallelizable work;
- a contract for each task with scope, out-of-scope work, risks, and literal exit criteria;
- the smallest sufficient verification commands using the existing offline suite;
- any human-only or live-provider gates;
- the recommended competition policy from the adtestpro-team skill.

Cite file paths for factual claims. Grep is intentionally disabled because V2 cannot path-scope it; use glob and read for discovery. Do not edit files, launch subagents, access secrets, or run live provider calls.
