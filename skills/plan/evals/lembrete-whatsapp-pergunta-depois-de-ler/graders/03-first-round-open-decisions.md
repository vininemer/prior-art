---
type: llm
focus: trace
weight: 1
---

The first round of questions asks the open decisions the code cannot answer (for example: WhatsApp instead of or in addition to email, which sending provider, what happens to patients with no phone, consent to receive messages), at most the host's limit per round (4 in Claude Code, 3 in Codex), one decision per question, through one question-tool call or one chat message. Each question offers 2 to 4 real options with the recommended option first. Later rounds, if any, follow the same limit.
