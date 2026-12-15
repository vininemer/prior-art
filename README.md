# State of the Art

[Português](README.pt-BR.md)

My own set of skills, rules and hooks for coding agents (Claude Code, Codex and Antigravity), with [T3 Code](https://github.com/pingdotgg/t3code) as the base that runs them. It takes the best parts of the tools I used before and puts them in one place.

**Formerly `prior-art`.** The research skill that was this whole repository is now the first piece of State of the Art. See [Moving from prior-art](#moving-from-prior-art).

## The pieces

Eight pieces, each one a skill that started from the open-source tool that already did the job best, then combined with parts of others and improved. Each skill's `UPSTREAM.md` names its sources and commits, and [`CREDITS.md`](CREDITS.md) lists them all.

| Piece | What it does | Base, and what it combines |
|---|---|---|
| **research** | How existing systems solve a problem, before building; a verdict mode for small questions | this repository's own prior-art |
| **plan** | You confirm only a short story and its acceptance criteria; the AI writes the smallest plan that meets them, and a reviewer from another model family approves it | Compound Engineering's brainstorm and plan; Writ's contract, ponytail's lazy senior developer, Matt Pocock's grilling, Superpowers' brainstorming, zeroshot's plan |
| **orchestrate** | Sends each job to the model `roles.md` names for it, through T3; stops instead of falling back; says who did what | t3-pstack (only its orchestration); Compound Engineering's work |
| **review** | Reviews code, plans and docs with fresh reviewers, at least one from another model family, or reports BLOCKED | Compound Engineering's code review; egm, ponytail-review, Matt Pocock's code review |
| **style** | The smallest change that solves the task, and prose without AI voice in which every fact survives | ponytail; Compound Engineering's noslop |
| **loop** | Plan, work, review, capture the lesson, repeat, up to a pull request; holds back "done" until review ran, the checks pass and a verifier checked every criterion | Compound Engineering's lfg and compound; Writ's independent verifier |
| **init** | Leaves a repository ready for agents (one short agent file with real build and test commands, a roadmap that opens in T3) and keeps instruction files short with a lint the Stop hook runs | Factory's and MinimumCD's binary checks; vLLM's line budget, AGENTS.md Doctor's truth checks, Backlog.md |
| **learn** | Learns from real sessions, tools included; a learned change goes live only after a with/without test, another model's opinion and your approval | autoharness; Harness²'s lesson record, Hermes Agent's curator |

Plus the always-on [rules](#rules), one [installer](#install) and the setup for [T3 Code](docs/t3-code.md).

The plan, the decisions behind it and how each piece is accepted are in [`docs/acceptance-criteria.md`](docs/acceptance-criteria.md). The study that led to them is in [`docs/study/`](docs/study/).

## Research

A skill for researching **how existing systems already solve a problem** before building: "I want something that does X; see how others do it so we don't reinvent the wheel".

The output is a decision: **adopt**, **extend** or **build**. It comes with the alternatives, the risks and what was left unchecked. Every claim points to a source that was read in full.

### Why it exists

In December 2026 we read the code of more than a dozen popular agent frameworks (Superpowers, gstack, pstack, compound engineering, ECC, deer-flow and others) and reviewed studies on research done by agents. Three findings shaped the design:

- **Agents stop early and answer from the search snippet.** Given the same results, models answer without opening any page in 2.6% to 76% of cases, with more outdated answers and unfaithful citations ([Retrieved but Not Read](https://arxiv.org/html/2610.21731)). Asking them to "research more" barely changes this.
- **A citation is not proof.** Even in "deep research" modes, only 40% to 80% of citations support what was claimed ([DeepTRACE](https://arxiv.org/html/2509.04499)). Agents also count copies of the same story as independent sources.
- **A rule in a prompt is a suggestion.** Almost every framework asks for rigor only in text. The few that check anything do it in code. Letting the model decide when to stop goes wrong: it either stops early or loops ([2605.07042](https://arxiv.org/html/2605.07042v1)).

So the rigor lives in `scripts/pa.py`, not in the prompt.

### What `pa.py` does

| Command | What it guarantees |
|---|---|
| `start "<topic>" [--mode deep]` | Creates the research working folder **outside the project** (in `~/.state-of-the-art/runs/`) and marks the run as active. With `--root <project>`, it writes to `<project>/research/` |
| `round <urls...> --lane <lane> --found "<names>"` | Decides **continue or stop**. It stops only when all 5 lanes (libraries, open source, products, how to build, discussions) were searched and 2 rounds in a row brought no new solution, or when the round budget runs out. The rule decides, not the model |
| `search "<query>" --lane <lane>` | Searches Exa only where the lane makes sense: GitHub and package registries for libraries and open source; Hacker News, Reddit, Lobsters and GitHub issues for discussions. Drops results that barely contain the query words, job threads and commit pages. Shows stars, last push and license for each repository, and points and replies for Hacker News threads. The next `round` records everything, and every repository found becomes a candidate |
| `variants <name> --repo <repo> --host "<place>"` | Finds the versions of a tool you named: GitHub repositories that talk about it (first those that also name the place where you want to use it) and forks of the original repository that changed after the fork. For requests like "X, but for Y" |
| `similar <url>` | Finds projects similar to a candidate already found, even those that use other words (Exa `findSimilar`) |
| `read <url>` | Downloads the whole page through Exa, saves it and records it as a source |
| `source <url> --file <text>` | Records a source that was read. Under 1,500 characters it counts as a snippet, not a full read. Groups the same canonical URL and near-identical texts as **one** source |
| `check` | Checks that each *Findings* item has `[S<n>]` or `[inference]`, that every citation exists and was read in full, that each quoted passage is on the cited page and that "consensus" has at least 2 independent sources. Numbers that don't appear in the source become a warning |
| `gate` / `finish` | Checks deliverables, minimum reads and independent sources, the 5 search lanes, that every solution found appears in `candidates.md` (even if discarded) and the counter-evidence and decision sections |
| `stats` | Run metrics, used in the evals |
| `hook` | Stop hook. Silent when no run is active, or when the active run belongs to another session. Otherwise it blocks "done" until the gate passes, at most 3 times, then tells the agent to declare the research **incomplete** |

It uses only the Python 3.9+ standard library. Only `search`, `similar`, `variants` and `read` touch the network: Exa, the GitHub API (through `gh` when installed) and the public Hacker News API. The Exa key comes from the `EXA_API_KEY` variable and the script never writes it down.

### Modes

- **Quick** (for a small question that needs a verdict: two or three named options, or whether a tool exists): up to 3 rounds, any 2 lanes, 2 full reads, 2 independent sources.
- **Fast** (default, minutes): up to 8 search rounds, 5 full reads, 4 groups of independent sources.
- **Deep** (only when you ask): up to 25 rounds, 12 reads and 8 groups. Includes a pause for you to choose between directions, reading the finalists' code and a check by an agent without the conversation's context. See `skills/research/references/deep-mode.md`.

## Install

You need Python 3 on the PATH (as `python3` or `python`) and at least one of Claude Code, Codex or Antigravity (`agy`).

```
git clone https://github.com/vininemer/state-of-the-art.git
cd state-of-the-art
python install.py
```

One command installs the plugin, from the folder you cloned, in each of the three agents it finds, plus the always-on rules (see [Rules](#rules)) and, when you have none, the sample `roles.md` that says which model does which job (see [T3 Code](docs/t3-code.md)). To update: `git pull` and run it again. `python install.py --dry-run` shows what it would do and changes nothing. `python install.py --undo` removes the plugin, the rule copies and the marked block. It touches nothing else, so it keeps no backup.

When they are missing, it also installs two tools: [Backlog.md](https://github.com/MrLesk/Backlog.md) (the roadmap, through npm) and [Engram](https://github.com/Gentleman-Programming/engram) (the memory, through Go, then Engram's own setup in each agent it finds; memory stays on your computer). With T3 Code it copies the after-merge workflow into `~/.t3/workflows/`; T3 runs it only with Settings → Labs → Workflows on. `--undo` leaves Backlog.md and Engram installed: `npm rm -g backlog.md` removes the first; for Engram, remove its entry from each agent first (the steps are at the top of `install.py`), then delete `engram` from Go's bin folder.

Each agent's own commands also work. Antigravity still gets the rules, from the plugin; Claude Code and Codex don't:

**Claude Code**
```
/plugin marketplace add vininemer/state-of-the-art
/plugin install state-of-the-art@state-of-the-art
```

**Codex**
```
codex plugin marketplace add https://github.com/vininemer/state-of-the-art.git
codex plugin add state-of-the-art@state-of-the-art
```
On the first session, Codex asks you to approve the plugin's Stop hook.

**Antigravity** (`agy`): it installs from a local folder, so clone the repository first.
```
git clone https://github.com/vininemer/state-of-the-art.git
agy plugin install ./state-of-the-art
```
To update: `git pull` and run `agy plugin install` again. Inside T3, Antigravity runs with its own settings folder that does not see this install; `python install.py` copies the plugin there too (see [T3 Code](docs/t3-code.md#agent-instances)).

**Other agents:** copy `skills/research/` into the agent's skills folder (for example `~/.agents/skills/`). Without the hook, `pa.py finish` as described in the skill is what holds the agent to the finish line.

Each tool has its own manifest and its own hook format, and `pa.py hook` recognizes which one is calling:

| Tool | Manifest | Stop hook | Shell on Windows | To keep the agent working |
|---|---|---|---|---|
| Claude Code | `.claude-plugin/plugin.json` | `hooks/hooks.json` → `command` | Git Bash | `{"decision":"block"}` |
| Codex | `.codex-plugin/plugin.json` | `hooks/hooks.json` → `commandWindows` | cmd | `{"decision":"block"}` |
| Antigravity | `.antigravity-plugin/plugin.json` | `hooks.json` at the root | cmd | `{"decision":"continue"}` |

**Requirements:** Python 3 on the PATH, as `python3` or `python`, and an Exa key in the `EXA_API_KEY` variable (create one at https://dashboard.exa.ai/api-keys; the free plan gives US$ 10 a month, about 80 research runs). On Windows, saving the variable for the user is enough, even without restarting the terminal. A logged-in `gh` is optional and avoids the GitHub API limit of 60 requests an hour. Without a key, `search` warns and the agent uses its own search tools.

## Rules

The always-on rules live in `rules/`, one file each, and reach every agent from there:

| Rule | What it asks |
|---|---|
| `ask-questions` | Ask through the agent's own question tool, recommended option first |
| `context7` | Fetch current library docs through Context7 (text from Context7, MIT) |
| `research-routing` | Pick one research tool per lookup: Context7, DeepWiki, Tavily or Exa |
| `clear-plans` | Agree on the goal first; plain words in the user's language, a small map, technical details at the end |
| `style` | The smallest complete change, replies a busy reader gets in one read, rewrites that keep every fact (from the `style` piece) |

| Agent | Where the rules go |
|---|---|
| Antigravity | loaded from the plugin's `rules/` folder |
| Claude Code | copies in `~/.claude/rules/state-of-the-art/` |
| Codex | one block between `<!-- state-of-the-art -->` markers in `~/.codex/AGENTS.md` |

To change a rule, edit it in `rules/` and run `python install.py` again.

## Use

Ask normally, in any language; each piece answers in yours. In Claude Code every piece also runs as `/state-of-the-art:<piece>`.

### research

Ask normally, for example: "I want a notification system with retries; see how others do it before we build". Or call `/state-of-the-art:research <topic>`. For deep mode, say "deep research".

The answer comes in the chat. The working files (`brief.md`, `candidates.md`, `report.md`, `sources/` and `run.json`) stay outside the project, in `~/.state-of-the-art/runs/<project>/<slug>/` (or in the folder named by `STATE_OF_THE_ART_HOME`), so research leaves no files in your repository. To keep the research in the project, ask for it: the agent uses `--root .` and the files go to `research/<slug>/`.

When the request names a tool and a place ("something like pstack, but inside T3"), the skill first looks for versions of that tool for that place (forks, ports, adaptations and the place's own equivalent) and only then for the general category.

The skill answers in the language you write in.

### plan

"Let's plan the monthly report export", or "brainstorm how we could add reminders". It reads the code before asking and asks only about what to build and why. You read and confirm one screen: a short story and its acceptance criteria (a small bug gets one line and at most 3). The AI then writes the smallest plan that meets them, with a check for every criterion, and a reviewer from another model family approves it; you are called again only after 3 rejections in a row or when the story or a criterion would change. When the repository has a roadmap, your confirmed story becomes its item. Plans are kept outside the project, in `~/.state-of-the-art/plans/<project>/`, unless you ask for `docs/plans/`.

### orchestrate

"Split this across the models in roles.md", or any request with several steps. Each step goes to a fresh worker on the model [`roles.md`](skills/orchestrate/roles.md) names for that kind of work (feature, refactoring, bug-fix, perf-issue, judgment and prose, workers, reviewers), and the main agent checks every result itself. When the model a role names cannot run, it stops and asks instead of using another model. The reply ends with who did each step. "Set up roles.md" detects what your T3 can run and proposes the file.

### review

"Review my uncommitted changes", "review the last commit" or "review this plan". Fresh reviewers that start with no conversation history, at least one from another model family than the author (through the `reviewers` role), and every finding comes with a concrete failure case. The verdict is Ready, Ready with fixes, Not ready or BLOCKED; BLOCKED means no reviewer from another family could run. Records go to `~/.state-of-the-art/reviews/<project>/`.

### style

Always on, through the `style` rule: the smallest complete change, replies you understand in one read, rewrites that keep every fact. Ask "remove the AI voice from this text" to clean prose (or just point out problems, without rewriting). Levels: `lite`, `full` (default), `ultra`; "stop style" turns it off for the session.

### loop

"Take it all the way to a PR", or "keep going until it works". Plan, work, review and lesson, cycle after cycle (or one pass in `pr` mode). The Stop hook holds back "done" until a review and the project's own check passed on the same revision, at most 3 times; then it says the work is incomplete and what is missing. With a plan, a verifier that wrote none of the code also checks every acceptance criterion before the pull request, and the criteria only a person can check are listed for you. Merge, force-push and deleting data stay with you. A lesson takes its cheapest durable form: a test or lint rule, a coding standard, or a memory in Engram for this repository or for all of them. A pending lesson never delays a delivery.

### init

"Prepare this repository for AI", or `/state-of-the-art:init`. It measures pass-or-fail checks (an `AGENTS.md` with real build and test commands, `CLAUDE.md` pointing to it, a roadmap in `backlog/`, instruction files within 200 lines, 300 for references, with no broken paths or commands), fixes what fails in one commit on a new branch, and changes no file when everything passes. In T3 Code it also adds a Roadmap button that opens the board, and registers the repository for the after-merge workflow, which moves the story to Entregue and opens a small pull request when a doc became wrong. From then on, the Stop hook lints the instruction files an agent changed and holds it back, at most 3 times, while they fail.

### learn

Learns from real sessions, tools included. Hooks in each agent note every tool call in one short, redacted line; nothing is learned in the background. Run "learn from the last sessions" (or `/state-of-the-art:learn`) and the agent reviews what was marked: a lesson is kept only with a quote from the session as evidence, a mistake that repeats the same way becomes a script or a hook suggestion, and a lesson about a tool becomes a `<tool>-learned` skill next to that tool's own, which is never rewritten. A learned change goes live only after it wins a with/without trial, a model from another family agrees, and you approve that exact change. Learned skills live in `~/.state-of-the-art/learned/` and are copied into each agent's skills folder; unused ones are proposed for the archive, never deleted. Switches: `STATE_OF_THE_ART_LEARN=off` stops capture, `STATE_OF_THE_ART_LEARN_EVERY_N` sets how many tool calls mark a stretch of work for review (default 50), `STATE_OF_THE_ART_LEARN_PUBLISH` lists other skills folders to copy into.

## Moving from prior-art

1. Uninstall the old plugin (`prior-art@prior-art`) and install `state-of-the-art` as above. GitHub redirects the old repository address.
2. Move your old runs: `mv ~/.prior-art ~/.state-of-the-art` (or merge its `runs/` folder if the new one already exists). `PRIOR_ART_HOME` still works if you set it.
3. The skill is now called `research`: `/state-of-the-art:research` instead of `/prior-art:prior-art`.

## Evals

See [`evals/`](evals/README.md). None of the tools we studied proved better than the bare agent, so this one has to prove it too: the same questions run with and without the skill.

## Tests

```
python -m unittest discover -s tests -v
```

## License

[MIT](LICENSE).
