---
name: init
description: Make a repository ready for AI agents and keep its instruction files lean. Measures binary readiness checks (one agent file with a build and a test command, tool files that point to it, a roadmap visible in T3, instruction files within their line budget and with no broken paths or commands), fixes what fails in one commit on a new branch, and changes nothing when everything passes. Use when the user says "init", "prepare this repo for AI", "deixa o repositório pronto para IA", starts using State of the Art in a repository, or asks why agents struggle in a repository. Not for writing features.
---

# Init

Leave the repository in a state where an agent can clone it, build it, test it and read a short, true set of instructions, with no person in the loop. Measure first; fix only what fails; when everything passes, change nothing.

`init.py` lives in this skill's `scripts/` folder. Call it with any Python 3 (`python3`, `python`, or `py -3` on Windows) from the repository root. Follow its output over your own sense of being done.

## The checks

`init.py check` prints each check as pass or fail:

- **agent-file**: `AGENTS.md` at the root. Codex reads it as is; the other tools point to it.
- **build-command** and **test-command**: a line `- Build: \`<command>\`` and a line `- Test: \`<command>\``, one command each, the way the project really runs them. A project with no build says `- Build: none (<why>)`. The test command gives a clear pass or fail by its exit code.
- **tool-files-point-to-agent-file**: `CLAUDE.md` holds `@AGENTS.md` (Claude Code imports it); a `GEMINI.md`, when present, points to `AGENTS.md` too. Instructions live in one place.
- **roadmap**: a Backlog.md roadmap in `backlog/` with the columns `A fazer`, `Em obra`, `Entregue`, reading other branches.
- **lint**: every instruction file (`AGENTS.md`, `CLAUDE.md`, `GEMINI.md`, `SKILL.md`, files under `rules/` and `references/`) is within its budget (200 lines, 300 under `references/`) and its links exist. In the repository's own agent files, the paths and the `npm run`, `pnpm`, `yarn` and `make` commands cited as code exist too.

`init.py check --run` also runs the build and test commands and records their exit codes. `init.py lint [files]` runs the lint alone.

## Steps

1. **Measure.** `init.py check --run`. When the status is `ready`, the repository needs nothing: change no file, create no branch, and go to step 6. Done when you know which checks fail.

2. **Branch.** Create a new branch (`init/pronto-para-ia`) from the current one. Done when you are on it.

3. **Fix what failed**, and only that:
   - **Agent file.** Find the real commands in `package.json` scripts, `pyproject.toml`, `Makefile`, the CI workflow or the README, and run them before writing them down. Keep `AGENTS.md` to what an agent cannot find alone: the build and test lines, the one or two commands that verify a change, and rules the code cannot enforce. No overview of the code, no generic advice ("write clean code"), nothing the agent already does right without being told: longer instruction files cost more and do not help.
   - **Tool files.** `CLAUDE.md` with the line `@AGENTS.md`. Leave other content the user wrote there, below that line.
   - **Roadmap.** When `backlog/` is missing: `backlog init "<project name>" --defaults --integration-mode none --auto-open-browser false`. Then edit `backlog/config.yml` directly (the command line refuses to set statuses): `statuses: ["A fazer", "Em obra", "Entregue"]`, `default_status: "A fazer"`, `check_active_branches: true`. When `backlog` is not installed, install it with `npm i -g backlog.md`; without Node, say so and leave this check failing.
   - **Lint.** A file over its budget is split (a reference file the main one links to) or pruned; never compress the prose to fit. A broken path or command is fixed to the real one or removed. A rule an agent follows anyway is deleted. A rule a test, a lint rule or a CI check can enforce becomes that check instead.

   Done when every fix is written.

4. **Measure again.** `init.py check --run` until it prints `ready`. A check you cannot make pass (no Node for the roadmap, a test suite that already fails) stays failing: say so, do not hide it. Done when it is `ready` or every remaining failure has its reason.

5. **One commit.** Commit everything on the branch in one commit (`init: repositório pronto para IA`). Do not push or merge unless the user asks. Done when the commit exists.

6. **T3 Code.** Every time, also on a ready repository; it changes no file in it. Only in T3 Code (the `t3_project_*` tools exist):
   - **Roadmap button.** `t3_project_read` the project. When none of its scripts is named `Roadmap`, call `t3_project_update` with every script it already has plus `{"id": "roadmap", "name": "Roadmap", "command": "backlog browser --no-open --port 6420", "icon": "play", "runOnWorktreeCreate": false, "previewUrl": "http://127.0.0.1:6420", "autoOpenPreview": true}`. The list replaces the old one: a script left out is deleted.
   - **After the merge.** `init.py register` records the project for the T3 workflow that, after each merge, moves the story to Entregue and opens a small pull request when a doc became wrong. When it fails because workflows are off, tell the user to turn on Settings → Labs → Workflows.

   Done when both are in place, or you said why not.

7. **Reply**, in the user's language. Open with two or three plain lines: whether the repository is ready for agents now, what changed for whoever works in it, and what still fails and why. End with a technical section: the checks before and after, each changed file in one line, and the T3 setup.

## Keeping it lean

The Stop hook runs the same lint on the instruction files changed in the working tree and holds the agent back, at most 3 times, while they fail. So an agent that grows `AGENTS.md` past its budget, or cites a script that does not exist, fixes it before it stops.
