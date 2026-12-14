# Council report, member A

Sources were read on 2026-12-14 from shallow clones of each repository's `main` branch, or from the page linked. Anything not read is marked `[inferred]`.

## 1. Summary

No single candidate fits State of the Art as it ships. Harness² has the right record format and the right attitude to evidence, but its loop runs 4k rollouts per task, and its final pick never includes the unchanged harness, so a "refined" version can lose to the original and still be adopted. That is how the DataCamp run went from 58.70% to 23.91%. Hermes and autoharness learn cheaply but never compare with and without a change. My recommendation is a **gated proposal loop** assembled from parts. S-Code's deterministic trigger (a failing check that passes after an edit) and two others start a proposal. Each proposal is one patch to one file, in the cheapest form (script or hook before skill, skill before always-on text). It is replayed against the unchanged files, with a noise floor measured once, as Compound Engineering's `ce-retune` does. It is kept only when a bar that a script checks, set before the runs, clears. It is recorded in a Harness²-style `EXPERIENCE.md` with a verdict per edit. It is pruned the way Hermes's curator and autoharness prune: archived, never deleted. The cost lands on each proposal, not on every task. For the pieces: split **loop** into `loop` (the cycle and its stop rule) and `learn` (project lessons, self-improvement, pruning). Keep **review** as one skill with two modes, one for code (findings proven by a run) and one for plans and docs (fresh-context reviewers until two clean rounds). Build **plan** around Matt Pocock's design-tree rounds and Superpowers' approval hard gate. Keep **Hindsight**, but switch it to on-demand and put it under the same with/without test as everything else.

## 2. Learning

### What each candidate does, and where it fails

