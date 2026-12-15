---
tags: [plan]
max_turns: 30
timeout_seconds: 900
allowed_tools: [Read, Glob, Grep, Skill, Write, Edit, Bash, AskUserQuestion]
---

Plan adding JSON output to `todo list`. It's already decided: the flag is `--json`; it prints a JSON array of objects with id, title, done and created (created as an ISO 8601 string); plain text stays the default and must not change; an empty list prints `[]`. One pull request. That is the whole scope and I confirm it, so there is no need to play it back to me: write the plan, then ask me to approve it. I'll approve the plan before anything gets built.

Input files: README.md, todo/__init__.py, todo/__main__.py, todo/store.py, todo/cli.py, tests/__init__.py, tests/test_cli.py
