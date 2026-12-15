# Upstream sources

The review piece starts from Compound Engineering's `ce-code-review` and combines it with parts of three other skills. Each source's license is in `LICENSES/`. This file names, for each source, what was copied and what we changed, so upstream fixes can be pulled later.

## Base: Compound Engineering, `ce-code-review` (MIT)

- Repository: https://github.com/EveryInc/compound-engineering-plugin
- Commit: `b2fe66d39290a23108a24b97ade6bfbfd746fce7`
- Path: `skills/ce-code-review/`
- License: MIT, Copyright (c) 2025 Every, in `LICENSES/compound-engineering-plugin.txt`

Copied, then changed:

| Ours | Theirs |
|---|---|
| `references/personas/correctness.md`, `adversarial.md`, `testing.md`, `security.md`, `performance.md`, `reliability.md`, `maintainability.md`, `api-contract.md`, `data-migration.md`, `frontend-races.md`, `agent-native.md`, `previous-comments.md` | `references/personas/<name>-reviewer.md` |
| `references/personas/standards.md` | `references/personas/project-standards-reviewer.md` |
| `references/subagent-template.md` | `references/subagent-template.md` |
| `references/diff-scope.md` | `references/diff-scope.md` (unchanged) |
| `references/action-class-rubric.md` | `references/action-class-rubric.md` |
| `references/findings-schema.json` | `references/findings-schema.json` |
| `scripts/findings_mechanics.py` | `scripts/findings-mechanics.py` |

Rewritten from (ideas and rules kept, text new): `SKILL.md`, `references/scope.md` (from `references/scope.md` and `references/intent-and-plan.md`), `references/code-review.md` (from `references/modes-and-output.md`, `references/depth-paths.md`, `references/persona-catalog.md`, `references/select-and-route.md`), `references/dispatch.md` (from `references/dispatch-reviewers.md`), `references/report.md` (from `references/modes-and-output.md` and `references/review-output-template.md`).

Our changes:

- **Another model family, through `roles.md`.** The base's cross-model peer (a detached job that shells out to another vendor's CLI: `cross-model-review.md`, `cross-model-recovery.md`, `scripts/cross-model-adversarial-review.sh`, `scripts/peer-job-runner.py`) is replaced by the `reviewers` role and `orchestrate` (T3 `delegate_task`). At least one reviewer must come from another family than the author; without one that completes, the verdict is BLOCKED. The base treated a failed peer as non-blocking.
- **Never fall back.** The base re-spawned a refused model on the session model (`subagent-model.md`); we record the reviewer as not run and say so.
- **Concrete failure case.** Every finding has a required `failure_case`; the merge drops findings without one.
- **Quote check in the script.** The merge checks that each `first_evidence` quote is really at the cited line and demotes it when it is not.
- **Corroboration by family.** The merge promotes a finding only when an independent reviewer from another family than the author agrees (the base: only a verified cross-model peer). The host's own read (the base's `fast-pass`, renamed `host`) is capped and never independent.
- **No reviewer files.** Reviewers return their full JSON (they may run on another provider without our disk); `review.py record` saves it. The base's compact return plus artifact file is gone.
- **Documents too.** Plans, specs and docs are reviewed with document personas and a round loop (see egm below).
- **Two axes.** `spec` is a new persona and the standards persona carries the smell baseline (see Matt Pocock below); the report keeps them in their own sections.
- **Output.** Plain-language findings (see ponytail below) in the user's language, a Reviewers line naming the agent and model of each reviewer, and verdicts `Ready`, `Ready with fixes`, `Not ready`, `BLOCKED`.
- **Two depths, not three.** Small and full. The base's lite path (no subagents) is gone, because every review needs a cross-family reviewer.
- Dropped, because they depend on things we do not ship: the CE artifact root and `config.yaml`, Compound Packs (`scripts/packs-resolve.py`), `learnings-researcher` and the `solutions/` corpus, `deployment-verification-agent`, the stage cost log (`scripts/run-log.py`), the scope helper (`scripts/review-scope.py`; its size facts are now the agent's judgment in `code-review.md`), the validator pass (`validator-batch-template.md`; replaced by the quote check, cross-family corroboration and the host's own check), the finish leaves (`finish-input.md`, `finish-merge.md`, `finish-report.md`), triage groups, the quick-review short-circuit, `mode:agent` tokens (callers ask for JSON in words), and the protected-artifacts rule.
- Edits inside copied files: CE names removed; `project-standards` renamed `standards` and its protected-artifact example dropped; personas' output examples gained `model`; the template's output contract, rules and slots rewritten for full returns, `failure_case`, and code or document targets; schema gained `model`, `failure_case`, `paraphrase` and required `first_evidence`, and lost the validator fields; the rubric lost its CE stage references and protected-artifacts section.

