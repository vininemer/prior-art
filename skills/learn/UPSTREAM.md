# Upstream sources of `learn`

## Base: autoharness

- Repository: https://github.com/tigerless-labs/autoharness
- Commit: `9e75f5643d185b31cd31bf491b8c043371f23f51`
- License: MIT, copied to [LICENSES/autoharness.txt](LICENSES/autoharness.txt)

Paths used:

| Upstream path | Here | How |
|---|---|---|
| `src/autoharness/lib/skills_guard.py` | `scripts/skills_guard.py` | copied; docstring changed only |
| `src/autoharness/lib/redact.py`, `src/autoharness/lib/redaction_rules.toml` | `scripts/redact.py` | adapted |
| `src/autoharness/lib/validate.py`, `src/autoharness/lib/format_spec.md` | `scripts/validate.py`, `references/spec.md` | adapted (subset) |
| `src/autoharness/lib/lifecycle.py`, `src/autoharness/lib/sidecar.py`, `src/autoharness/lib/ledger.py` | `scripts/learn.py` (`lifecycle_candidates`, `.sidecar.json`, `.ledger.jsonl`) | adapted |
| `src/autoharness/hook/dispatch.py`, `hook/on_stop.py`, `hook/on_session_end.py`, `hook/capture.py`, `lib/counters.py` | `scripts/learn.py` (`cmd_hook`, `capture`, `hook_decision`, `session_end`, `episode --window`) | adapted |
| `src/autoharness/hook/promoter.py` | `scripts/learn.py` (`cmd_propose`, `_land`) | adapted |
| `agents/reflector.md` | `references/reflect.md` | adapted |
| `agents/curator.md` | `references/curate.md` | adapted |
| `skills/learn/SKILL.md` | `SKILL.md` | rewritten around our gates |

Our changes:

- **Python 3.9+, stdlib only, one script.** The upstream package needs 3.11 (`tomllib`) and many modules; the redaction rules moved into `redact.py`, the private-key rule lost its possessive quantifiers, and vendor URL rules were dropped.
- **Capture in three agents.** Upstream reads Claude Code's transcript by byte offset. Here `PostToolUse` / `PostToolUseFailure` append one compact redacted line per tool call, from Claude Code, Codex (`turn_id` payloads, exit codes inside `tool_response`) and Antigravity (camelCase `toolCall`, `error`, `{}` output). The transcript is read only on request.
- **Failure signatures.** Each failed call gets a signature with numbers, paths, quoted values and ids masked; `episode` lists signatures that repeat across sessions. A lesson that fixes a failure seen 3 times must become a script or a hook, not text.
- **No background child sessions and no automatic landing.** Upstream spawns a reflector `claude` process and a promoter lands its intents at once. Here the hooks only mark an episode; the agent reflects when the user runs the skill; a change lands only after a with/without trial that it wins (a tie keeps the version without it), an opinion from another model family through `orchestrate`, and the user's approval of the exact change by hash.
- **One layer, outside the plugin and the projects.** Learned skills live in `$STATE_OF_THE_ART_HOME/learned/skills/` and are copied by `publish` into the agents' skill folders with a marker file; folders without the marker are never touched. Upstream writes into `.claude/skills/` per project and globally.
- **Read-only owners get suggestions.** Upstream's `suggest` intent for read-only owners became the only path for anything this piece did not write (hand-written skills and rules, a tool's own skill, hook files).
- **Tool lessons** go into `<tool>-learned` beside the tool's own skill; real-effect tools are trialled only in a sandbox, or go to the user as evidence-only.
- **Lifecycle produces proposals.** Upstream archives on session start; here `lifecycle` lists candidates and archiving is a proposal the user approves. Pinning comes from the third source.
- **Limits.** Description budget 300 characters (upstream 60, tuned to its index), body cap 40 lines (upstream 25).
- Dropped: the MCP `stage_skill` server, the intent queue and drain locks, the session-start index injection, notifications, git-exclude handling, worktree remapping, the fork carrier, metrics.

## Combined: Harness² (lesson record)

- Repository: https://github.com/google-research/harness2
- Commit: `6868817518876de8fd170c6a8354daca273b6191`
- License: Apache-2.0, copied to [LICENSES/harness2.txt](LICENSES/harness2.txt). The repository has no NOTICE file at this commit; the copyright line "Copyright 2026 Google LLC" from the adapted files is kept where their text was used.

Paths used: `harness2/core/library.py` (the `EXPERIENCE.md` record and `has_experience`: no entry without cue, lesson and evidence), `harness2/core/selection.py` (`_distil`: lesson fields, nothing kept when a field is missing), `harness2/core/prompts.py` (`experience`: cue as the shape of situation, not too generic nor too specific, confounded evidence means no entry; and the rule on which form a change takes: skill, script, subagent, plugin hook; always-on prose is the expensive option).

Changed: `cue` is called `situation`; evidence must be a quote found word for word in the captured episode (checked by `learn.py lesson`); low confidence keeps nothing; the library is one folder per lesson under `learned/lessons/`, not per benchmark domain; the selection step is replaced by a with/without trial where the version without the change wins ties (upstream's pool holds only refined candidates, so a refined version is always adopted). Files carrying adapted text: `scripts/learn.py` (`cmd_lesson`), `references/reflect.md`.

## Combined: Hermes Agent (curator)

- Repository: https://github.com/NousResearch/hermes-agent
- Commit: `023cbfb9ad50f3b915826ad93fd1584b33943ce7`
- License: MIT, copied to [LICENSES/hermes-agent.txt](LICENSES/hermes-agent.txt)

Paths read: `agent/curator.py`, `apps/docs/content/en/user-guide/features/curator.md`. Taken as rules, no code copied: only agent-created skills are curated; never auto-delete, archive is recoverable (`restore`); pinned skills are never archived; zero use is absence of evidence (a grace period before any archive); merging treats a skill as a whole package (scripts and references move with it); a dry-run report a person approves before a mutating run (here every archive and merge is a proposal the user approves). Dropped: wall-clock staleness (we count turns, as the base does), the timer and idle check, cron references, backups by tarball (the previous version of each change is kept under `proposals/<id>/before/`).
