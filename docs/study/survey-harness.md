# Survey: harnesses for the kit under T3 Code

Input for the council. Produced on 2026-12-14 by a fast-mode run of the research skill; the gate passed (17 sources read in full). Each [S<n>] links to the source that was read in full.

# Report: harnesses to base "State of the Art" on, with T3 Code as host

## Summary

Upstream T3 Code already hosts both named tools without a fork: pi through a native `pi` driver (pi's RPC mode) and the ACP registry adapter `pi-acp`, and Hermes through a local ACP command. The pi family is the largest base to borrow from (minimal MIT core, TypeScript extensions, Agent Skills, native Windows); its batteries-included fork oh-my-pi adds built-in memory, ACP and Claude/Codex asset discovery. Hermes is the only finalist with memory, skills and hooks all built in, and someone already maintains a T3 fork for it (t3code-hermes). The community signal: pi suits people who build their own layer, Hermes is described as heavy, and several people warn that models are tuned to their labs' own harnesses. That supports keeping the kit as a layer above the harness (skills, hooks, memory, MCP) that T3 can run on any agent, rather than a fork of one harness.

## Findings

- Upstream T3 Code docs say it can run "any coding agent from the official" ACP Registry or a local ACP command, and lists built-in providers: "Enable built-in providers such as Codex, Claude, Grok Build, OpenCode, Pi, and Antigravity directly in" Settings → Providers [[S2]](https://github.com/pingdotgg/t3code/blob/main/docs/user/providers-acp.md).
- T3's local ACP command takes "literal arguments (one per row—no shell expansion" which is how `hermes -p orquestrador acp` fits [[S2]](https://github.com/pingdotgg/t3code/blob/main/docs/user/providers-acp.md).
- T3 cannot rewind ACP agents: "Because ACP agents cannot rewind their own conversation, the next turn starts a fresh session with the kept conversation history." [[S2]](https://github.com/pingdotgg/t3code/blob/main/docs/user/providers-acp.md)
- Upstream T3 has a dedicated pi driver (`packages/provider-pi`) that launches pi with `--mode rpc` and injects a T3 MCP extension; its client maps to the ACP registry id `pi-acp` (verified in code) [[S3]](https://github.com/pingdotgg/t3code/tree/main/packages/provider-pi).
- The official ACP registry probe lists pi's adapter with fewer capabilities than OpenCode or Codex: "pi-acp 0.0.36 npx ok terminal loadSession, session/list" versus "opencode 2.5.1 binary ok terminal loadSession, session/list, session/fork, session/resume" [[S1]](https://github.com/agentclientprotocol/registry/blob/main/.protocol-matrix/latest.md).
- pi-acp's own README limits: "MCP servers are accepted in ACP params and stored in session state, but not wired through to pi in this adapter." and it has no ACP fs/terminal delegation [[S6]](https://github.com/svkozak/pi-acp).
- pi-acp is Zed-first: "other clients may have varying levels of compatibility" [[S6]](https://github.com/svkozak/pi-acp).
- pi positions itself as a base: "Pi ships with powerful defaults but skips features like sub-agents and plan mode." [[S4]](https://github.com/earendil-works/pi/tree/main/packages/coding-agent)
- pi runs natively on Windows: "Run Pi either as a native Windows process or inside Windows Subsystem for Linux (WSL)." with Git Bash by default and an optional PowerShell tool [[S4]](https://github.com/earendil-works/pi/tree/main/packages/coding-agent).
- pi implements the Agent Skills spec (SKILL.md) and its extensions hook lifecycle and tool events: "Extensions are TypeScript modules that extend Pi's behavior." [[S4]](https://github.com/earendil-works/pi/tree/main/packages/coding-agent)
- pi's stance on MCP changed: the 2025 design post said "pi does not and will not support MCP." while current docs ship `pi mcp add` and `~/.pi/agent/mcp.json` [S15, S4].
- pi has no built-in memory in its docs; memory comes from extensions such as pi-memory, pi-honcho or hindsight-pi [inference].
- oh-my-pi (fork of pi) has built-in memory that "compresses each session into a mental model that loads on the first turn of the next one" with selectable backends (local, Hindsight, Mnemopi) [[S10]](https://github.com/can1357/oh-my-pi).
- oh-my-pi speaks ACP (`omp acp`), says "The same omp binary runs on macOS, Linux, and Windows" and "omp reads the project files your team already committed in their native shape" including `.claude` skills and `.codex` config [[S10]](https://github.com/can1357/oh-my-pi).
- Someone already runs oh-my-pi under T3 over ACP: an open issue starts from an "ACP session created by T3 Code with" a fresh cwd [[S14]](https://github.com/can1357/oh-my-pi/issues?q=is%3Aissue+is%3Aopen+acp).
- Hermes's ACP mode keeps its own state: "ACP is a good fit when you want Hermes to keep its existing identity, provider setup, memory, skills, and tools while another application owns the conversation transport." [[S5]](https://github.com/NousResearch/hermes-agent/blob/main/apps/docs/content/en/user-guide/features/acp.md)
- Hermes ACP excludes some features: "It intentionally excludes things that do not fit typical editor UX, such as messaging delivery and cronjob management." [[S5]](https://github.com/NousResearch/hermes-agent/blob/main/apps/docs/content/en/user-guide/features/acp.md)
- Hermes memory is built in (MEMORY.md and USER.md, which "are injected into the system prompt as a frozen snapshot at session start") and pluggable via "external memory provider plugins such as Honcho, Hindsight, Supermemory, Mem0, OpenViking and Holographic" [[S5]](https://github.com/NousResearch/hermes-agent/blob/main/apps/docs/content/en/user-guide/features/acp.md).
- Hermes has "four hook systems that run custom code at key lifecycle points" and follows the agentskills.io standard [[S5]](https://github.com/NousResearch/hermes-agent/blob/main/apps/docs/content/en/user-guide/features/acp.md).
- Hermes on Windows: "Native Windows is fully supported — the PowerShell one-liner above installs everything." [[S5]](https://github.com/NousResearch/hermes-agent/blob/main/apps/docs/content/en/user-guide/features/acp.md)
- A T3 Code fork already adds Hermes "over ACP, with streaming, tool calls, approvals, steering, session resume, model switching, and delegated child agents." plus memory/Hindsight and skills panels; "T3 Hermes installs beside upstream T3 Code instead of replacing it." [[S7]](https://github.com/NateWeav/t3code-hermes)
- OpenCode supports SKILL.md skills ("OpenCode advertises this skill when it is relevant.") and plugins [[S13]](https://github.com/anomalyco/opencode/blob/dev/services/site/src/docs/content/skills.mdx), and is a built-in T3 provider with full session list/fork/resume in the registry probe [S2, S1].
- A user who built a harness on pi reports that models call Claude Code's tool names in other harnesses: "models are being heavily rl'd on the lab's harnesses, so eventually claude works better in claude code than any other harness." and "i'm moving my weird customisations a layer above to acp or building on the claude sdk" [[S8]](https://news.ycombinator.com/item?id=50326025).
- A Claude Code to pi switcher: "You have to be willing to use other people's extensions or build/vibe your own before the harness is useful." [[S8]](https://news.ycombinator.com/item?id=50326025)
- Moving Claude Code skills/agents to pi mostly works with a shim; "The exceptions are mostly about naming." [[S17]](https://github.com/fractary/pi-claude-code/blob/main/docs/migrating-from-claude-code.md)
- A comparison of pi vs omp says pick omp if "You want things like a debugger, LSP, and more reliable edits on cheaper models" [[S16]](https://composio.dev/content/pi-vs-omp).

## Directions

1. **Extend Hermes as the orchestrator profile (what already runs).** Keep `hermes -p <profile> acp` in T3, put the kit's memory in a Hermes memory provider (Hindsight/Honcho), and ship skills as agentskills.io folders. Trade-off: richest built-in memory/hooks, but Python, heavy, ACP gaps, and huge issue volume; study t3code-hermes for what T3 needs on the host side.
2. **Extend pi (or adopt oh-my-pi) as the coding harness.** Use T3's native pi driver; deliver the kit as a pi package (extensions + skills + MCP config), with memory via pi-honcho/pi-memory or omp's built-in memory. Trade-off: small, hackable MIT core with native Windows, but memory and subagents are add-ons (pi) or a very large surface (omp).
3. **Build the kit as a harness-neutral layer above all agents.** Skills (SKILL.md), hooks and memory exposed via MCP and T3, so Claude Code, Codex, Antigravity, pi and Hermes all consume the same kit. Trade-off: most portable and matches the "models are tuned to their own harness" evidence, but each agent's hook API differs and must be adapted.

## Counter-evidence and risks

- pi on Windows is rough in practice: "Git Bash is, terrible. WSL bash mangles paths very often." and extensions often need Windows fixes because of "UTF-8 decoding degradations" [[S11]](https://github.com/earendil-works/pi/issues/7547).
- pi's extension model runs third-party code with full rights: "An extension runs inside the Pi process with the same operating-system permissions." [[S4]](https://github.com/earendil-works/pi/tree/main/packages/coding-agent)
- Plugin sprawl backlash on pi: "No. I'm done with npm-style dependency sprawl and the supply chain nightmares." [[S8]](https://news.ycombinator.com/item?id=50326025)
- oh-my-pi under ACP has open safety bugs: "Under ACP, OMP can write a file outside the session cwd." [[S14]](https://github.com/can1357/oh-my-pi/issues?q=is%3Aissue+is%3Aopen+acp); and users call it convoluted, its "omp terminal ui is ugly and behave badly if you resized the window" [[S8]](https://news.ycombinator.com/item?id=50326025).
- Hermes is called heavy: "Hermes: Sluggish, very slow to start, a lot is going on in the background, didn't like it." and "I'd rather have full session logs rather than these MEMORY.md summaries of what a session did." [[S9]](https://news.ycombinator.com/item?id=48419000)
- Hermes ACP has open gaps that affect a T3 host: "An ACP client's history view is empty after a restart." and "ACP clients (Scarf, editors using the ACP adapter) can't offer" /retry, /undo, /title [[S12]](https://github.com/NousResearch/hermes-agent/issues?q=is%3Aissue+is%3Aopen+acp).
- Building on any third-party harness risks tool-name mismatch with Claude-tuned models [[S8]](https://news.ycombinator.com/item?id=50326025).

## Decision

Treat this as **extend, not build from scratch**: keep T3 as host and Hermes as the orchestrator that already works, and make the kit a harness-neutral layer (SKILL.md skills, hooks, an MCP-exposed memory) that pi/oh-my-pi and Hermes can both load, so Claude Code, Codex and Antigravity keep their own native harnesses. For the council's study list, read in this order: T3's `provider-pi` and ACP docs, Hermes ACP/memory/hooks docs and t3code-hermes's FORK.md, pi's extensions/skills/Windows docs, oh-my-pi's memory and ACP sections, then OpenCode as the fallback general harness.

## Not verified

- Whether the author's T3 build matches upstream (upstream has `pi` and `opencode` drivers; the brief lists `claudeAgent`, `codex`, `antigravity`, `acpRegistry` only).
- How well Claude, GPT and Gemini each work inside pi, oh-my-pi and Hermes in practice (provider lists were read; quality was not tested).
- OpenCode's memory story; Goose, Kilo, Cline, DeepAgents and fast-agent memory/hook/Windows details.
- openma-ai/pi-acp's claimed full ACP support (README only, not run).
- pi_agent_rust's license (GitHub reports NOASSERTION).
- Whether Hermes's ACP-client providers (Antigravity, Claude via claude-agent-acp) are stable.
- Nothing was run on Windows in this survey.
