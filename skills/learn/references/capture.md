# What the hooks capture

The hooks run `learn.py hook` after every tool call (PostToolUse, and PostToolUseFailure in Claude Code), at the end of each turn (Stop) and, in Claude Code and Codex, at the end of a session (SessionEnd). They work the same way in Claude Code, Codex and Antigravity.

Per tool call, one line in `~/.state-of-the-art/learned/capture/<project-key>/<session>.jsonl`, with these fields and nothing else:

- time, agent, tool name;
- `target`: the first words of the command, or the file name or skill name the tool worked on;
- `ok`, and the exit status when there is one;
- for a failure, `error`: the start of the error with every value masked, and `sig`, a short signature (numbers, paths, quoted values and ids masked), so the same mistake is recognized when it comes back;
- `bytes`, the size of the payload; `real` when the command looks like it changes real things; `skill_load` or `skill_view` when a skill was loaded or looked into.

Tool output is never written. In the command and the error, only plain words, flags and short numbers are kept: quoted strings, URLs, paths, ids, IP addresses, mixed-case or punctuated values, and the word after a label such as `password`, `token` or `Authorization` become `<s>`, `<url>`, `<path>` or `<v>`. The redaction rules (keys, tokens, Authorization headers, passwords, URLs with credentials, private keys, emails, card numbers) then run again over what is left. The transcript itself is never copied; `learn.py episode --window` reads the episode's part of it, redacted, only when you ask.

The hook reads at most 128 KiB of a payload as JSON. A larger payload is only skimmed for the fields above and marked `clipped`. Every error is swallowed and the hook exits 0 at once. It does not read the learned library: counting which learned skills were used happens when you run `learn.py status`, `index` or `lifecycle`.

At the end of a turn, once a session has 50 tool calls not yet reviewed (`STATE_OF_THE_ART_LEARN_EVERY_N` changes it), that stretch becomes an episode waiting in `learn.py status`. A session that ends with at least a fifth of that also becomes one. Each episode keeps the byte range of the transcript it covers; evidence for a lesson must be inside that range. Nothing is sent anywhere and no model is called by the hooks.

The hooks print nothing (Antigravity gets the empty `{}` it requires) and never block a stop. Turn capture off with `STATE_OF_THE_ART_LEARN=off` in the environment the agent starts with. Sessions that review lessons can set `STATE_OF_THE_ART_LEARN_CHILD=1` so they are not captured themselves. To forget captured sessions, delete `~/.state-of-the-art/learned/capture/`; lessons and learned skills are kept elsewhere.
