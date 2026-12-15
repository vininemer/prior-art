# Study list

Moved here from [acceptance-criteria.md](../acceptance-criteria.md) on 2026-12-15; this is the list the council studied.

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

**Memory** (survey: [docs/study/survey-memory.md](survey-memory.md); the survey recommends keeping Hindsight and extending it)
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

**Harnesses** (survey: [docs/study/survey-harness.md](survey-harness.md)). The Shape decision rules out forking one; they are studied for ideas to borrow and as optional extra agent programs the package can load into.

T3 runs any agent that speaks the Agent Client Protocol (ACP) as a provider instance; Hermes already runs this way. Upstream T3 also has built-in providers for pi and OpenCode.

- Hermes Agent: `NousResearch/hermes-agent` (MIT; GitHub does not detect it), already set up as a T3 provider instance
- t3code-hermes: `NateWeav/t3code-hermes` (MIT), a T3 fork with Hermes as a provider and panels for memory, skills and scheduled tasks
- pi: `earendil-works/pi`, formerly `badlogic/pi-mono` (MIT, about 16,500 forks)
- oh-my-pi: `can1357/oh-my-pi` (MIT), a pi fork with LSP, debugger, built-in memory (including Hindsight) and an ACP mode; it reads Claude Code and Codex skills
- pi-acp: `svkozak/pi-acp` (MIT), the ACP adapter for pi in the official registry; it does not pass MCP servers through to pi
- OpenCode: `anomalyco/opencode` (MIT), built into upstream T3, with the fullest ACP support in the registry
- Goose, Cline, Kilo, Qwen Code, Gemini CLI, fast-agent and DeepAgents: in the ACP registry, not studied yet
- Others the council proposes
