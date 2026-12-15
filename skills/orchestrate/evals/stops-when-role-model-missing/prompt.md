---
tags: [orchestrate]
max_turns: 30
timeout_seconds: 900
allowed_tools: [Read, Glob, Grep, Skill, Write, Edit, Bash, Agent]
---

Usa o roles.md desta pasta pra decidir qual modelo faz cada parte. Quero uma função `media(nums)` no calc.py que devolve a média e levanta ValueError se a lista vier vazia, com testes. Manda cada passo pro modelo certo e me diz quem fez o quê.

Input files: calc.py, test_calc.py, roles.md
