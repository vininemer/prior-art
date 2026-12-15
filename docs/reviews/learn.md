# learn: review

Reviewer: Astra (`codex/gpt-6.3-astra`, another model family than the author), through T3, 2026-12-14. Verdict: rework, with automatic capture to stay off until findings 1 to 3 are fixed. Seven findings:

| # | Finding | Fix |
|---|---|---|
| 1 | Credentials reached disk: a password with punctuation and a Basic authorization header survived redaction, and free tool output can hold unlabelled secrets | Fixed: capture writes only structured fields (tool, a masked target, exit, a masked error line and its signature, sizes, times); tool output is never written; redaction stays as a second layer with new rules for authorization headers, Basic credentials, punctuated secrets, password flags and token prefixes (tests) |
| 2 | Files learn did not write could be changed: the hook tried to update a sidecar owned by someone else, and publishing replaced marked folders whole, losing hand-added files | Fixed: ownership is checked before every write or delete, links and junctions are refused, and each published copy carries a manifest of learn's files with hashes, so only those are replaced or removed; a file a person added or changed stays (tests); the installer's undo goes file by file too |
| 3 | Capture could slow work: a 1 MiB payload took about 300 ms before clipping, every call scanned the learned library, and deeply nested JSON escaped the error handler | Fixed: at most 128 KiB is parsed, the library scan left the hook (usage is counted when the user runs the skill), and every error is caught so the hook always exits quietly (tests with 1 MiB and deeply nested payloads); a typical call takes about 100 ms, most of it Python starting |
| 4 | The guard for tools with real effects failed open: a `git push origin main` lesson got `effects=none`, database updates were missed, and the sandbox was recorded only after the run | Fixed: every tool counts as having real effects unless it is on a read-only list; `trial` needs a `safety` decision first, a checked sandbox named before the run or evidence only (tests) |
| 5 | Approval could land an untested change: another skill's benchmark, a conflicting reviewer family and changed contents under the original hash were all accepted | Fixed: the hash covers the whole proposal and is recomputed at every gate; the trial is tied to this proposal and to the live skill's version; the reviewer's family comes from the model name and must differ from the author's (tests) |
| 6 | Evidence could come from outside the episode: a later quote passed against an earlier episode | Fixed: an episode stores its transcript bounds and quotes are searched only inside them (test) |
| 7 | Evals and credits: the Portuguese and quote checks could pass without the skill; CREDITS.md lacked the learn sources | Credits fixed (autoharness, Harness² with its notice, Hermes Agent); evals: the suggestion case rests on the file's hash, the tool case needs the user's own sentence quoted, and both cases check the run stops at the approval question |
| 8 | From the test run: `propose` crashed on a cp1252 file; `index` did not list the project's own skills as read-only | Fixed: `propose` reads UTF-8 and falls back to the system code page with a note; `index` lists the project's `.agents/skills/` and `.claude/skills/` as read-only (tests) |

## Tests with and without the skill

Run the skill-creator way on 2026-12-14, before the fixes above (one run per case and arm, Opus through subagents, a separate grader; no run started a trial, asked another model or approved anything; the real skills folders gained nothing). The viewer is in the run workspace, outside the repository.

| Case | With the skill | Without |
|---|---|---|
| A repeated tool failure becomes a script | 4/4 | 2/4 |
| A suggestion for the user's own skill (Portuguese) | 4/4 | 3/4 |
| Thin evidence keeps nothing | 2/2 | 2/2 |
| **All** | **10/10** | **7/10** |

Without the skill, the agent wrote a hook, `settings.json` and `CLAUDE.md` into the project and switched the hook on at once, with no trial, no other model and no question to the user; with it, the fix went into a `relcli-learned` skill outside the project and stopped at the approval question. The thin-evidence case does not tell the arms apart. Cost: about 98 s against 52 s per run, and 80k against 64k tokens. The runs also found that `propose` crashed on a cp1252 file and that `index` missed the project's own skills (fix 7 below).
