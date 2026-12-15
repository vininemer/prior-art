# State of the Art: acceptance criteria

## In short

prior-art becomes **State of the Art**. It stops being only a research skill and becomes the author's own agent kit, with T3 Code as the base. Today the workflow is spread over about 15 third-party plugins and skills, installed differently in Claude Code, Codex and Antigravity, with the same rules copied into three files. Afterwards it is one package: seven pieces, each started from the existing solution that already does the job best and then combined and improved (research, plan, orchestrate, review, style, loop and learn), rules kept in one place, and T3 deciding which model does each job. It does not fork any agent program: it is a package of skills, rules, hooks and settings that each agent program loads.

The guiding idea is that State of the Art learns, in the spirit of Google's Harness² and other harnesses that improve themselves. The model stays the same; what improves is the package's own files (rules, skills, memory, roles, scripts and hooks). A change is kept only when running the same task with and without it shows that it helps.

Before writing the pieces, we study what already exists (Superpowers and others), and a council of three models (Opus, Astra and Antigravity) gives its opinion on what to take from each. A piece is accepted on tests and opinions: its tests run with and without it, the council reviews it, and the author approves it.

What can go wrong: removing the plugins before the new pieces exist leaves a gap with no planning or review tools. Rewriting everything means we maintain everything. A public repository with a personal setup can leak folder paths, keys or company names. The criteria below cover these three risks.

## Map

```mermaid
flowchart LR
  subgraph Today
    A[Claude Code: 8 plugins, 8 commands]
    B[Codex: 7 plugins, 12 skills]
    C[Antigravity: plugins and agents]
    R[Same rules copied into 3 files]
    M[MCP servers set up in 4 places]
  end
  subgraph Study
    L[Study list]
    CO[Council: Opus, Astra, Antigravity]
    D[Author decides per piece]
  end
  subgraph Build
    K[7 pieces, each on an existing base]
    RU[Rules in one place]
    P[roles.md: job to model]
    I[Installer with dry-run and undo]
  end
  subgraph Target
    T[T3 Code as base: one kit, three agents, MCP through the T3 gateway]
  end
  Today --> Study --> Build --> Target
```

## Decisions (2026-12-14)

- **Name:** State of the Art. Slug `state-of-the-art` for the repository, the manifests and the command.
- **Language:** the repository, skills, scripts and docs are in English. User-facing docs also ship in Portuguese. English and Portuguese are the default languages, and the kit answers in the user's language.
- **Start from what exists (replaces "rewrite everything", after the council):** each piece starts from the existing solution that already does it best. Its files are copied into State of the Art with their license, and `UPSTREAM.md` records the source repository, commit and path. Then we combine it with parts of other solutions and improve it. New code is written only where nothing exists. Why: not reinventing the wheel. The council's synthesis designed a learning procedure from scratch; that design is not adopted.
- **v1 pieces:** research, plan, orchestrate, review, style, loop, and learn (added after the council). Each has a base in section 4.
- **Cleanup now:** third-party workflow plugins and skills are removed right away, with a backup, without waiting for the new pieces. Exceptions: last30days stays, and Hindsight stays until the study decides on memory.
- **License:** MIT.
- **Acceptance in this first round:** tests and opinions (the council's and the author's), with no fixed pass-rate thresholds.
- **Shape (after the harness survey):** State of the Art is a package of skills, rules, hooks and settings that each agent program loads: Claude Code, Codex and Antigravity, and pi or Hermes if wanted. It is not a fork of pi, Hermes or any other agent program. Why: each model works best in its own lab's agent program, and a fork has to keep up with the original on its own.
- **No backup (author, 2026-12-14):** the installer changes only its own folder and its own marked block, so `--undo` removes exactly those and no copy of anyone's config is kept. Why: the author said a backup is not needed.
- **Rules through each agent's own mechanism:** Antigravity loads `rules/` from the plugin; Claude Code reads `~/.claude/rules/` recursively, so the copies go in a folder of their own; only Codex needs a marked block, in `~/.codex/AGENTS.md`. The marker style is the one Context7's setup already uses. rulesync and ruler were checked and not used: both write the whole `AGENTS.md` and `GEMINI.md`, which would erase rules that are not ours.
- **Version (author, 2026-12-14):** the first State of the Art release is 0.0.1, not 1.0.0. The 0.5.0 and 0.6.0 numbers used while renaming are dropped; the manifests say 0.0.1 from now on.
- **Memory:** keep Hindsight, installed by its own package in each agent. All three council members and the memory survey recommend it, and the author kept it through the cleanup. State of the Art does not install or configure it (`docs/t3-code.md`).
- **Learning:** autoharness is the base for `learn`, combined with Harness²'s lesson record and Hermes Agent's curator (section 4).
- **Bases per piece:** as listed in section 4, proposed after the council and accepted by the author on 2026-12-14, with one correction from the author: from t3-pstack only the orchestration part comes in, under our own names.
- **Mindset: it learns.** Like Harness² (Google Cloud AI Research), State of the Art treats its own files as the thing that improves, with model weights fixed: rules, skills, memory, roles, scripts and hooks. Changes are kept on evidence from runs, and lessons are kept with that evidence. This shape fits the Shape decision: Harness² also improves a harness made of files around a model it does not change.

