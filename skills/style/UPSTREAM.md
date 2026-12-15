# Upstream sources

The `style` piece starts from ponytail and adds Compound Engineering's `ce-noslop` for prose. Both are MIT; their licenses are in `LICENSES/`.

## ponytail (base)

- Repository: https://github.com/DietrichGebert/ponytail
- Commit: `c01848810e995f356b91dfcf5d1d24fa8c5dda67`
- License: MIT, `LICENSES/ponytail.txt`
- Copied: `skills/ponytail/SKILL.md` (description, the "Before you write" and "The smallest complete change" sections word for word, the levels table). Read, not copied: `hooks/ponytail-activate.js`, `hooks/ponytail-instructions.js`, `hooks/ponytail-subagent.js`, `hooks/claude-codex-hooks.json`, `.agents/rules/ponytail.md`, `skills/ponytail-help/SKILL.md`.

Our changes:

- Renamed to `style`; the persona text stays, the product name does not. The level switch is `/state-of-the-art:style lite|full|ultra` and "stop style" or "normal mode" turns it off.
- ponytail stays on by injecting its whole `SKILL.md` at every session start and subagent start through Node hooks, with a flag file and a prompt tracker for the level. We ship a 12-line always-on rule, `rules/style.md`, instead, which every agent loads through its own rules mechanism; the full text stays in the skill. No Node hooks, flag file, level tracker or subagent hook.
- Dropped because we do not ship them: the status line and band, the codebase map injected at session start, the benchmark scoreboard (`ponytail-gain`), the shortcut ledger (`ponytail-debt`), the help card, and the per-editor rule copies. The `shortcut:` comment convention stays.
- `ponytail-review` and `ponytail-audit` are covered by our `review` piece and `ponytail-task-to-pr` by `loop`; the skill points there.
- Added a "Replies" section that spells out the "reply a busy human understands in one read" from ponytail's description, using the "agent talking to the user" register and the chat-artifact rules of `ce-noslop`.
- Added that levels change how much the skill pushes back on code, never the prose or facts rules.

## Compound Engineering `ce-noslop` (combined, for prose)

- Repository: https://github.com/EveryInc/compound-engineering-plugin
- Commit: `b2fe66d39290a23108a24b97ade6bfbfd746fce7`
- License: MIT, `LICENSES/compound-engineering-plugin.txt`
- Copied: `skills/ce-noslop/SKILL.md` (into the "Prose" section of our `SKILL.md`: done, boundaries, modes, register, the seven tests), `skills/ce-noslop/references/patterns.md` and `skills/ce-noslop/references/terminology.md` (both unchanged).

Our changes:

- Merged into one skill with the code rules; "the caller" became "the user" where the text addresses the reader of the result.
- "Use ce-promote for channel-specific marketing copy" removed: we do not ship that skill.
- Non-English text: upstream applies the seven tests only. For Portuguese we add `references/patterns-pt-br.md` (new): the Portuguese forms of the catalog's tells (`P1`-`P15`, including gerundismo and English capitalization of months) and what makes text read as Brazilian (`B1`-`B5`: English false friends, English sentence structure, European Portuguese forms, stiff register, and numbers kept in their Brazilian format). Other languages keep the upstream behavior.
- Added a fact check, `scripts/facts.py` (new, stdlib, tests in `tests/test_style.py`): it compares the source with the rewrite and lists numbers, names, links, citations and code spans that went missing, and numbers or links that were added. Upstream states the "every fact survives" rule; the script makes the common losses checkable.

## New in State of the Art

- `rules/style.md`, the always-on rule.
- `references/patterns-pt-br.md`, `scripts/facts.py`, `tests/test_style.py`.
- `evals/`: two Portuguese prose cases (an edit of a report, a check of an e-mail without rewriting) and one code case.