## Combined: egm, the Elephant-Goldfish Model (Apache-2.0)

- Repository: https://github.com/google/elephant-goldfish-model
- Commit: `2718d152bacfe5ca7ae0f271b5585017f7709d09`
- License: Apache-2.0, Copyright 2026 Google LLC, in `LICENSES/elephant-goldfish-model.txt`. The repository has no NOTICE file at this commit, so there is none to carry.

| Ours | Theirs |
|---|---|
| `references/personas/comprehension.md` | `agents/comprehension.md` |
| `references/personas/design-critic.md` | `agents/design_critic.md` |
| `references/personas/implementation-readiness.md` | `agents/implementation_readiness.md` |
| `references/standards/feature-spec.md` | `resources/document_standards/feature-spec-standard.md` |
| `references/standards/implementation-readiness.md` | `resources/document_standards/implementation-readiness-standard.md` |
| `references/document-review.md` (adapted) | `skills/egm-review-loop/SKILL.md`, `skills/egm-resolve/SKILL.md` |

Each adapted file carries a header saying it was changed. Our changes: the roles are renamed and no longer call themselves goldfish; the brainstorm mode is dropped; reviewers return our findings JSON with a failure case, Blocker/Major/Nit mapped to P1/P2/P3; the comprehension paraphrase is a JSON field; reviewers start through `orchestrate`, with one from another family every round; the round rules (clean round, two consecutive clean rounds, cap of 5, settled and fixed findings, churn) are enforced by `scripts/review.py`; the per-round user confirmation is replaced by one question at the cap or on churn; a report-only review stops at the first unclean round; the five-stage pipeline of `egm-review`, the synthesizer, zoom-out, structural, style and codebase-details reviewers are not taken (prose style goes to our `style` piece); the implementation-readiness standard lost a reference to egm's phase numbering.

## Combined: ponytail, `ponytail-review` (MIT)

- Repository: https://github.com/DietrichGebert/ponytail
- Commit: `c01848810e995f356b91dfcf5d1d24fa8c5dda67`
- Path: `skills/ponytail-review/SKILL.md`
- License: MIT, Copyright (c) 2026 DietrichGebert, in `LICENSES/ponytail.txt`

Taken: the rule "every finding needs a concrete case; no case, no finding" (now the `failure_case` field, enforced by the merge), "re-read the lines and confirm before you report", and the report layout (what the change does; numbered findings with What this is / Problem / Fix / If we skip it; Must fix, Should fix, Nice to have; a Not checked line). Not taken: the lean and load checklists (our personas cover them) and the `shortcut:` comment convention.

## Combined: Matt Pocock's skills, `code-review` (MIT)

- Repository: https://github.com/mattpocock/skills
- Commit: `665a2d04a818b88e57e5f535f958794134857c25`
- Path: `skills/engineering/code-review/SKILL.md`
- License: MIT, Copyright (c) 2026 Matt Pocock, in `LICENSES/mattpocock-skills.txt`

Taken: the two axes, Spec and Standards, reported separately and never reranked against each other; the spec search order (issue references, a path from the user, a matching spec file); the Spec brief (missing or partial, implemented wrong, unrequested behavior, quote the spec line), now `references/personas/spec.md`; the Fowler smell baseline with its two rules (the repository overrides; always a judgment call), now in `references/personas/standards.md`. Not taken: the issue-tracker setup skill and the rule to ask for the fixed point (we infer the base and never ask mid-review).

## New in State of the Art

`scripts/review.py` (preflight with model families from `roles.md`, run state outside the project with the research piece's project key, record, merge, resolve, round rules, verdict), `references/dispatch.md`'s cross-family routing, `references/personas/spec.md`'s structure, and the tests in `tests/test_review.py`.