## Criteria

Each item says how to check it. Version 0.0.1 ships when every box is ticked.

### 1. Study before building

- [x] The study list (below) is confirmed or edited by the author before the council starts. The harness and memory surveys in `docs/study/` are inputs to the council.
- [x] The council has three members, each run through T3 with `delegate_task`: Opus (`claudeAgent_2/claude-opus-5-5`), Astra (`codex/gpt-6.3-astra`) and Antigravity (`antigravity/gemini-4-neon`). Each member reads the sources on its own, without seeing the other members' reports.
- [x] Each member's report is saved in `docs/study/council/member-<letter>.md`, with the letter drawn at random. For each candidate it says what to take, what to leave and why, and every claim links to the file or page the member read. Reports name no model or provider; anything that does is redacted before the synthesis.
- [x] The synthesis is written by Opus in a new session that does not know which providers sat on the council or which one wrote which report. It reads the member reports, the two surveys and the sources they cite, and not this file, which names the council. The key from letter to provider stays outside the repository until the synthesis is done. The key is now in `docs/study/council/README.md`.
- [x] `docs/study/synthesis.md` lists where the three agree, where they disagree, and a recommendation for each of the six pieces, for memory and for learning.
- [x] The memory question has an answer: keep Hindsight or replace it with another memory system that reaches every agent program the package supports. Adopting a harness for its memory is out, given the Shape decision.
- [x] The learning question has an answer: which existing solution from the "Harnesses that learn" list is the base for learning. Proposed: autoharness (see learn in section 4).
- [x] The author's decision for each piece, for memory and for learning is written in this file, under Decisions.

### 2. New name

- [x] The GitHub repository is `vininemer/state-of-the-art`, and `git clone` of the old `vininemer/prior-art` address still works (GitHub redirect).
- [x] The four manifests (`.claude-plugin/`, `.codex-plugin/`, `.antigravity-plugin/`, `.agents/plugins/`) use `state-of-the-art` as the name and "State of the Art" as the display name.
- [x] The research skill is called `research` and runs as `/state-of-the-art:research`. Apart from the name, it behaves like prior-art 0.4.0.
- [x] Runs live in `~/.state-of-the-art/runs/`, and the environment variable is `STATE_OF_THE_ART_HOME`. `PRIOR_ART_HOME` is still read if set. Old runs in `~/.prior-art/` are moved by hand, as the README says; no run was active at the rename, so no extra code was needed.
- [x] Outside `docs/`, `git grep -i -E "prior.?art"` finds only the "formerly prior-art" notes in the READMEs, the `PRIOR_ART_HOME` line and its test, and the plain term "prior art" (research skill description, a Codex keyword, the evals), since that is how people ask for this kind of research.
- [x] The 44 old tests pass with the new names, plus one for `PRIOR_ART_HOME`: `python -m unittest discover -s tests` (45 OK).

### 3. Language

- [x] Skills, scripts, script messages and repository docs are in English. The only Portuguese inside them is on purpose: words the scripts must recognize in a Portuguese report or plan, the Portuguese style catalog, and the Portuguese test cases.
- [x] The README and `docs/t3-code.md` also exist in Portuguese (`README.pt-BR.md`, `docs/t3-code.pt-BR.md`) with the same content.
- [x] Every piece answers in the user's language and writes its working files in that language, as the research skill already does. Each skill says so, and the Portuguese test cases check it.

