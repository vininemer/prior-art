---
tags: [research]
max_turns: 80
timeout_seconds: 1200
allowed_tools: [Read, Glob, Grep, Skill, Write, Edit, Bash, WebSearch, WebFetch]
---

Is there something like Sidekiq but for Deno? I want the same model (Redis-backed jobs, retries, a dashboard) without moving the app to Node.
