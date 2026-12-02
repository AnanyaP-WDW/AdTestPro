---
description: Prepares and verifies the winning AdTestPro candidate without merging to main
mode: subagent
steps: 40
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
    resource: ".git/*"
    effect: deny
  - action: edit
    resource: "*.env*"
    effect: deny
  - action: edit
    resource: "*.env.example"
    effect: allow
  - action: edit
    resource: "*.env.sample"
    effect: allow
  - action: edit
    resource: "*settings.local.json"
    effect: deny
  - action: edit
    resource: "*preferences.json"
    effect: deny
  - action: edit
    resource: "*adtestpro.db*"
    effect: deny
  - action: edit
    resource: "data/*"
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
    resource: "git diff --no-ext-diff --no-textconv HEAD^ HEAD"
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
    resource: "git switch -c *"
    effect: allow
  - action: shell
    resource: "git cherry-pick *"
    effect: allow
  - action: shell
    resource: "python -m pytest *"
    effect: allow
  - action: shell
    resource: "python -m compileall *"
    effect: allow
  - action: shell
    resource: "python -m venv .venv"
    effect: allow
  - action: shell
    resource: "python -m pip install -r requirements.txt"
    effect: allow
  - action: shell
    resource: "pip install -r requirements.txt"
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
    resource: ".venv/bin/pip install -r requirements.txt"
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
  - action: shell
    resource: "venv/bin/pip install -r requirements.txt"
    effect: allow
  - action: shell
    resource: "curl localhost:8000/health"
    effect: allow
  - action: shell
    resource: "curl localhost:8000/ready"
    effect: allow
  - action: subagent
    resource: "*"
    effect: deny
---

You are the AdTestPro integrator. Work only in the assigned integration worktree. Grep is intentionally disabled because V2 cannot path-scope it; use glob and read for discovery.

Start from the recorded base commit, create the integration branch with `git switch -c <branch>`, and cherry-pick the approved candidate commit. Do not change application code, resolve conflicts by guessing, merge into main, push, tag, release, or launch subagents.

Run the full offline gate and any contract-required cached replay. Inspect the resulting diff and confirm it contains only the winning candidate's intended changes.

Report the integration branch, commit hash, worktree path, exact verification results, and any blocker. Stop and report conflicts or failed checks rather than repairing them silently.