### 4. The pieces

Each piece has a **base**: the existing solution that already does the job best, copied in and kept close to its source. **Combine** names what comes from other solutions. **Improve** names what we change, and only that is new work.

For every piece:

- [x] It is a skill in `skills/<name>/`, started from its base's files with their license kept. `skills/<name>/UPSTREAM.md` names each source repository, commit and path, and lists our changes, so upstream fixes can be pulled later.
- [x] **Tests:** it has test cases in `skills/<name>/evals/` in the skill-creator format, run with and without the skill (or the base as it was, for a change to it), and the results are shown to the author in the skill-creator viewer.
- [x] **Opinions:** a model other than the one that wrote the change (Astra, `codex/gpt-6.3-astra`; the pieces were written by Opus) reviews the draft, and its findings and the test results are recorded in `docs/reviews/<name>.md` with what was fixed.
- [x] **Author approval:** the author looks at each piece's viewer (`~/.state-of-the-art/evals/<name>/review.html`) and its review record, and approves it. The piece is accepted then. The author approved all seven pieces on 2026-12-14.
- [x] Its sources are listed in `CREDITS.md`.

Per piece:

- [x] **research.** Base: prior-art 0.4.0 (this repository). Improve: the new name (section 2); fetched sources kept in the run folder; a quick-verdict exit for small questions.
- [x] **plan.** Base: Compound Engineering's `ce-brainstorm` and `ce-plan` (MIT). Combine: Matt Pocock's `grilling` (look for facts in the code before asking; ask the whole frontier of open questions in one round), Superpowers' `brainstorming` (nothing is built before the plan is approved), zeroshot's `zeroshot-plan` (every acceptance criterion names its check). Improve: at most 4 questions per round, through the agent's own question tool, recommended option first; the plan opens with a plain-language summary and a mermaid map and leaves technical details for the end; answers in the user's language.
- [x] **orchestrate.** Base: only the orchestration part of t3-pstack (MIT), built for T3: how `poteto-mode` sends a job to the model set for it, and its model sheet. Nothing else from pstack comes in, and the names are ours: no `poteto-mode`, `pstack` or `models.md` inside State of the Art; the sheet is `roles.md`. Combine: Compound Engineering's `ce-work` (a fresh worker per step; the host re-checks every diff itself). Improve: when the model set for a job is not available, it stops and says so instead of falling back to another model; the reply lists which agent and model did each step.
- [x] **review.** Base: Compound Engineering's `ce-code-review` (MIT). Combine: egm's reviewers that start with no conversation history, for plans and docs, with "two consecutive clean rounds" and a cap of 5 rounds (Apache-2.0); ponytail-review's rule of a concrete failure case or no finding; Matt Pocock's `code-review` axes (spec and standards). Improve: at least one reviewer from another model family, through T3; without one, the review reports BLOCKED.
- [x] **style.** Base: ponytail (MIT). Combine: Compound Engineering's `ce-noslop` for prose (every fact, number, name and citation survives). Improve: Portuguese prose cases in its tests.
- [x] **loop.** Base: Compound Engineering's `lfg` (request to pull request) and `ce-compound` (capture the project lesson in its cheapest durable form: a test, a lint rule, a standard or a note in `docs/learnings/`) (MIT). Combine: the Stop hook pattern from this repository's research gate. Improve: it runs through our orchestrate and review. The Stop hook holds back "done" until review has run and the project's check passes on the same revision, at most 3 times; then it declares the work incomplete and says what is missing. Merge, force-push and deleting data stay with the author. A pending lesson never delays a delivery.
- [x] **learn.** Base: autoharness (MIT), which learns skills from real sessions, merges skills for the same situation, archives unused ones (never deletes) and touches only the skills it wrote. Combine: Harness²'s `EXPERIENCE.md` record (situation, lesson, evidence; nothing is kept when the evidence is thin) and Hermes Agent's curator. Improve:
  - before a learned change goes live, skill-creator runs it with and without the change, a model from another family gives its opinion, and the author approves the exact change, at least in this first round;
  - the version without the change wins any tie, which fixes the known Harness² flaw of always adopting a refined version;
  - capture also works in Codex and Antigravity, not only in Claude Code;
  - files the author wrote by hand only ever receive proposals.
  - [x] **Learns how to use tools.** autoharness already records every tool call in a session (what was asked and what came back) and counts tool calls to decide when a session holds a lesson. That covers MCP tools such as craft-anything and command-line tools alike. A lesson about a tool becomes a learned skill next to that tool's own skill (for example, "craft-anything: what we learned using it"); a mistake that repeats the same way every time becomes a script or hook instead of text. A tool's own skill is never rewritten, only given a proposal the author can also send to its maintainer. A tool that changes real things (a deploy, a database, the desktop) is tested only in a sandbox; when that is not possible, the lesson goes to the author with the evidence from the session where it happened.

