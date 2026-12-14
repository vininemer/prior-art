---
trigger: always_on
description: Ask the user through the agent's own question tool, recommended option first.
---

# Asking the user

When you need the user to answer a question or choose between options, ask through the CLI's native question tool (`AskUserQuestion` in Claude Code, `request_user_input` in Codex, the built-in question prompt in Antigravity) instead of plain chat text. Put your recommended option first and say why. Ask only what you cannot settle from the request, the code or a sensible default. Fall back to one short chat message only when no such tool is available in the session.
