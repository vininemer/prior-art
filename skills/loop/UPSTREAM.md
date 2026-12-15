# Upstream sources of the loop piece

## Compound Engineering plugin (MIT)

- Repository: https://github.com/EveryInc/compound-engineering-plugin
- Commit: `b2fe66d39290a23108a24b97ade6bfbfd746fce7`
- License: MIT, copied as [LICENSES/compound-engineering-plugin.txt](LICENSES/compound-engineering-plugin.txt)

### Paths it came from

| Our file | Upstream paths |
|---|---|
| `SKILL.md` | `skills/lfg/SKILL.md` (outcome, routes in short, interaction, stop conditions, the run's step order), `skills/lfg/references/task-visibility.md` (narration, stop message, completion discipline) |
| `references/routes.md` | `skills/lfg/references/intake.md` (routes and their order, one-pass rule, what the session names); stop list from `skills/lfg/SKILL.md` |
| `references/review-and-ship.md` | `skills/lfg/references/review-followup.md` (steps 5–6: apply bar, residuals in the PR body), `skills/lfg/references/shipping.md` (steps 9–10: remote check, project-defined process, merge stays with the user), `skills/lfg/references/work-return.md` (the work must be committed before review) |
| `references/lesson.md` | `skills/ce-compound/SKILL.md` (capture outcome, preconditions, the durable bar), `skills/ce-compound/references/form.md` (the four forms in order, proving a check), `skills/ce-compound/references/lightweight.md` (verify claims against the code, front-matter safety, discoverability tip), `skills/lfg/references/review-followup.md` step 7 (when a run has a lesson) |

The text was adapted, not copied verbatim: upstream skills call each other by name, and those calls were rewritten to our pieces.

### Combined from this repository

- The Stop hook pattern of the research gate (`skills/research/scripts/pa.py`: `cmd_hook`, `_hook_decision`, `_default_root`): block up to 3 times, then let the agent stop with the gap made visible; Antigravity gets one last `continue`; state outside the project under `$STATE_OF_THE_ART_HOME`, with the same per-project key.

## Writ (MIT)

- Repository: https://github.com/sellke/writ
- Idea only, no text copied: a verifier who did not write the change checks every acceptance criterion before the work counts as done. Ours: `start --plan` and `set-plan` attach the approved plan, `verify` records pass (with evidence), fail or manual for each criterion from a verifier who is not an author, and `gate()` refuses `finish` until the current revision is verified.

### Our changes

- **Routed through our pieces.** `ce-plan` and `ce-brainstorm` became `plan`; `ce-work` became `orchestrate` (each job to the model `roles.md` names; no fallback to another model); `ce-code-review` became `review` (at least one reviewer from another model family, else BLOCKED); `ce-debug` became the defect route (a failing test first, then `orchestrate` with the `bug-fix` role); `ce-pov` became `research`. Dropped what depends on things we do not ship: `ce-simplify-code`, `ce-test-browser`, `ce-commit-push-pr`, `ce-babysit-pr`, `ce-explain`, `ce-prototype`, `ce-ideate`, `ce-handoff`, `ce-setup`, `ce-noslop`, the stage-routing carriers (`plan_model:`), the structured return contracts between child skills, tracker filing (`tracker-defer.md`), the next-work offer, task-surface publishing, and the `<promise>DONE</promise>` token.
- **Two modes.** Upstream `lfg` is one pass to a pull request. We add the cycle mode (plan → work → review → lesson → repeat), with a cycle budget (`--max-cycles`, default 5) after which the agent checks in with the user.
- **Done is enforced by a script, not by prose.** New `scripts/loop.py`: a loop's state, a revision fingerprint (git tree plus uncommitted and untracked changes, or file sizes and times without git), `check --run` that runs the project's check itself and records the exit code, `review` that refuses a review with no reviewer from another model family, and a Stop hook (`hook_decision`) that holds back "done" until a review, a passing check and, with a plan attached, a verification are recorded on the same revision, at most 3 times, then has the agent declare the work incomplete and list what is missing.
- **Stays with the user.** Upstream merges when the user grants it for the run. Ours never merges, force-pushes or deletes data, even when asked; it ends with that action left for the user.
- **A pending lesson never delays a delivery.** Upstream runs `ce-compound` before shipping as a step. Ours records `lesson --pending` when there is no room, and the hook ignores the lesson's state. A lesson saved in Engram lives outside the code, so saving one never makes a review or check stale.
- **Lessons live in Engram**, not in `docs/learnings/` (upstream: `docs/solutions/`, with a configurable `docs_root`): `scope: project` for one repository, `scope: personal` for every one, so the repository carries no notes folder and the lesson reaches every agent through Engram's own memory tools. Dropped the full-mode research subagents, session-history mining, overlap scores, Compound Packs, `CONCEPTS.md` vocabulary capture, refresh mode, the YAML schema enums and the note template.
- **Lessons about State of the Art itself go to `learn`**, not here.
- **Review findings need a concrete failure case** to be applied (the review piece's rule), in place of upstream's confidence anchors.
- **Language.** Answers, notes and pull request text in the user's language.