### 5. T3 Code as the base

- [x] `docs/t3-code.md` explains how the kit uses T3: agent instances, `delegate_task`, `roles.md`, the MCP gateway, workflows and worktrees, and what works without T3.
- [x] A sample `roles.md` ships in the repository (`skills/orchestrate/roles.md`), and the installer copies it to `~/.config/state-of-the-art/roles.md` without overwriting an existing one, pointing each role at the user's own T3 instance ids (`tests/test_install.py`).
- [x] Each MCP server is configured in one place, the T3 gateway. The exception is a server that only works in one agent, listed with the reason. Done on 2026-12-14: the gateway has graphify, context7, deepwiki, exa, tavily, craft-anything, rust-anything, cua, cua-driver, rea and repomix (off, as it was); the copies in Claude Code (context7, craft-anything, cua, cua-driver, rea), Codex (context7, craft-anything, cua, rea) and Antigravity (deepwiki, graphify, repomix) were removed. A copy of graphify put back in Antigravity's own config hid the gateway's under T3 and failed without its sign-in, so it was taken out again (`docs/t3-code.md`). What stays inside an agent, and why (`docs/t3-code.md`): Hindsight and magpie, which their own tools install and rewrite in each agent; pencil, whose launch command names the agent; Codex's built-in servers and disabled entries another tool added; claude.ai account connectors; servers that come inside a vendor's plugin (Antigravity's Context7, Tavily, Supabase, Cloudflare, Vercel and Mobbin plugins); and servers one project sets for itself. A copy of each config as it was is in `~/.state-of-the-art/mcp-record/2026-12-14/`.
- [x] The kit has a single Stop hook, which serves research and loop and stays silent when neither is active (`hooks/stop.py`, `tests/test_hooks.py`). It asks both on every run and combines what they say, so one cannot hide the other; learn is asked too but only counts the turn.
- [x] If the kit injects text at session start, it is at most 15 lines and says that the user's instructions win. It injects none.
- [x] The memory decision from the study (section 1) is applied and documented in `docs/t3-code.md`.

### 6. Rules in one place

- [x] The always-on rules (ask through the native question tool, Context7, research routing, clear plans in the user's language) live in `rules/` in the repository, one file each. The style rule comes with the style piece (section 4).
- [x] The rules reach the three agents without touching anything that is not ours: Antigravity through the plugin's `rules/` folder (`agy plugin validate .` shows 5 rules: the four below plus style), Claude Code through copies in `~/.claude/rules/state-of-the-art/`, Codex through one block between `<!-- state-of-the-art -->` markers in `~/.codex/AGENTS.md`. The old copies of these rules in the three agents were removed by hand once; the cua rule in `~/.gemini/GEMINI.md` is not ours and stays.
- [x] Running the installer twice leaves the files identical, with no duplicated blocks (`tests/test_install.py`, and run twice on this machine).

### 7. Installer and cleanup

- [x] One command, `python install.py`, installs the plugin in the three agents and the rules. It has `--dry-run` (shows what it would do and changes nothing) and `--undo`. Checked on this machine: install, install again, undo, install.
- [x] The same command also does the T3 setup (section 5) that can be done from outside T3: `roles.md` pointed at the user's own T3 instances, and the plugin with the single Stop hook in each agent. The MCP gateway is set once inside T3, through its settings or the `t3_mcp_server_update` tool (`docs/t3-code.md`). The installer does not edit T3's settings file: on 2026-12-14 an edit to its agent settings restarted the running agents.
- [x] ~~Before changing any config file, the installer saves a copy~~ No backup, by the author's decision (see Decisions). `--undo` removes only what the installer added and leaves everything else as it was (`tests/test_install.py`, in a throwaway home folder).
- [x] Nothing on the Remove list shows up in any of the three agents, and nothing comes back when magpie syncs. Done by hand on 2026-12-14 (backup in `~/.state-of-the-art/backup/20261214-192406/`); swarm is built into Antigravity and stays. The Keep-list check later found one more copy of t3-pstack, in the settings folder T3 runs Antigravity with (`~/.t3/userdata/providers/antigravity/<id>/config/plugins/`); it was moved to the same backup folder the same day.
- [x] Everything on the Keep list still works, checked by opening a session in each agent. Done on 2026-12-14 with one T3 session per agent (Opus in Claude Code, Astra in Codex, Gemini 4 Neon in Antigravity), each told to look and call rather than answer from memory. Claude Code and Codex see every item: last30days, the cua skills, craft-anything, rust-anything, gui-automation, supercomputer, t3-workflows, skill-creator, the seven pieces, and the MCP servers context7, craft-anything, rust-anything, cua, cua-driver and rea; Codex also has the OpenAI plugins. In all three, context7 found React and cua-driver read the screen size; in Antigravity, rea answered too. The check found that T3 runs Antigravity with a settings folder of its own that never had the plugin, so `install.py` now copies it there; after that, Antigravity under T3 loads the seven pieces. Two gaps are older than State of the Art and were left as they are: Antigravity under T3 reads neither `~/.agents/skills`, where the cua, gui-automation, rust-anything and supercomputer skills live (it does when run alone), nor the vendor plugins (Supabase, Cloudflare, Vercel, Tavily, Mobbin, Context7), because T3 shares neither with its folder; the MCP servers behind cua and rust-anything still reach it through the gateway. The company's work hooks live in its own repositories, which were not touched.

### 8. Public and clean

- [x] `LICENSE` (MIT) at the root and `"license": "MIT"` in the manifests.
- [x] `CREDITS.md` lists each source (project, link, license) and says what came from it: only the idea, or adapted text. Adapted text from an Apache-2.0 source (egm, mem0, Letta, Graphiti, claude-mem) keeps the original notice and marks what changed. Text from an AGPL-3.0 source (basic-memory) may be used; the files that carry it say so in their header and in `CREDITS.md`, because that text stays under AGPL-3.0 and cannot be relicensed as MIT. Before borrowing from a source whose repository is unknown (requirements-interview), find the repository and its license. Done: two Apache-2.0 sources were used (egm in `review`, Harness² in `learn`), and the adapted files keep the notice and say they were changed; neither has a NOTICE file at the pinned commit. No AGPL text and nothing from requirements-interview was used.
- [x] A test fails if the repository contains a path with a user name, an email address, an API key or a private term. The list of private terms lives outside the repository, in `~/.config/state-of-the-art/private-terms.txt`.
- [x] The README covers installing on the three agents, the seven pieces and their bases, how the kit uses T3, and one line saying the project used to be called prior-art.

## Study list

Licenses, stars and last activity were checked on GitHub on 2026-12-14. The author can add or drop items before the council starts.

**Harnesses that learn** (the mindset; the council reads these first)
- Harness²: `google-research/harness2` (Apache-2.0, about 28,800 stars), Google Cloud AI Research, paper at https://arxiv.org/abs/2610.14224. For each task it proposes edits to the harness's files, runs the task with each candidate, and composes the next version from the differences, with no answer key. After each task it keeps the adopted harness and the lessons in a library, each with an `EXPERIENCE.md` (situation, lesson, evidence); thin evidence means nothing is kept. It runs on OpenCode and Codex. Caveats: the gains are the authors' own benchmarks in a preprint, every step costs extra runs, and a DataCamp tutorial (https://www.datacamp.com/tutorial/google-harness-2-tutorial) got a refined harness that scored 34.79 points worse.
- Hermes Agent's learning loop: `NousResearch/hermes-agent` (MIT). It creates skills from experience, improves them during use and searches its own past sessions.
- autoharness: `tigerless-labs/autoharness` (MIT, about 10,000 stars). Learns skills from real Claude Code sessions, merges same-scenario skills, prunes unused ones, and touches only the skills it wrote.
- ACE, Agentic Context Engineering: `ace-agent/ace` (Apache-2.0). Grows an itemized playbook instead of rewriting the whole context, which it warns causes "context collapse".
- S-Code: paper at https://arxiv.org/abs/2612.07455. Verified repairs become short "Experiences" admitted only after approval; the authors report 10.6 and 12.0 points over no memory.
- Small projects, read for ideas: `edwinidrus/dragonhoard` (lessons pass a screen, a judge and the author), `leandromaiam-code/self-learning-agent` (a learned skill ships only if it would have solved real past sessions), `ashutoshsinghpr7/wikiskill` (for Hermes), `qybaihe/dshrsi`, `e13ven-arch/reharness`, and the ngrok post on a self-improving coding agent (https://ngrok.com/blog/bmo-self-improving-coding-agent).

**Workflow kits**
- Superpowers: `obra/superpowers` (MIT)
- gstack: `garrytan/gstack` (MIT)
- pstack for T3: `chhoumann/t3-pstack` (MIT)
- Compound Engineering: `EveryInc/compound-engineering-plugin` (MIT)
- Matt Pocock's skills: `mattpocock/skills` (MIT)
- ECC: `affaan-m/ECC` (MIT)
- Spec Kit: `github/spec-kit` (MIT)
- BMAD Method: `bmad-code-org/BMAD-METHOD` (MIT; GitHub does not detect it because the file has an extra line)
- Agent OS: `buildermethods/agent-os` (MIT, last push October 2026)
- deer-flow: `bytedance/deer-flow` (MIT)

**Focused tools**
- ponytail: `DietrichGebert/ponytail` (MIT)
- egm: `google/elephant-goldfish-model` (Apache-2.0)
- visual-explainer: `nicobailon/visual-explainer` (MIT)
- floorplan: `haydenschmitty/floorplan` (MIT)
- zeroshot: `the-open-engine/zeroshot` (MIT), found by the council; requirements-interview: source repository still to be found

**Memory** (survey: [docs/study/survey-memory.md](study/survey-memory.md); the survey recommends keeping Hindsight and extending it)
- Hindsight: `hindsightai/hindsight` (MIT), installed today through its coding-agents package
- backsight: `Barben360/backsight` (MIT), Hindsight self-hosted on Windows, with a tool to retire wrong memories
- mem0: `mem0ai/mem0` (Apache-2.0); its plugins for the three agents need a hosted Mem0 key
- Letta: `letta-ai/letta` (Apache-2.0), plus the harness Letta ships, Letta Code (`letta-ai/letta-code`, Apache-2.0, git-tracked memory, cloud by default)
- Graphiti: `getzep/graphiti` (Apache-2.0), MCP only
- claude-mem: `thedotmack/claude-mem` (Apache-2.0), installs into T3 directly; telemetry on by default
- basic-memory: `basicmachines-co/basic-memory` (AGPL-3.0)
- agentmemory: `rohitg00/agentmemory` (Apache-2.0)
- ai-memory: `akitaonrails/ai-memory` (MIT), markdown in git, flags contradictions
- Engram: `Gentleman-Programming/engram` (MIT), one binary and one SQLite file, reviews stale entries
- MemPalace: `MemPalace/mempalace` (MIT)
- Community signal to weigh: several reports say memory plugins inject a lot and help little, and some people turn memory off and keep `AGENTS.md` plus a progress file

**Harnesses** (survey: [docs/study/survey-harness.md](study/survey-harness.md)). The Shape decision rules out forking one; they are studied for ideas to borrow and as optional extra agent programs the package can load into.

T3 runs any agent that speaks the Agent Client Protocol (ACP) as a provider instance; Hermes already runs this way. Upstream T3 also has built-in providers for pi and OpenCode.

- Hermes Agent: `NousResearch/hermes-agent` (MIT; GitHub does not detect it), already set up as a T3 provider instance
- t3code-hermes: `NateWeav/t3code-hermes` (MIT), a T3 fork with Hermes as a provider and panels for memory, skills and scheduled tasks
- pi: `earendil-works/pi`, formerly `badlogic/pi-mono` (MIT, about 16,500 forks)
- oh-my-pi: `can1357/oh-my-pi` (MIT), a pi fork with LSP, debugger, built-in memory (including Hindsight) and an ACP mode; it reads Claude Code and Codex skills
- pi-acp: `svkozak/pi-acp` (MIT), the ACP adapter for pi in the official registry; it does not pass MCP servers through to pi
- OpenCode: `anomalyco/opencode` (MIT), built into upstream T3, with the fullest ACP support in the registry
- Goose, Cline, Kilo, Qwen Code, Gemini CLI, fast-agent and DeepAgents: in the ACP registry, not studied yet
- Others the council proposes

## Remove, keep, under study

**Remove** (third-party workflow tools):

- Claude Code: plugins ponytail, egm, visual-explainer, floorplan, mattpocock-skills, compound-engineering and prior-art (it comes back as state-of-the-art); commands requirements-interview, reverse-engineer-anything, unslop-text, visual-explainer and the four zeroshot commands.
- Codex: plugins ponytail, egm, floorplan, mattpocock-skills, compound-engineering, t3-pstack and prior-art; skills ce-noslop, grill-me, grilling, requirements-interview, reverse-engineer-anything, unslop-text, visual-explainer and the four zeroshot skills.
- Antigravity: plugins egm and swarm; agents `architect` and `researcher`.
- `~/.agents/skills`: requirements-interview, reverse-engineer-anything, unslop-text, visual-explainer and the four zeroshot skills, plus their source in magpie. In `~/.agents/agents`: `mentor-de-preferencias`.
- T3: the `ideation-debate.ts` workflow.
- t3-pstack wherever it is installed, including its session-start hook and `models.md` (replaced by `roles.md`). T3 itself loads it: the `CLAUDE_CODE_PLUGIN_DIRS` variable on the Claude provider instances and the `-c plugins.t3-pstack@t3-pstack.enabled=true` launch argument on the Codex instance, both in T3's settings. The council runs on T3's own `delegate_task`, which does not need pstack.

**Keep** (tools, not workflow): last30days (Claude Code plugin and Codex skill), cua, craft-anything, rust-anything, rea, gui-automation, supercomputer, the t3-workflows skill, Context7, the vendor plugins (OpenAI, Supabase, Cloudflare, Vercel, Tavily, Mobbin), the company's work hooks, and skill-creator itself.

**Under study:** Hindsight. It stays installed until the study decides on memory.

## Out of v1

- visual-explainer (HTML pages) and floorplan (code map) have no replacement in v1. They are removed with the rest and may come back as pieces of our own if the study or day-to-day use calls for them.
- Publishing to any agent's official marketplace.

## Order of work

1. Backup and cleanup (section 7).
2. New name, language and license (sections 2, 3 and 8).
3. Study: confirm the list, run the council, write the synthesis, record the author's decisions (section 1).
4. Rules in one place and installer (sections 6 and 7).
5. T3 setup: `roles.md`, MCP gateway, single hook, memory decision (section 5).
6. Pieces, one at a time: copy the base in, combine, improve, test with skill-creator. orchestrate first, because the others send work through it; then plan, review and style; loop next, because it chains them; learn last, because it changes the others.
7. README in English and Portuguese, `CREDITS.md` and the privacy test. Ships as 0.0.1.

## Technical details

- The research script (`pa.py`) can keep its file name. The folder, the variable, the messages and the hook change.
- In Codex, replace `[marketplaces.prior-art]` and `[plugins."prior-art@prior-art"]` in `config.toml` with the new name.
- The old evaluation files (`evals/questions.yaml` and `evals/results.md`) still apply to research.
- Licenses of the installed copies match GitHub: MIT for mattpocock-skills, compound-engineering, floorplan, last30days, ponytail, t3-pstack and visual-explainer; Apache-2.0 for egm. zeroshot is MIT (`the-open-engine/zeroshot`). No source was found for requirements-interview, so only its ideas are used.
