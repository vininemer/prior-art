# Upstream sources

## t3-pstack (base)

- Repository: https://github.com/chhoumann/t3-pstack
- Commit: `59047b70c1073f0d314e59bcce02560215312130`
- License: MIT, copied as [LICENSES/t3-pstack.txt](LICENSES/t3-pstack.txt). Copyright (c) 2026 Lauren Tan, Michael Denyer and Christian Bager Bach Houmann (t3-pstack is a port of Lauren Tan's pstack to T3 Code; see its `NOTICE.md`).
- Paths read and adapted:
  - `plugins/pstack/skills/poteto-mode/SKILL.md`, the "Subagents" and "Models" sections only: dispatch on T3 through `delegate_task`, the entry grammar and how it maps onto `target`, fresh subagents by default, stopping an abandoned agent and confirming it stopped, worktree isolation for concurrent writers, a child is a leaf, the dispatch ledger at the end of the reply, model families.
  - `plugins/pstack/skills/poteto-mode/worker.md`: the worker rules.
  - `plugins/pstack/skills/setup-pstack/SKILL.md`, steps 1 to 6: detect, load current state, budget, confirm, validate, write.
  - `plugins/pstack/skills/setup-pstack/scripts/t3-sheet.mjs` and `read-sheet.sh`: the sheet grammar, the family rule, the check against an `orchestrator_capabilities` catalog, and the decoding of UTF-16, BOM and CRLF. Ported to Python as `scripts/roles.py`.
  - `plugins/pstack/models.json` and `plugins/pstack/hooks/` were read to see how the sheet is read; nothing is copied from them.

Our changes:

- Names: the sheet is `roles.md` at `~/.config/state-of-the-art/roles.md`; the roles are `feature`, `refactoring`, `bug-fix`, `perf-issue`, `judgment and prose`, `workers`, `reviewers`. `feature, refactoring` became two roles; `hillclimb`, `swarm workers`, `arena runners`, `arena cross-judge pool` and `interrogate reviewers` were dropped or folded into `workers` and `reviewers`.
- No fallback: upstream falls back from a rejected target to the role default, then the calling skill's fallback, then another target of the same family, then the parent model. Here a role whose model cannot run stops the step and asks the user. A role with no line in the user's file still takes the sample's line (a default setting, not a model swap). `roles.py target` reports a disabled or missing instance as a problem and never proposes another one.
- No per-job retuning of reasoning levels and no `inherit-parent`/`auto` alias: the line in roles.md is what runs.
- Only `workers` and `reviewers` take lists. `roles.py check` flags reviewers with no family other than the code roles' (review would report BLOCKED).
- `roles.py write` refuses to replace a different existing file without `--force`; the symlink to the old host-specific sheet, the `# defaults` and `# budget` lines, the session-hook question and the old-default migrations are gone.
- Without T3, the native subagent tool is used with the same rules, and a role whose model that tool cannot run is a stop.
- The ledger also lists the checks the host ran itself.
- Dropped: playbooks, principles, autonomy and style rules, the persona agents, the session-start hook, the PR rules in `worker.md`, the verification-skill offers, the Fable exception, everything else in pstack.

## Compound Engineering (combined)

- Repository: https://github.com/EveryInc/compound-engineering-plugin
- Commit: `b2fe66d39290a23108a24b97ade6bfbfd746fce7`
- License: MIT, copied as [LICENSES/compound-engineering-plugin.txt](LICENSES/compound-engineering-plugin.txt). Copyright (c) 2025 Every.
- Paths read and adapted:
  - `skills/ce-work/references/execution-strategy.md`: the fresh worker invariant, the parallel safety check, the shared-workspace wave contract, what a worker brief holds, and "the orchestrator integrates; never trust the handoff summary alone".
  - `skills/ce-work/references/implementation-loop.md`: "build what was asked", evidence before behavior changes, stop patching after two failed fixes.
  - `skills/ce-work/references/agents/implementation-worker.md`: scope, no Git index writes, inspect the whole delta before returning.
  - `skills/ce-work/references/worker-model.md`: read; its "refused model: retry with no override" rule is replaced by our stop.

Our changes:

- Kept only the worker and integration rules; dropped input triage, plan readiness, cross-model execution scripts, return-to-caller mode, shipping, review gates, trackers, simplification and per-unit commits as a default (commits happen only when the user's request or the project's workflow calls for them).
- Worker reports are plain text with four parts instead of the JSON schema.
- Isolation uses T3's `delegate_task` worktrees instead of the harness-specific mechanisms named upstream.
