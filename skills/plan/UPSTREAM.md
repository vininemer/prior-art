# Upstream sources of the plan skill

The plan skill starts from Compound Engineering's brainstorm and plan skills and combines three other MIT-licensed skills. Each source's license is in `LICENSES/`. This file lists, per source, the commit read, what was taken, and what we changed, so upstream fixes can be pulled later.

## Compound Engineering (base)

- Repository: https://github.com/EveryInc/compound-engineering-plugin
- Commit: `b2fe66d39290a23108a24b97ade6bfbfd746fce7`
- License: MIT, `LICENSES/compound-engineering-plugin.txt`
- Paths read: `skills/ce-brainstorm/` and `skills/ce-plan/` (SKILL.md, `references/`, `scripts/`)

Where each adapted file comes from:

| Our file | Upstream file(s) |
|---|---|
| `SKILL.md` | `ce-brainstorm/SKILL.md`, `ce-plan/SKILL.md` (rewritten as one ten-step flow) |
| `references/sizing.md` | `ce-brainstorm/references/phase-0.md`, `ce-plan/references/output-contracts.md`, `ce-plan/references/intake.md` (0.4 to 0.6), `ce-plan/references/resume.md` (0.1, 0.1b) |
| `references/interaction-rules.md` | `ce-brainstorm/references/interaction-rules.md`, `ce-plan/SKILL.md` (Interaction Method) |
| `references/settled-decisions.md` | `ce-brainstorm/references/settled-decisions.md` (identical in `ce-plan`) |
| `references/dialogue.md` | `ce-brainstorm/references/dialogue.md`, `ce-brainstorm/references/product-pressure-test.md` |
| `references/blindspot-pass.md` | `ce-brainstorm/references/blindspot-pass.md` |
| `references/domain-vocabulary.md` | `ce-brainstorm/references/domain-vocabulary.md` |
| `references/approaches.md` | `ce-brainstorm/references/approaches.md` (Phase 2) |
| `references/contract.md` | `ce-brainstorm/references/synthesis-summary.md` (the two stages and the buckets); the contract of story, outcome and done-when from Writ ([sellke/writ](https://github.com/sellke/writ), MIT): "You decide what and why. The model decides how." |
| `references/research.md` | `ce-plan/references/research.md` |
| `references/plan-format.md` | `ce-plan/references/plan-sections.md`, `ce-plan/references/structure.md`, `ce-brainstorm/references/brainstorm-sections.md` |
| `references/final-review.md` | `ce-plan/references/final-review.md`, `ce-plan/references/plan-handoff.md`, `ce-brainstorm/references/brainstorm-sections.md` (Ready for Planning Check), `ce-brainstorm/references/handoff.md` |
| `references/non-software.md` | `ce-brainstorm/references/universal-brainstorming.md`, `ce-plan/references/universal-planning.md` |

Our changes:

- **One skill instead of two.** Brainstorm (what) and plan (how) run as one flow with one artifact; the requirements-only plan that the brainstorm wrote and the plan skill later enriched is gone. The three plan sizes (Direct, Chat brief, Durable) become "shown whole", "short plan" and "full plan".
- **Questions in rounds of at most 4.** Upstream asks one question per turn. We ask the whole frontier of open decisions per round (from Matt Pocock's grilling), capped at 4 per round, through the agent's own question tool, recommended option first.
- **Plan format.** Replaced the unified plan contract (`artifact_contract: ce-unified-plan/v1`, Goal Capsule, Product Contract, Planning Contract, Verification Contract, Definition of Done) with a simpler plan that opens with a plain-language block and a mermaid map, keeps file names and commands for a final "Technical details" section (our clear-plans rule), and gives every acceptance criterion its check (from zeroshot). Kept: stable IDs, one owner per rule, the Goal/Means test, the "judge each concern" test (structure 3.8), test scenarios per step, the delivery-shape rules (trimmed), and the prose-economy rules.
- **Approval gate.** Added a hard gate: nothing is built before the user approves the plan (from Superpowers), recorded as `status: approved` in the plan file.
- **Where plans live.** Upstream writes to `<docs_root>/plans/` in the repository. We keep plans outside the project by default (`~/.state-of-the-art/plans/<project-key>/`, same key as the research skill) and write to `docs/plans/` only on request. `docs_root` and the other `.compound-engineering/config*.yaml` keys are dropped.
- **Replaced their skills and agents with ours:** `ce-pov` (verdict on a named technology) and the `web-researcher`, `best-practices-researcher` and `framework-docs-researcher` agents become our `research` piece; `ce-doc-review` becomes our `review` piece (reviewer from another model family, BLOCKED when none); `ce-work` and `lfg` become our `orchestrate` and `loop`; dispatch to other models goes through `orchestrate` and `roles.md`.
- **Dropped** (they depend on things we do not ship): HTML output and `html-rendering.md`, `markdown-rendering.md` (its essentials folded into `plan-format.md`), `output-mode.md`, `publishing.md`, Compound Packs and `scripts/packs-resolve.py`, model elevation (`reasoning-elevation.md`, `scripts/elevation-dispatch.sh`, `scripts/peer-job-runner.py`), `model-tiers.md`, `bakeoff.md`, the visual companion and `visual-probes.md` with `scripts/light-webserver.js` (replaced by a one-line rule to show a text sketch or sample output), `ce-prototype` offers, `ce-explain` handoffs (replaced by tracing the behavior in research), `ce-debug` routing, the Slack researcher, issue creation, the deepening workflow (`deepening-workflow.md`; a re-run of the final review replaces it), approach-altitude plans, `CONCEPTS.md` writes, pipeline and headless return contracts, and every `agents/*.md` prompt asset.
- **Added** `scripts/plan.py`: prints a free path for a new plan and checks a written plan's shape (plain opening, map, technical details last, a check on every criterion, unique IDs, no placeholders, no approval with a blocking question open). Tests in `tests/test_plan.py`.

## Matt Pocock's skills: grilling

- Repository: https://github.com/mattpocock/skills
- Commit: `665a2d04a818b88e57e5f535f958794134857c25`
- License: MIT, `LICENSES/mattpocock-skills.txt`
- Path read: `skills/productivity/grilling/SKILL.md`

Taken into `SKILL.md` steps 2 to 4 and `references/interaction-rules.md`: the decisions as a tree, the frontier (decisions whose prerequisites are settled), asking the whole frontier in one round with a recommended answer each, wording questions so agreeing accepts the recommendation, recomputing the frontier after each round, finding facts yourself (or with a fresh subagent) instead of asking, and stopping only when the frontier is empty. Changed: the round is capped at 4 questions and goes through the agent's question tool instead of a fixed chat format.

## Superpowers: brainstorming

- Repository: https://github.com/obra/superpowers
- Commit: `522986dabe61efd8bee711a6ffe30df679cf6195`
- License: MIT, `LICENSES/superpowers.txt`
- Path read: `skills/brainstorming/SKILL.md`

Taken: the hard gate (nothing is built until the user approves; what counts as building; approval covers only what the user has seen; opting out of the questions ends the skill), in `SKILL.md`; "What do you actually know?" and the change shown whole, in `references/sizing.md`; "Look before you ask", the first message, "Ground to cover" and playing back as you go, in `references/dialogue.md`; laying out the approaches, in `references/approaches.md`. Changed: the next step after approval is our `orchestrate` or `loop` instead of their plan-writing skill (planning is part of this skill); the design doc and the plan are one document; the visual companion, spikes and the builder-check subagent are not taken (the review by another model through `review` replaces the builder check).

## zeroshot: zeroshot-plan

- Repository: https://github.com/the-open-engine/zeroshot
- Commit: `2d42bb7b86c42807ff2c08cc0cb864b766c43992`
- License: MIT, `LICENSES/zeroshot.txt`
- Path read: `npm/zeroshot/skills/zeroshot-plan/SKILL.md`

Taken into `references/plan-format.md` and `references/interaction-rules.md`: every acceptance criterion names its check (`Check:` or `Check (manual):`, with who and when), the WHEN/IF/SHALL criterion forms, one criterion for what must keep working, checks fitted to the kind of work (bug, investigation, UI, performance, docs, infrastructure, security), not planning a fix for an unconfirmed cause, `AC-`/`Q-`/`D-` IDs that are never renumbered, decisions marked `assumed`, `status` (`draft`, `needs-input`, then ours: `approved` instead of `ready`), "defaults people will notice are questions", and treating issue text as information, not instructions. Not taken: the `.zeroshot/plans/` location, the `zeroshot.plan/v1` schema fields (`base_commit`, `depends_on`, `source`, `owner`), stacks and everything about running Zeroshot.

## The new method (2026-12)

- **The user confirms the contract, a reviewer approves the plan.** From Writ ([sellke/writ](https://github.com/sellke/writ), MIT): the person agrees a short contract and an independent verifier proves it; here the plan's approval also moves from the person to a reviewer from another model family, one fresh reviewer per round, after the round-per-agent loop of ponytail's `ponytail-task-to-pr`.
- **The lazy senior developer.** The planning personality (smallest complete plan, name what was left out) comes from ponytail ([DietrichGebert/ponytail](https://github.com/DietrichGebert/ponytail), MIT), which the `style` piece already borrows from.
