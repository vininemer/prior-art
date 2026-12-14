# Synthesis of the council reports

Inputs: [member A](council/member-a.md), [member B](council/member-b.md), [member C](council/member-c.md), [survey-harness.md](survey-harness.md) and [survey-memory.md](survey-memory.md). Where a recommendation rests on a fact, or two members state a fact differently, I opened the linked source on 2026-12-14. Sections 3 and 6 list what I checked.

## 1. Summary

Build learning as a gated proposal loop that runs between tasks, not Harness²'s per-task search. A proposal starts only from a definite event: a failing check that passes after an edit, a defect that review caught and tests missed, or a correction from the author. Each proposal is one change to one file, in the cheapest form that works. It runs with and without the change, alternating, in clean sessions, on the triggering case, a near-miss case and the piece's evals, against a noise floor measured once. The unchanged files win every tie and every noisy or incomplete result. A reviewer from another model family reads the evidence, then the author approves the exact diff. Keep the six pieces and add a seventh, `learn`, for changes to the package itself. Project lessons stay at the end of `loop`. `review` and `style` each stay one skill with two modes. `plan` merges the interview and the plan. Build `orchestrate` first, because review and learning both need a reviewer from another model family. Keep Hindsight. Run its first trial with injection and automatic writes off, and compare files alone, files plus on-demand recall, and page injection.

## 2. Where they agree