**Harness²** ([README](https://github.com/google-research/harness2/blob/main/README.md)). Propose–Probe–Compose on the current task, plus a per-domain library. Things worth taking:

- The library stores the whole adopted tree and an `EXPERIENCE.md`. `has_experience` refuses an entry unless `cue`, `lesson` and `evidence` are all non-empty ([library.py](https://github.com/google-research/harness2/blob/main/harness2/core/library.py)).
- The reflector writes one row per changed component with the verdict `helped`, `hurt`, `no observed effect` or `confounded`. It is told to prefer `confounded` "whenever a candidate changed several components at once" or "a single rollout is all that stands behind the difference", and to write `NO_ENTRY` when there is no execution contrast ([prompts.py, `experience()`](https://github.com/google-research/harness2/blob/main/harness2/core/prompts.py)).
- The editor prompt ranks forms by cost: "ALWAYS-ON PROSE IS THE EXPENSIVE OPTION", so prefer a skill, then a script, a subagent, a plugin, and always-on text last. It calls `KEEP_BASE` "a real answer, not a failure" (same file).

What to leave:

- Cost. "Each mode schedules 4k rollouts and 3k improvement stages" per task ([recursion.py](https://github.com/google-research/harness2/blob/main/harness2/core/recursion.py)). At k=1 that is 4 runs plus 3 improver sessions for every task.
- No abstention. `selection_pool` builds the pool from "exactly the k finals", so "the reference executions are not in the pool and there is no abstention by construction" ([selection.py](https://github.com/google-research/harness2/blob/main/harness2/core/selection.py)). The DataCamp run shows the result: "Baseline: 54.0 / 92.0 = 58.70% / Refined: 22.0 / 92.0 = 23.91%", with "picked output: final 1 / candidate 0 / base 0" ([DataCamp](https://www.datacamp.com/tutorial/google-harness-2-tutorial)). This is the one design choice State of the Art must reverse.
- Research code. It needs Linux, Python 3.12, benchmark adapters and graders ([README](https://github.com/google-research/harness2/blob/main/README.md)).

**Hermes Agent.**

- After a turn, a forked agent reviews the conversation and writes "straight to the memory + skill stores" ([background_review.py](https://github.com/NousResearch/hermes-agent/blob/main/agent/background_review.py)). Its skill prompt says "Be ACTIVE — most sessions produce at least one skill update" and treats hand-written skills as "all yours to improve" unless they are locked (same file).
- There is no with/without test. The write-approval gate is off by default ([skills.md](https://github.com/NousResearch/hermes-agent/blob/main/apps/docs/content/en/user-guide/features/skills.md)).
- Worth taking: the curator. It moves skills through `active → stale → archived` (14 and 30 days), "never auto-deletes", gives never-used skills a grace floor, keeps LLM consolidation off by default because it costs "50–100 API calls", takes a snapshot before a rewrite, and keeps a per-mutation ledger with rollback ([curator.md](https://github.com/NousResearch/hermes-agent/blob/main/apps/docs/content/en/user-guide/features/curator.md)).
- Also worth taking: the "do not capture" list, which includes environment failures, negative claims that "harden into refusals" and unresolved failures dressed up as best practice ([background_review.py](https://github.com/NousResearch/hermes-agent/blob/main/agent/background_review.py)). It works as a deterministic screen on proposals.

**autoharness** ([README](https://github.com/tigerless-labs/autoharness/blob/main/README.md)).

- A reflector with no write tools proposes. A promoter, the only writer, lints and lands the change. A per-skill ledger records why. Skills sit in probation until they have had enough requests. It archives and never deletes, and it touches only its own skills.
- It is explicitly "Validated in use, not on a benchmark", with "no tokens spent on a dedicated eval". So it measures adherence (was the skill loaded), not whether it helped. Its badge says Linux and macOS, while the author works on Windows.
- Take the proposer/promoter split, probation and the rejected-proposal line shown at the next session start. Leave usage as the measure of success.

**ACE** ([README](https://github.com/ace-agent/ace/blob/main/README.md)).

- An itemized playbook whose lines look like `[id] helpful=X harmful=Y :: content` ([playbook_utils.py](https://github.com/ace-agent/ace/blob/main/playbook_utils.py)).
- The curator "only supports ADD operations" ([prompts/curator.py](https://github.com/ace-agent/ace/blob/main/ace/prompts/curator.py)), which is how it avoids "context collapse".
- Take: patch, never rewrite, plus per-item helpful/harmful counters. Leave: the train/val/test dataset loop, which a personal package does not have.

**S-Code** ([arXiv 2612.07455](https://arxiv.org/abs/2612.07455), read through the HTML version).

- It distils a candidate "when a failing check passes after an edit". Candidates are quarantined until approved. Each carries "an applicability statement" and "expires after 90 days".
- Admission rejected "45 of 113" candidates in the recurring suites.
- Gains: +10.6 and +12.0 points over no memory, "largest on targets that share the source procedure". Experiences also beat "a summary memory built from the same source runs".
- Take: the trigger, the scope statement, the expiry and quarantine. It is the closest match to what the acceptance criteria already ask for.

**Small projects.**

- **dragonhoard**: candidates pass "deterministic screen → frontier judge → you". Its screen stopped an injected "ignore previous instructions" lesson. It admits the lessons-on vs lessons-off A/B is "designed" but "Not measured yet" ([README](https://github.com/edwinidrus/dragonhoard/blob/main/README.md)).
- **self-learning-agent**: a new skill needs "3 or more occurrences in at least 2 different ISO weeks". The draft is written from older cases and tested on real past sessions "including the newest one, which the draft never saw". Hand-made skills are never merged or retired automatically ([README](https://github.com/leandromaiam-code/self-learning-agent/blob/main/README.md)). This held-out-session test is the cheapest honest gate I found.
- **wikiskill**: a strict gate, "strictly better than the best score so far" on held-out tasks, with `git reset --hard` on reject ([README](https://github.com/ashutoshsinghpr7/wikiskill/blob/main/README.md)).
- **DSHRSI**: a five-stage gate. Stage 3 replays the calls that triggered the change. Stage 4 replays the calls that succeeded and requires that none is refused, blocked or rewritten ([plugin README](https://github.com/qybaihe/dshrsi/blob/main/packages/dsh-rsi/README.md)). This is regression testing on replayed sessions.
- **reharness**: "Only a probe that comes back accepted is adopted, and only for that request". It also has a "Frozen Core" the session cannot touch ([README](https://github.com/e13ven-arch/reharness/blob/main/README.md)).
- **ngrok's bmo**: a skill meant to capture lessons all the time was used "twice across 60+ sessions", while an end-of-session template "worked every single time". An `OPPORTUNITIES.md` bucket made deferral "the path of least resistance". "self-improvement for bmo only works when it's the main task, not a background directive" ([ngrok](https://ngrok.com/blog/bmo-self-improving-coding-agent)).

Two more findings outside the "learning" list change the design:

- **Compound Engineering's `ce-retune`** refuses to run without "a harness that can A/B two builds of the corpus". It registers the bar "before any change exists". It runs an A/A test first: two identical builds gave "workflow adherence 7 of 12 and output tokens from 21,872 to 155,682, a 7.12x spread on identical code", which "retired" a claimed "2 of 8 improved to 5 of 8" ([SKILL.md](https://github.com/EveryInc/compound-engineering-plugin/blob/main/skills/ce-retune/SKILL.md), [noise-floor.md](https://github.com/EveryInc/compound-engineering-plugin/blob/main/skills/ce-retune/references/noise-floor.md)). A single with/without run, which is what the acceptance criteria currently describe, cannot tell a gain from noise.
- **Superpowers' `writing-skills`**: "If you didn't watch an agent fail without the skill, you don't know if the skill teaches the right thing" ([SKILL.md](https://github.com/obra/superpowers/blob/main/skills/writing-skills/SKILL.md)).

### Recommendation: a gated proposal loop

**Proposed.** A proposal starts only from a deterministic trigger, never from a background "be active" instruction:

1. A failing check passes after an edit, and the agent's first plan had been different (S-Code).
2. Review caught a defect the tests accepted.
3. The user corrected the agent on how to work.
4. The Stop hook declared the work incomplete after 3 attempts.

`learn` runs as its own step after the cycle ends (the bmo lesson). Each proposal is **one patch to one file**, so every result has one cause and avoids Harness²'s `confounded` rows. The form follows Harness²'s cost order and pstack's [`principle-encode-lessons-in-structure`](https://github.com/chhoumann/t3-pstack/blob/main/plugins/pstack/skills/principle-encode-lessons-in-structure/SKILL.md): a script or hook first, then a skill, then always-on text, which must cut something to pay for itself. Before any run, the proposal passes a script screen: Hermes's do-not-capture list, dragonhoard's checks for injected instructions, secrets and paths, and a size cap.

**Tested.** The session that exposed the weakness becomes an eval case in skill-creator format, written so that it fails on the current files (the Superpowers RED step). The piece's existing evals are the regression set, in the spirit of DSHRSI's stage 4. Both arms go through the same headless runner, interleaved A/B/B/A as `ce-retune` requires. Each result row records the build's hash. Once per eval set, an A/A run measures the noise floor. Where a past session can stand in, replay it, as self-learning-agent does, with the newest case held out.

**Gated.** A script, not the model (say `learn.py gate`), refuses a change unless all of these hold:

1. The bar was written before the runs.
2. The trigger case passes in at least 2 of 3 runs with the change and at most 1 of 3 without it, and the difference is larger than the A/A floor.
3. No regression case that passed without the change fails with it.
4. A reviewer from a different model family, reached through T3's `delegate_task`, found no blocking issue.
5. The author approved through the native question tool.

Leaving the files unchanged is the default when evidence is thin. Files the author wrote arrive only as a diff to approve, never applied directly (Hermes's "whoever wrote it" is the wrong default here; autoharness and self-learning-agent have it right).

**Recorded.** Each kept change writes `learnings/<id>/EXPERIENCE.md` with cue, lesson, evidence, confidence and an edit row with a verdict (Harness²), plus scope and an expiry date (S-Code). A rejected proposal also gets one line, with its reason, in an append-only ledger, so the next proposal reads why the last one failed (autoharness's run account). Proposals read the ledger first.

**Pruned.** Usage counters work like ACE's helpful/harmful and autoharness's loads. Items go through probation, then stale, then archived (Hermes's curator thresholds as a start). An item is archived only when it was never loaded and never viewed. Every 90 days an item comes up for review.

**Cost** `[inferred]`. An ordinary task costs nothing extra beyond a trigger check in the Stop hook. A proposal costs (1 trigger case + about 4 regression cases) × 2 arms × 3 runs = about 30 headless runs, plus one review. The A/A floor adds about 12 runs once per eval set. Harness² instead spends 4 rollouts and 3 improver stages on every task at k=1. On that DataCamp task, the improver alone cost "$0.37", not counting execution and judging.

**What can go wrong.**

- A refined version that scores worse gets adopted. The baseline is always in the comparison and keeping the files unchanged is the default.
- Noise reads as gain: the 7.12x token spread. Measure the A/A floor and register the bar first.
- Overfitting to the one case that triggered the proposal. Hold out a case and keep a regression set.
- A judge that prefers its own output. Use test assertions where possible and a reviewer from another family.
- The library piles up. Archive, merge into umbrellas only as an opt-in, and keep everything under a budget.
- "Lessons" that are really refusals ("tool X is broken"). The screen rejects them.
- Hindsight-style reading. Proposals must cite runs, not a narrative.
- With few tasks, most proposals will end "not proven". That is the intended outcome, not a failure.

## 3. The six pieces

### research

Keep prior-art 0.4.0 under the new name; it already applies the house style (its gate is a script). Take one thing: before searching the web, search the author's past runs and threads. Hermes does this with `session_search` over SQLite FTS5 ("~20ms") ([memory.md](https://github.com/NousResearch/hermes-agent/blob/main/apps/docs/content/en/user-guide/features/memory.md)). T3 exposes `t3_thread_search` to agents in this environment (observed in this session's tool list, not tested). Leave deer-flow. It is a server "super agent harness" with sandboxes ([README](https://github.com/bytedance/deer-flow/blob/main/README.md)), not something a package can load.

### plan

- **Take:**
  - Matt Pocock's `grilling`. It keeps a design tree, asks the whole "frontier" of questions whose prerequisites are settled, gives a recommended answer per question, and says "Finding _facts_ is your job, never the user's" ([SKILL.md](https://github.com/mattpocock/skills/blob/main/skills/productivity/grilling/SKILL.md)). Cap each round at 4 questions to fit the native question tool, and make a script count the rounds.
  - Superpowers' approval gate: "Nothing gets built until your human partner approves the design" ([brainstorming](https://github.com/obra/superpowers/blob/main/skills/brainstorming/SKILL.md)).
  - From `writing-plans`, the reader: "an engineer who has not seen this codebase", with exact files, signatures and tests ([SKILL.md](https://github.com/obra/superpowers/blob/main/skills/writing-plans/SKILL.md)).
  - From Spec Kit's `analyze`: a read-only consistency check where a conflict with the constitution "is automatically CRITICAL" ([analyze.md](https://github.com/github/spec-kit/blob/main/templates/commands/analyze.md)). Here that becomes a script that checks the plan has its summary, mermaid map, checkable criteria and cited `docs/learnings/` notes.
- **Leave:**
  - Spec Kit's one-question-at-a-time clarify with "Maximum of 5 total questions" ([clarify.md](https://github.com/github/spec-kit/blob/main/templates/commands/clarify.md)), because frontier rounds settle more per round.
  - BMAD's persona and agile-ceremony chain, too heavy for one author.
  - Agent OS's standards injection ([inject-standards.md](https://github.com/buildermethods/agent-os/blob/main/commands/agent-os/inject-standards.md)), which `docs/learnings/` plus rules already cover.
- **Shape:** keep the name, and keep the interview and the plan in one skill. Plan review moves to **review** (doc mode).

### orchestrate

- **Take from pstack's poteto-mode** ([SKILL.md](https://github.com/chhoumann/t3-pstack/blob/main/plugins/pstack/skills/poteto-mode/SKILL.md)):
  - the entry format `<providerInstanceId>/<modelId>` plus `option=value` pairs mapped onto `delegate_task`'s `target`, which works as-is for `roles.md`;
  - "Fresh subagents by default";
  - `isolation: "worktree"` for writers that run in parallel;
  - "A review gate stays closed when no independent reviewer can run" (`BLOCKED: independent review`);
  - the closing "dispatch ledger" line per step.
- **Take from Superpowers' `subagent-driven-development`:** a fresh implementer per task, then a spec-compliance and quality review per task ([SKILL.md](https://github.com/obra/superpowers/blob/main/skills/subagent-driven-development/SKILL.md)).
- **Take from gstack:** per-model overlay files ([model-overlays/](https://github.com/garrytan/gstack/tree/main/model-overlays)), as an optional `overlay:` column in `roles.md`. Fill it only when evals show that a model drifts.
- **Leave:**
  - pstack's fallback "to another target of the same family … and say so". The acceptance criteria forbid switching without asking, so the script should stop instead.
  - pstack's roughly 25 `principle-*` skills and its session-start injection.
- **Shape:** keep the name. A script should parse `roles.md`, check it against `orchestrator_capabilities`, and emit the ledger.

### review

- **Code mode, from pstack's `interrogate`:** "A finding survives only when a run proves it", each with "the exact command, the output it printed", verified by rerunning it ([SKILL.md](https://github.com/chhoumann/t3-pstack/blob/main/plugins/pstack/skills/interrogate/SKILL.md)). This is exactly "reports only what was checked against the code".
- **Code mode, from Matt Pocock's `code-review`:** two parallel fresh-context axes, Standards and Spec, plus a smell baseline where "The repo overrides" ([SKILL.md](https://github.com/mattpocock/skills/blob/main/skills/engineering/code-review/SKILL.md)).
- **Code mode, from BMAD:** the edge-case lens, "a pure path tracer" that reads the author's claims only after tracing ([lens-edge-case-hunter.md](https://github.com/bmad-code-org/BMAD-METHOD/blob/main/skills/core-tools/bmad-review/references/lens-edge-case-hunter.md)). Use it as one reviewer's brief.
- **Doc and plan mode, from egm's review loop:** Goldfish reviewers in "a fresh context with no conversation history", three severities, settled findings not raised again, "Converged: Two consecutive clean rounds. One clean round is not enough", "Cap: 5 rounds" ([egm-review-loop](https://github.com/google/elephant-goldfish-model/blob/main/skills/egm-review-loop/SKILL.md)). Code should count the rounds.
- **Leave:**
  - egm's eight document personas for code review;
  - style opinions in the bug report (they belong to **style**).
- **Shape:** one skill with two modes. A script merges findings by file, line and root cause, and sorts them by severity.

### style

- **Take:**
  - ponytail's skill (47 lines, [SKILL.md](https://github.com/DietrichGebert/ponytail/blob/main/.openclaw/skills/ponytail/SKILL.md)). More important is its benchmark design: "the same agent with and without the skill", interleaved, scored on hidden checks. It reports "-53%" code at "97%" hidden checks passed ([benchmarks/README.md](https://github.com/DietrichGebert/ponytail/blob/main/benchmarks/README.md)). Copy that design for every piece's evals.
  - For prose, Compound Engineering's `ce-noslop`: modes author, edit and detect. It is done only when "every fact, number, name, quote, and citation in the input survives", and in edit mode "a second pass on the returned text changes nothing" ([SKILL.md](https://github.com/EveryInc/compound-engineering-plugin/blob/main/skills/ce-noslop/SKILL.md)). That last property can be tested by a script.
- **Leave:** ponytail's status band and hooks UI, and pstack's separate `no-comments`/`no-prose` skills.
- **Shape:** keep one name with two reference files (code, prose) and **separate eval sets**, because one measures lines and hidden checks and the other measures fact preservation. Keep the always-on rule to a few lines.

### loop → split into `loop` and `learn`

**loop.**

- Take Compound Engineering's `lfg` for request to pull request ([SKILL.md](https://github.com/EveryInc/compound-engineering-plugin/blob/main/skills/lfg/SKILL.md)).
- Take dragonhoard's code gates ([README](https://github.com/edwinidrus/dragonhoard/blob/main/README.md)):
  - "Two failed attempts at the same issue mean BLOCKED";
  - `verify` re-runs the checks "never trusted from the builder";
  - `checkpoint` commits only after verify and review passed on the same code.

  These fit the Stop hook with its 3-attempt limit.

**learn.**

- **Project level:** Compound Engineering's `ce-compound`. It writes the "cheapest durable form" (a test, a lint rule, a coding standard, a learning) under a counterfactual "durable bar", records "One learning per run", and writes nothing when the bar fails ([SKILL.md](https://github.com/EveryInc/compound-engineering-plugin/blob/main/skills/ce-compound/SKILL.md)). This is the acceptance criterion almost word for word.
- **Package level:** the gated proposal loop from section 2.
- **Bridge between levels:** ECC promotes an "instinct" from project to global scope "when seen in 2+ projects" ([continuous-learning-v2](https://github.com/affaan-m/ECC/blob/main/skills/continuous-learning-v2/SKILL.md)). A project lesson that recurs across repositories becomes a proposal against State of the Art.
- **Manual entry point:** pstack's `reflect`. It routes durable findings to an existing skill, sends what "a lint, script or check could enforce" to a backlog, and "wait[s] for approval" ([SKILL.md](https://github.com/chhoumann/t3-pstack/blob/main/plugins/pstack/skills/reflect/SKILL.md)).
- **Why split:** the cycle and the learning have different triggers, costs and evals. bmo shows that learning only works as a main task.
- **Leave:** gstack's confidence decay of "1pt/30d" on learnings ([SELF_LEARNING_V0.md](https://github.com/garrytan/gstack/blob/main/docs/designs/SELF_LEARNING_V0.md)). It is a guessed number; use expiry plus usage instead.

## 4. Memory

**Keep Hindsight, at a lower level.** Reasons:

- It is the only option that already reaches Claude Code, Codex and Antigravity with hooks and MCP from one package ([coding-agents.md](https://github.com/hindsightai/hindsight/blob/main/hindsight-docs/docs-integrations/coding-agents.md)).
- Switching means a migration, and every alternative has a worse problem. claude-mem has telemetry on by default and no contradiction handling. mem0 needs a hosted key. Letta Code is a separate harness (survey).

Its benefits are modest. By its own measure, "Accuracy is not what moves — every run solves 60–61 of the 61 either way". What moves is corrections and cost, measured by the vendor (same page). The author's own setup shows the community complaint in small. In this session the Hindsight hooks injected about 40 lines of tool instructions at session start and again with the first prompt, and 5 of the 6 project pages read "No content yet" (observed in this session, not linked).

Changes:

1. Set `autoInject` to `"none"` or a small `"pages"` budget. The option exists and is documented on the same page.
2. Keep durable rules in repository files (`docs/learnings/`, tests, standards), as the memory survey recommends. Use Hindsight for history and the reasons behind decisions.
3. Treat the memory setup as one of the package's learnable files. Run the same tasks with injection on and off, through the gate in section 2. If off is not worse, leave it off. AMB's sdebench is a ready external check ([link](https://agentmemorybenchmark.ai/dataset/sdebench) `[inferred]`, not opened).
4. Add a retire path. Hindsight's correction is an ingested "Correction:" document, which adds a fact but retires nothing. backsight's `memory_credit` ("retired, never deleted") is the model (survey).

## 5. Gaps in the study list

- **Compound Engineering `ce-retune`** (in the list as part of Compound Engineering, but easy to miss): an A/A noise floor and a pre-registered bar for A/B tests of skills. <https://github.com/EveryInc/compound-engineering-plugin/blob/main/skills/ce-retune/SKILL.md>
- **ponytail's agentic benchmark**: a working with/without runner for a skill, a template for every piece's evals. <https://github.com/DietrichGebert/ponytail/tree/main/benchmarks/agentic>
- **promptfoo**: the eval runner ponytail uses for repeated, interleaved arms. <https://github.com/promptfoo/promptfoo> `[inferred]`, not read
- **WikiSkill paper**: the "strictly better than R_best" gate behind wikiskill. <https://arxiv.org/abs/2608.27454> `[inferred]`, paper not read
- **SkillGen**: cited by S-Code as admitting a skill after "paired runs … show a net gain", the closest prior design to State of the Art's gate. Link not found `[inferred]`.
- **GEPA**: reflective prompt evolution, ACE's comparison baseline. <https://github.com/gepa-ai/gepa> `[inferred]`, not read
- **AMB sdebench**: a with/without-memory coding benchmark for the memory decision. <https://agentmemorybenchmark.ai/dataset/sdebench> `[inferred]`, not opened
- **S-Code code**: the paper's project page names a repository. <https://github.com/sai-foundation/s-code> `[inferred]`, not read

## 6. Not verified

- S-Code's code, and any Windows support it has. Only the paper was read.
- Harness²'s paper. Its numbers come from the README and the DataCamp tutorial. The DataCamp result is one task and one run, and its endpoint differed from the configuration in the article.
- The cost figures in section 2 are estimates, not measured.
- autoharness, Harness² and DSHRSI on Windows. All three document Linux or macOS, or a specific host (DSHRSI targets DeepSeek Harness).
- The Hermes curator's real cost and quality. Docs only.
- That `t3_thread_search` covers Codex and Antigravity threads equally (seen in the tool list, not run).
- Whether Hindsight's `autoInject: "none"` keeps write-back intact on all three agents. Docs say recall and injection are separate options.
- The source repositories of zeroshot and requirements-interview. A GitHub search found nothing. The installed requirements-interview resolves to a local library folder, and the zeroshot skill links only a placeholder URL.
- Spec Kit, BMAD, Agent OS, deer-flow and gstack were skimmed for the pieces they touch, not read whole. visual-explainer and floorplan were not studied (out of v1).
