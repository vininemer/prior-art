# How State of the Art uses T3 Code

[Português](t3-code.pt-BR.md)

[T3 Code](https://github.com/pingdotgg/t3code) runs Claude Code, Codex, Antigravity and other agent programs side by side, on one machine or several. State of the Art uses it as the base: T3 decides which model does each job, gives every agent the same MCP servers, and keeps parallel work apart in worktrees. The skills, rules and hooks still live in each agent program, loaded by the plugin, so they also work without T3, with less reach (see the last section).

```mermaid
flowchart LR
  U[You] --> T3[T3 Code]
  T3 --> C[Claude Code]
  T3 --> X[Codex]
  T3 --> A[Antigravity]
  T3 -. delegate_task .-> C & X & A
  P[State of the Art plugin: skills, rules, hooks] --> C & X & A
  R[roles.md: job to model] --> O[orchestrate]
  O -. picks the target .-> T3
  G[T3 MCP gateway] --> C & X & A
```

## Agent instances

T3 runs each agent program as a provider instance: an id (for example `claudeAgent`, `codex`, `antigravity`), the program behind it, and its settings. Any agent that speaks the Agent Client Protocol (ACP) can be one too. State of the Art needs nothing in these settings: the plugin is installed into each program by `python install.py`, so T3 launches them as they are.

Antigravity is the exception to "as they are": T3 starts it with a settings folder of its own (`agy acp --gemini-dir ~/.t3/userdata/providers/antigravity/<id>`). T3 links your skills folders into it and copies `AGENTS.md`, `GEMINI.md`, `skills.json` and `mcp_config.json` from `~/.gemini`, but plugins are not shared. So `install.py` also copies the plugin Antigravity installed into that folder's `config/plugins/`, and `--undo` removes that copy. A plugin you install by hand in Antigravity does not reach T3 either; it has to be copied the same way.

## Sending work to a model: `delegate_task` and `roles.md`

T3 gives every agent two tools: `orchestrator_capabilities`, which lists the instances, models and options T3 can run, and `delegate_task`, which starts a child agent on a chosen instance and model with only the task it is given. The `orchestrate` skill is what uses them.

`roles.md` says which model does which job. The installer copies the sample to `~/.config/state-of-the-art/roles.md` (or `$XDG_CONFIG_HOME/state-of-the-art/roles.md`) and never overwrites yours. When T3 is installed, it reads which instances are on and points each role at yours: if the usual `claudeAgent` is off and `claudeAgent_2` is on, the copy says `claudeAgent_2`. It does not check the models; `orchestrate` does that when it sets up roles, and stops on a model that cannot run. One line per role:

```
<role>: <instance>/<model> [option=value ...]
```

Several targets are separated by commas. The roles are `feature`, `refactoring`, `bug-fix`, `perf-issue`, `judgment and prose`, `workers` and `reviewers`. The `orchestrate` skill can also write the file for you, from what `orchestrator_capabilities` reports.

Two rules hold everywhere:

- When the model a role names is not available, the work stops and says so. It never moves to another model on its own.
- Every reply that used other models lists which agent and model did each step.

`review` needs at least one reviewer from another model family than the author of the change, through the `reviewers` role. Without one, the review reports BLOCKED instead of passing.

## MCP servers: one place, the T3 gateway

T3's MCP gateway gives the same MCP servers to every agent it runs (Settings, or the `t3_mcp_server_update` tool). With State of the Art each server is configured there once, not again in each agent. Only these stay inside an agent, each for a reason:

- servers that another tool installs and manages per agent (memory servers, model managers), because that tool rewrites them;
- servers whose launch command names the agent they serve;
- servers that ship inside an agent program for its own use (Codex's built-in app and computer-use servers);
- connectors that come with an account, such as the claude.ai connectors in Claude Code, which the account manages;
- servers that come inside a vendor's plugin (Antigravity's Context7, Tavily, Supabase, Cloudflare, Vercel and Mobbin plugins), which the plugin installs and updates;
- servers one project sets for itself in its own config.

Before moving servers, keep a copy of each agent's config: the move on the author's machine kept one in `~/.state-of-the-art/mcp-record/`.

Do not keep a second copy of a gateway server under the same name in an agent's own config. In Antigravity under T3 the agent's copy wins, and it fails when its sign-in lives outside the folder T3 runs Antigravity with (this happened with graphify). Servers that start through `npx` (graphify, rea) take a few seconds, so Antigravity may leave them out of the server list it shows at the start of a session; they still answer when called.

Agent programs started outside T3 do not get the gateway's servers. If you use an agent alone, configure the servers you need in it as well.

## Hooks

The plugin has a single Stop hook. It stays silent unless a research run or a loop is active in the project; then it holds back "done" until that run's checks pass, at most three times, and then lets the agent stop with the work marked incomplete. Claude Code and Codex read `hooks/hooks.json`; Antigravity reads the root `hooks.json`. The `learn` piece adds cheap, silent hooks that record tool calls for later review; they never block the agent.

State of the Art does not inject text at session start.

## Memory

Memory stays with Hindsight, installed by its own coding-agents package in each agent (hooks and an MCP server), as the council and the memory survey recommended (`docs/study/synthesis.md`). State of the Art does not install or configure it. What `learn` produces (learned skills and lessons) lives in `~/.state-of-the-art/learned/`, outside the plugin folder, so updating the plugin never erases it.

## Workflows and worktrees

T3 workflows (`~/.t3/workflows/*.ts`) are durable multi-step automations: threads, schedules, webhooks, approvals. Version 0.0.1 ships none; `loop` runs inside a normal thread.

`delegate_task` with `isolation: "worktree"` gives a child its own checkout, for parallel work that must not collide. `orchestrate` uses it when two workers would touch the same files.

## Without T3

| Works the same | Works with less reach |
|---|---|
| Every skill, rule and hook, in each agent program | `orchestrate` falls back to the agent's own subagent tool, which runs the same model, and says so |
| `research`, `plan`, `style` | `review` reports BLOCKED when it cannot reach another model family |
| `install.py` | MCP servers must be configured in each agent |

## Setting it up

1. Install T3 Code and add an instance for each agent program you use.
2. `python install.py` from this repository: the plugin and the rules in each agent (including the folder T3 runs Antigravity with), and `roles.md` if you have none. Run it once after T3 has started Antigravity, so that folder exists.
3. Turn on the MCP gateway in T3 and add your servers there once. Remove the copies from each agent's own config, except the ones listed above.
4. Ask `orchestrate` to set up roles, or edit `~/.config/state-of-the-art/roles.md` by hand.