1. **Harness² never lets the unchanged harness win, and State of the Art must reverse that** (A, B, C). [selection.py](https://github.com/google-research/harness2/blob/main/harness2/core/selection.py) calls `del base` and says "there is no abstention by construction". At k=1 it delivers the single final "without a selector session". The [DataCamp run](https://www.datacamp.com/tutorial/google-harness-2-tutorial) went from 58.70% to 23.91%.
2. **Harness² costs too much per task for daily work** (A, B, C). [ledger.py](https://github.com/google-research/harness2/blob/main/harness2/core/ledger.py): "R = 4k rollouts and P = 3k improvement stages". Selection and reflection come on top.
3. **Borrow Harness²'s experience record** (A, B, C). [library.py](https://github.com/google-research/harness2/blob/main/harness2/core/library.py) stores an entry only when `cue`, `lesson` and `evidence` are all set. The reflector in [prompts.py](https://github.com/google-research/harness2/blob/main/harness2/core/prompts.py) prefers `confounded` when several components changed, and says "Adoption alone never establishes that an edit helped".
4. **Trigger learning at a fixed point, not through a standing "be active" instruction** (A, B, C). In [bmo](https://ngrok.com/blog/bmo-self-improving-coding-agent), a capture skill fired "twice across 60+ sessions". An end-of-session template "worked every single time". Hermes's "Be ACTIVE" prompt ([background_review.py](https://github.com/NousResearch/hermes-agent/blob/main/agent/background_review.py)) is the counterexample.
5. **Write a project lesson in its cheapest durable form, or write nothing** (A, B, C). [ce-compound](https://github.com/EveryInc/compound-engineering-plugin/blob/main/skills/ce-compound/SKILL.md): test, lint rule, standard or learning; "One learning per run"; "If the counterfactual fails, write nothing".
6. **Never write to files the author wrote by hand. Propose a diff** (A, B, C). [autoharness](https://github.com/tigerless-labs/autoharness/blob/main/README.md) "records a suggestion instead of a duplicate" for owners it cannot write.
7. **Archive, never delete** (A, B, C). In autoharness, "moving it back revives it". Hermes's curator "never auto-deletes" ([curator.md](https://github.com/NousResearch/hermes-agent/blob/main/apps/docs/content/en/user-guide/features/curator.md)).
8. **Keep rejected proposals where the next proposer reads them** (A, B, C). wikiskill keeps them "so future proposers don't repeat them" ([README](https://github.com/ashutoshsinghpr7/wikiskill/blob/main/README.md)). C adds: out of normal retrieval.
9. **Patch, never rewrite** (A, B, C). ACE's [curator prompt](https://github.com/ace-agent/ace/blob/main/ace/prompts/curator.py): "The current ACE implementation only supports ADD operations."
10. **Drop pstack's model fallback. Stop when a target is missing** (A, B, C). [poteto-mode](https://github.com/chhoumann/t3-pstack/blob/main/plugins/pstack/skills/poteto-mode/SKILL.md) falls back to "another target of the same family … then omit `target`".
11. **Plan is one skill. It asks in frontier rounds of at most four questions, recommendation first** (A, B, C). [grilling](https://github.com/mattpocock/skills/blob/main/skills/productivity/grilling/SKILL.md): "Ask the whole frontier in one round".
12. **Review is one skill with a plan mode and a code mode. Reviewers start fresh** (A, B, C). [EGM](https://github.com/google/elephant-goldfish-model/blob/main/skills/egm-review-loop/SKILL.md): "A Goldfish runs in a fresh context with no conversation history."
13. **Style is a short standing rule plus cleanup on demand. Prose cleanup keeps every fact** (A, B, C). [ce-noslop](https://github.com/EveryInc/compound-engineering-plugin/blob/main/skills/ce-noslop/SKILL.md): "every fact, number, name, quote, and citation in the input survives".
14. **Research keeps the existing skill through the rename** (A, B, C). [pa.py](../../skills/prior-art/scripts/pa.py) already gates in a script.
15. **Memory: keep Hindsight, keep rules in repository files, shrink injection, add retirement after backsight** (A, B, C). [coding-agents guide](https://github.com/hindsightai/hindsight/blob/main/hindsight-docs/docs-integrations/coding-agents.md); [backsight](https://github.com/Barben360/backsight/blob/main/README.md): "it is retired, never deleted".
16. **One shared Stop hook, capped at three blocks** (B, C; A ties a trigger to the same cap). This reuses [pa.py](../../skills/prior-art/scripts/pa.py).

## 3. Where they disagree

### 3.1 Where package learning lives

- **A:** split `loop` into `loop` and `learn`. `learn` holds project lessons, package changes and pruning.
- **B:** a seventh piece, `evolve`, or `loop evolve`, for package changes. Project lessons stay in `loop`.
- **C:** one `loop` with two separate outcomes and stores.
- **Evidence:** bmo: "self-improvement for bmo only works when it's the main task, not a background directive". B also cites dragonhoard, which does not support the point (section 6). C's concern is that "a pending lesson must never delay an otherwise complete delivery". A split meets that concern.
- **Judgment:** split along B's line, with A's name. Project lessons run inline at the end of `loop`. Package changes run in `learn`, between tasks, with their own trigger, evals and budget.

### 3.2 How strict the gate is

- **A:** the trigger case passes at least 2 of 3 runs with the change and at most 1 of 3 without it, by more than the A/A floor.
- **B:** strict improvement, no near-miss misfires, at most 15% overhead, 2–3 repeats. B cites S-Code's `CountOK`.
- **C:** an observable gain with nothing lost. A tie, a split result or a spent budget keeps the current version. Stop after a failed first pair.
- **Sources checked:**
  - [noise-floor.md](https://github.com/EveryInc/compound-engineering-plugin/blob/main/skills/ce-retune/references/noise-floor.md) found "a 7.12x spread on identical code";
  - reharness: "10–17% of tasks flip between two runs of one package" ([README](https://github.com/e13ven-arch/reharness/blob/main/README.md));
  - S-Code's `CountOK` is "P_cand + 1 ≥ P_base" over five attempts per arm ([paper](https://arxiv.org/html/2612.07455v1)). That is a no-worse rule, not strict improvement.
- **Judgment:** the author ruled out fixed pass rates this round, so the script enforces the procedure (section 4.1), not a number. A's 2-of-3 rule is a good default bar for a proposer to write down. It should not be a constant in the package.

### 3.3 How unused items get archived

- **A:** Hermes's 14- and 30-day thresholds as a start, archiving only never-loaded and never-viewed items, with a review every 90 days.
- **B:** usage per eligible request, never calendar days.
- **C:** check whether the item had chances to be used.
- **Source checked:** [autoharness](https://github.com/tigerless-labs/autoharness/blob/main/README.md) counts "loads over the requests that arrived since the symbol was created", calling it "the wall-clock replacement". It archives "only a symbol that was never loaded *and* never viewed".
- **Judgment:** B and C. Use the usage rate and the never-loaded-and-never-viewed rule. Keep A's 90 days, from S-Code's expiry, as a review date, not as a reason to archive.

### 3.4 Whether self-learning-agent's held-out test is a real test

- **A:** "the cheapest honest gate I found".
- **B and C:** a model imagines the outcome.
- **Source checked:** [curate.js](https://github.com/leandromaiam-code/self-learning-agent/blob/main/skills/self-learning-agent/scripts/curate.js) asks: "Imagine the session started with this skill available … would the work have been done the right way". Nothing runs.
- **Judgment:** B and C. Keep the hold-out of the newest case. Use the opinion only to reject weak drafts cheaply.

### 3.5 Which form a change takes first

- **A:** script or hook, then skill, then always-on text. A credits this order to Harness² and pstack.
- **B:** code, hook or lint over prose, citing DSHRSI and reharness.
- **Sources checked:**
  - Harness²'s editor prompt lists "a SKILL … the default form for new instruction" first, then script, subagent and plugin, with always-on text last ([prompts.py](https://github.com/google-research/harness2/blob/main/harness2/core/prompts.py));
  - reharness's survey cites AutoSaddler: "steering regresses 17% vs 8%" ([survey](https://github.com/e13ven-arch/reharness/blob/main/docs/SURVEY_RSI_FRAMEWORKS.md), second-hand);
  - DSHRSI's tighten-only hooks cut one failure from "16 of 310" to "3 of 310", though "Neither of the two made more tasks pass" ([README](https://github.com/qybaihe/dshrsi/blob/main/README.md)).
- **Judgment:** a deterministic mistake gets a script or hook. A procedure with a clear trigger gets a skill. Always-on text comes last and must cut something to pay for itself. Credit Harness² only for "always-on last".

### 3.6 Cross-project promotion

- **A:** a lesson seen in two or more repositories becomes a package proposal, as in [ECC](https://github.com/affaan-m/ECC/blob/main/skills/continuous-learning-v2/SKILL.md) ("Project → global when seen in 2+ projects").
- **C:** skip promotion by frequency, so "one repository's workaround cannot silently become everyone's rule".
- **Judgment:** both hold if recurrence only opens a proposal and never promotes a lesson by itself. The proposal still goes through the full gate.

### 3.7 The review loop

- **A:** for plans and docs, EGM's "Two consecutive clean rounds. One clean round is not enough", with a cap of 5.
- **B:** leave "EGM's 5-stage pause loop" as too interactive, keep Goldfish isolation, and require a receipt from two model families.
- **C:** EGM's history-free review for plans.
- **Evidence for a second model:** in [gstack](https://github.com/garrytan/gstack/blob/main/README.md), the second-model reviewer alone added +14.4 points on Opus and +10.0 on GPT-6.2 Sol.
- **Judgment:** the gap is smaller than it looks. B objects to pausing for the author, not to convergence. Take the two-clean-rounds rule and the cap, with no pause between rounds. Code mode and every `learn` gate need a reviewer from another family; without one the result is `BLOCKED: independent review`, as in pstack.

### 3.8 What research adds

- **A:** search past threads first, citing Hermes's session search and `t3_thread_search` (seen, not tested).
- **B:** keep raw sources on disk and add a quick-verdict exit.
- **C:** primary sources only, with no mandatory background delegation.
- **Judgment:** take B's two additions, since `learn` needs primary material. Make past-thread search an optional lane until a test shows it helps. No mandatory delegation.

### 3.9 Plan borrowings

The members split on Agent OS, Spec Kit, BMAD and Floorplan. None of these choices comes with evidence. Keep what a test can check:
- a `plan.py lint` script (A, B);
- C's test that "a fact already in the repository consumes no question";
- a size fast path (B's three-file path, or C's Superpowers sizing rule).

Drop personas, multi-file spec chains and generated sites.

### 3.10 Size of the standing style rule

- **A:** "a few lines".
- **B:** about 35 lines, after ponytail's 30-line rule.
- **C:** short, and avoid line-count targets "that reward removing tests or checks".
- **Source checked:** ponytail's [benchmark](https://github.com/DietrichGebert/ponytail/blob/main/benchmarks/results/2026-10-07-agentic.md) loaded the plugin and compared it with "the same agent without any skill". It did not test the rule file alone.
- **Judgment:** start short and let the with/without test set the length. Use separate evals for code, English prose and Portuguese prose (A, C).

### 3.11 Memory trial settings

- **A:** `autoInject: "none"` or a small `"pages"` budget.
- **B:** inject 2–3k tokens at most and pull the rest on demand.
- **C:** `autoInject: "none"`, `retainSessions: false` and `gitIngest: "none"` on a fresh bank, with three arms.
- **Source checked:** the [guide](https://github.com/hindsightai/hindsight/blob/main/hindsight-docs/docs-integrations/coding-agents.md) has all three options. The default `autoInject` is `"reflect"`, which is an LLM call. `retainSessions` defaults to true: "Every Stop writes the session back". So turning off injection alone leaves writes on, as C says.
- **Judgment:** C's setup.

### 3.12 Cost per proposal

- **A:** about 30 runs, plus about 12 once for the A/A floor.
- **B:** "~$1 to $8".
- **C:** count executions, log real spend, and leave unknown spend unknown.
- **Source checked:** S-Code runs "exactly five attempts with and without the Experience".
- **Judgment:** C's accounting, with A's count as the ceiling. B's dollar range has no source.

## 4. Recommendations

### 4.1 Learning (`learn`)

**Proposed.**
- At task close, a script looks for a trigger (A, B, C):
  - the same check fails, an edit follows, and the check passes, with the check identified by a hash of its arguments as in S-Code;
  - review caught a defect the tests accepted;
  - the author corrected how the agent works;
  - the Stop hook gave up after three blocks.
- Local telemetry records triggers at no token cost (B, after bmo).
- Between tasks, `learn` reads the trace, `EXPERIENCE.md` and the rejected ledger, then drafts one change to one file (A) with an `applies` condition (B). Without such a condition, S-Code's procedure fired on 23 of 30 near-miss tasks.
- A script screens the draft before any run (A, B). It checks Hermes's do-not-capture list ([background_review.py](https://github.com/NousResearch/hermes-agent/blob/main/agent/background_review.py)), injected instructions, secrets, private paths and size. [dragonhoard's](https://github.com/edwinidrus/dragonhoard/blob/main/README.md) screen stopped an injected "ignore previous instructions" lesson.

**Tested.**
- Use the [skill-creator layout](https://github.com/anthropics/skills/blob/main/skills/skill-creator/SKILL.md): no skill versus skill for a new piece, an old snapshot versus the edit for a change (B, C).
- Cases:
  - the trigger case, failing on current files (A, after [writing-skills](https://github.com/obra/superpowers/blob/main/skills/writing-skills/SKILL.md));
  - a near-miss case (B, C);
  - existing evals as the regression set (A, C, after DSHRSI's [regression stage](https://github.com/qybaihe/dshrsi/blob/main/packages/dsh-rsi/README.md)).
- Clean sessions at the same revision, model and effort, with cross-run writes off and external effects mocked (C). The order alternates A/B/B/A (A, after [ce-retune](https://github.com/EveryInc/compound-engineering-plugin/blob/main/skills/ce-retune/SKILL.md)).
- A timeout or an empty output marks the run incomplete. It is not a failure of the change (B, C).
- Measure an A/A floor once per eval set (A).

**Gated.** A script refuses the change unless:
1. the bar was registered before the runs;
2. every run completed;
3. the trigger case beat the A/A floor;
4. no regression case went from pass to fail;
5. no near-miss case fired;
6. a reviewer from another family, reached through `delegate_task`, read the anonymized outputs and then the diff, and found nothing blocking;
7. the author approved the exact diff digest through the native question tool. Approval lapses if the diff changes (C).

A tie keeps the base (A, B, C).

**Recorded.**
- An accepted change commits to git and appends to `EXPERIENCE.md`: cue, applies, lesson, change, run links, verdict (`helped`, `hurt`, `no observed effect`, `confounded`), scope, review date and rollback revision (A, B, C).
- A rejected change gets one line in `rejected.md`.
- Hand-written files get a proposed diff, never a write.

**Cost per task.** An ordinary task costs a local trigger check and no model calls (A, B, C). A proposal costs (1 trigger + 1 near-miss + about 4 regression cases) × 2 arms × 2–3 repeats, which is 24–36 runs, plus one proposer call and one review. Stop after a failed first pair (C). The A/A floor adds about 12 runs once per eval set (A). Log tokens, time and spend per run (C). Harness² instead spends 4 rollouts and 3 improver stages on every task at k=1.

**What can go wrong.**
- **A worse change wins.** The base stays in the pool and wins ties.
- **Noise reads as gain.** Use the A/A floor and a bar written in advance.
- **Overfitting to one case.** Use the near-miss case and the regression set.
- **A judge that prefers its own output.** Use script assertions and another model family.
- **Refusals dressed up as lessons.** The screen rejects them.
- **The library grows.** Archive by usage rate.
- **Few tasks.** Most proposals will end "not proven", and that is the intended outcome (A).

### 4.2 research

Keep the skill and rename it (A, B, C).
- Keep the old run directory and `PRIOR_ART_HOME` working (B, C).
- Store fetched sources under the run directory (B).
- Add a quick-verdict exit (B).
- Add past-thread search as an optional lane (A).
- Add C's tests: a mirrored article, a missing candidate, and a claim citing an unrelated long page.
- Leave out deer-flow and mandatory delegation (A, B, C).

### 4.3 plan

One skill (A, B, C).
- Read the code, the standards and `docs/learnings/` before asking. "Finding _facts_ is your job" ([grilling](https://github.com/mattpocock/skills/blob/main/skills/productivity/grilling/SKILL.md)).
- Ask in frontier rounds of at most four questions.
- Nothing is built before approval ([brainstorming](https://github.com/obra/superpowers/blob/main/skills/brainstorming/SKILL.md); A, B).
- Every criterion names a check ([zeroshot-plan](https://github.com/the-open-engine/zeroshot/blob/main/npm/zeroshot/skills/zeroshot-plan/SKILL.md), MIT; B, C).
- `plan.py lint` checks the summary, the Mermaid map, the criteria and the cited learnings (A, B).
- Plan review moves to `review` (A).

### 4.4 orchestrate

Build this piece first (B).
- One `roles.md` in pstack's `<provider>/<model>` format (A, B, C).
- A script checks roles against `orchestrator_capabilities` and stops on a missing target (A, B, C).
- Fresh workers and a worktree per parallel writer. The host re-checks every diff itself ([ce-work](https://github.com/EveryInc/compound-engineering-plugin/blob/main/skills/ce-work/SKILL.md); A, B, C).
- A dispatch ledger line per step (A, B, C).
- Other hosts such as pi and Hermes ACP are compatibility tests, not dependencies (C).
- Per-model overlays are added only after evals show drift (A).

### 4.5 review

One skill with two modes (A, B, C).
- **Code mode:**
  - spec and standards axes ([code-review](https://github.com/mattpocock/skills/blob/main/skills/engineering/code-review/SKILL.md));
  - ponytail-review's "concrete failure case or no finding", with a caller trace (B, C);
  - proof by a run on request, from pstack's `interrogate` (A, B);
  - a reviewer from another family, or `BLOCKED`.
- **Plan mode:** Goldfish reviewers, two clean rounds, cap 5 (A).
- `review.py` merges findings by root cause, checks that cited paths exist, and writes a receipt tied to the commit, which the Stop hook reads (B, C).
- C's test: two reports of one defect plus a unanimous claim that a guard disproves. Only the defect survives.

### 4.6 style

One skill: a short standing rule plus cleanup on demand (A, B, C).
- Code follows ponytail's reuse order and deslop's diff scope.
- Prose uses ce-noslop's modes. A script checks that numbers, code, URLs and placeholders survive, and that a second edit pass changes nothing (A, C).
- Copy ponytail's with/without benchmark design ([benchmarks](https://github.com/DietrichGebert/ponytail/blob/main/benchmarks/README.md); A).

### 4.7 loop

- Request to pull request through lfg's routes: plan, defect or direct change. Merge, force-push and deletion stay with the author ([lfg](https://github.com/EveryInc/compound-engineering-plugin/blob/main/skills/lfg/SKILL.md); A, B, C).
- "Two failed attempts at the same issue mean BLOCKED" (dragonhoard; A, B).
- The Stop hook needs a review receipt and a passing check on the same revision. A new edit invalidates both (B, C).
- ce-compound runs at the end of the cycle (A, B, C).
- A lesson never delays delivery (C).
- Package changes go to `learn`.

### 4.8 Memory

Keep Hindsight (A, B, C). It is MIT ([LICENSE](https://github.com/hindsightai/hindsight/blob/main/LICENSE)), installs from wheels on Windows, and covers all three agents.
- **Trial setup:** `autoInject: "none"`, `retainSessions: false` and `gitIngest: "none"` on a fresh bank (C).
- **Trial arms:** files alone, files plus on-demand recall, and page injection. Run recurring, unrelated and deliberately contradicted tasks. Measure solved cases, new failures, corrections, injected tokens and spend (C). Hindsight's own benchmark says "Accuracy is not what moves"; corrections and cost do.
- **Division of labor:** rules stay in git files; Hindsight holds history (A, B, C).
- **Retirement:** add a retire path after `memory_credit`. The open aging bug ([#7349](https://github.com/hindsightai/hindsight/issues/7349)) shows that recency alone is unsafe.
- **Fallback:** if recall adds nothing reproducible, run on files alone (C).
- **Alternatives to watch:**
  - ai-memory, while its native Windows support is "Experimental" ([matrix](https://github.com/akitaonrails/ai-memory/blob/main/docs/support-matrix.md); B);
  - Engram, if cost becomes the problem (C).

## 5. Gaps

These are the tools the members say are missing from the study list. I could not confirm list membership, because the list is in a file this review was told not to open. Every link returned HTTP 200 on 2026-12-14.

- **Eval runners**
  - [promptfoo](https://github.com/promptfoo/promptfoo): A, B, C;
  - [skill-creator](https://github.com/anthropics/skills/tree/main/skills/skill-creator) and its blind comparator: B, C;
  - [Inspect AI](https://github.com/UKGovernmentBEIS/inspect_ai): B;
  - [Harbor](https://github.com/harbor-framework/harbor): C;
  - [ponytail's agentic benchmark](https://github.com/DietrichGebert/ponytail/tree/main/benchmarks/agentic): A.
- **Gate design**
  - [ce-retune](https://github.com/EveryInc/compound-engineering-plugin/blob/main/skills/ce-retune/SKILL.md): A;
  - [WikiSkill paper](https://arxiv.org/abs/2608.27454): A;
  - SkillGen: A. S-Code calls it "the closest work". No link found;
  - [autoresearch](https://github.com/karpathy/autoresearch): B.
- **Harness evolution**
  - [GEPA](https://github.com/gepa-ai/gepa): A, B;
  - [Meta-Harness](https://github.com/stanford-iris-lab/meta-harness): B;
  - [AutoSaddler](https://github.com/microsoft/AutoSaddler): B;
  - [StarHarness](https://github.com/ServiceNow/StarHarness): B;
  - [RRSI](https://github.com/google-research/rrsi): B.

  B read the last four through reharness's survey only.
- **S-Code's code:** [sai-foundation/s-code](https://github.com/sai-foundation/s-code) (A). It exists; nobody read it.
- **Memory**
  - [AMB sdebench](https://agentmemorybenchmark.ai/dataset/sdebench): A;
  - [OKF agent memory](https://github.com/okf-memory/okf-agent-memory): B.
- **Task state:** [Beads](https://github.com/steveyegge/beads) (B).
- **Sources other members could not find**
  - [zeroshot](https://github.com/the-open-engine/zeroshot): B, C, MIT;
  - [requirements-interview](https://github.com/hansonkim/agent-skills/blob/main/skills/requirements-interview/SKILL.md): C, MIT.

## 6. Claims checked and found wrong or unsupported

1. **A: the form order, script before skill, "follows Harness²'s cost order".** Harness² lists the skill first and the script second.
2. **A: self-learning-agent's test is "the cheapest honest gate".** The test is a model imagining the outcome ([curate.js](https://github.com/leandromaiam-code/self-learning-agent/blob/main/skills/self-learning-agent/scripts/curate.js)).
3. **A: self-learning-agent "has it right" on hand-written skills.** Its [README](https://github.com/leandromaiam-code/self-learning-agent/blob/main/README.md) says: "Hand-made skills can still receive *improve* edits". That breaks the author's rule.
4. **A: zeroshot and requirements-interview were not found.** Both exist under MIT.
5. **B: requirements-interview has no upstream with a license.** hansonkim/agent-skills is MIT. C says its text differs from the installed copy, so the link between the two is unproven.
6. **B: scoping is Harness²'s "largest ablation in Table 3".** In [Table 3](https://arxiv.org/html/2610.14224), removing scoping costs 2.9 and 3.7 points, and removing the library costs 3.1 and 1.8. Scoping is the largest only on JobBench.
7. **B: "selective diff composition" is in proposer.py.** [proposer.py](https://github.com/google-research/harness2/blob/main/harness2/core/proposer.py) runs improver sessions. Composition is in prompts.py, and the composer may also "ADOPT ONE WHOLESALE" or keep the base.
8. **B: bmo and dragonhoard show that live work and meta-editing "degrade each other".** [dragonhoard](https://github.com/edwinidrus/dragonhoard/blob/main/README.md) says nothing of the kind. bmo supports only that learning works as a main task.
9. **B: telemetry "fixed it" in bmo.** The post praises telemetry. What it says "worked every single time" is the end-of-session template.
10. **B: `CountOK` is listed under strict improvement.** It admits a candidate one pass worse than the base.
11. **B: removing `applies` "dropped near-miss success from 21/30 to 16/30".** The paper calls this comparison "unpaired and descriptive", and the differences "within sampling error".
12. **B: ponytail's "~30-line always-on rule" cut code by 53%.** The benchmark tested the plugin against no skill. It did not isolate the rule.
13. **B: gstack had "0/20 unforced runs".** The README says the procedure "completed the full sequence in 0 of 20 reviews". It does not say "unforced".
14. **B: "~$1 to $8" per proposal.** No source.
15. **Memory survey: claude-mem's installer covers T3 in general.** Its [README](https://github.com/thedotmack/claude-mem/blob/main/README.md) names only "Codex and Claude Code providers" for T3, as C says.

The other figures I checked held: the Harness² code facts, DataCamp's numbers, ACE's ADD-only code, S-Code's headline results, Hermes's thresholds, ce-retune's 7.12x, DSHRSI's, gstack's and agentmemory's counts, and ai-memory's Windows status.

## 7. Decisions for the author

1. **Add a seventh piece, `learn`, for package changes?** Recommended: yes, with project lessons staying in `loop`. Alternatives: B's name `evolve`, or C's single `loop`.
2. **What does the gate enforce this round?** Recommended: the procedure only, meaning a bar written in advance, complete runs, no pass-to-fail regressions, ties to the base, the A/A floor shown, a second family and your approval. No numbers are built in. Alternative: A's 2-of-3 rule as a fixed default.
3. **Budget per proposal?** Recommended: at most about 36 runs, stopping after a failed first pair, plus about 12 once per eval set. Alternative: one repeat per arm, which is cheaper and cannot tell gain from noise.
4. **Which family reviews whose proposals?** Recommended: `roles.md` maps each proposer family to a different reviewer family, and the gate reports `BLOCKED` when none is available.
5. **Hindsight during the trial?** Recommended: injection, session writes and git ingest off on a fresh bank, then keep whichever arm wins. Alternative: a small `"pages"` injection from day one.
6. **May a lesson that recurs in two repositories open a package proposal?** Recommended: yes, as a trigger only.
7. **Search past T3 threads before the web in `research`?** Recommended: as an optional lane until a test shows a gain.
8. **Where does telemetry live?** Recommended: locally, outside every repository, never sent anywhere.
9. **How to credit requirements-interview and zeroshot?** Recommended: credit the public MIT versions for ideas and write fresh text, because both differ from the installed copies.
