# Reading an episode: what counts as a lesson, and which form it takes

Adapted, with changes, from the base project's reflector prompt (MIT) and the second source's lesson prompt and its rule on where a change belongs (Copyright 2026 Google LLC, Apache-2.0). Sources, commits and licenses in [../UPSTREAM.md](../UPSTREAM.md).

## Signals worth a lesson

- The user corrected the style, format, length, workflow or order of steps. Frustration ("stop doing X", "too long", "just answer") is a first-class signal.
- A non-obvious technique, fix, workaround or debugging path worked, and a later session would need it.
- A skill that was loaded turned out wrong, missing a step or out of date.
- A setup step, install command or config fix unblocked a tool.
- A tool was used badly before it was used well: wrong arguments, wrong order, a missing first call, output misread. These are tool lessons (`--tool`).
- The same failure repeated with the same signature (`repeated_failures` in `learn.py episode`). That is a candidate for a script or a hook, not text.

Skip one-off stories and failures caused only by this machine on this day.

## The lesson itself

- `situation` describes the **shape** of situation the lesson applies to, so it can fire on a different task. Not this task's facts.
- `lesson` is what to do, stated so it can be applied and checked, naming the tool, file type or command it concerns.
- Too generic is useless ("be careful with deploys"); too specific never fires again ("the build broke on Tuesday at line 42"). Aim between: "when the release CLI deploys to production, pass `--env` explicitly; without it the command aborts after building".
- `evidence` is a word-for-word quote from the episode (`--records` or `--window` shows the text). The script checks it is there. Quote the user's own words when they corrected something.
- Confidence: `high` when one quote shows the problem and the fix both; `medium` when the fix is clear but rests on one run. When the only support is a guess, or several changes happened at once and nothing isolates which one helped, keep nothing: the record says so (a guessed attribution poisons every later session).

## Which form

A lesson that is a fact or a rule with no procedure behind it ("this project runs its tests with `make check`", "the user wants answers in Portuguese") is not a skill: save it in Engram with `mem_save`, `scope: project` when it holds only in this repository and `scope: personal` when it holds in every one. First look for one on the same subject with two searches, `mem_search` as usual and `mem_search` with `scope: personal` and `all_projects: true`; correct a match with `mem_update`, passing as `expected_project` the project the search shows on it, and delete a wrong one with `engram delete <id> --hard` from the command line. Then `learn.py close <episode> --reason "saved in Engram as <id>"`.

For everything else, prefer, in this order:

1. **A learned skill** for anything with a recognizable trigger: a procedure for a tool, a file type, a recurring situation. This is the default. Its `description` is the trigger: one sentence, trigger first ("Use when ..."), naming the words a user would type. The body opens with the rule in a line or two; detail goes to `references/` inside the skill. At most 40 non-blank lines.
2. **A script** (in the learned skill's `scripts/`) for a deterministic step the session did by hand and got wrong, or did slowly. Required when the same mistake repeats the same way: text can be skipped, a script cannot.
3. **A hook** when a recurring, mechanical problem is best caught in the tool loop: a hint after an error signature that keeps coming back, a check right after a write, a cap on a tool that runs away. Hook files belong to the user or to this kit, so a hook is always a **suggestion** with the hook entry and its script.

Always-on text (rules, `AGENTS.md`, `CLAUDE.md`) is the most expensive form: it is in context on every run. Never propose new always-on text when a skill with a trigger would do; if it must change, it is a suggestion.

## Tool lessons

A lesson about a tool (an MCP server such as craft-anything, or a command-line tool) goes into the learned skill `<tool>-learned`, which is published next to the tool's own skill. Its description says when to use it alongside the tool ("Use when using craft-anything to ..."). The tool's own skill is never rewritten: when the lesson shows that skill is wrong or missing something, send a suggestion targeting it; the user can also forward it to the tool's maintainer.

A tool that changes real things (a deploy, a push, a database, a payment, the desktop) is marked real-effect. The script decides: any tool it does not know to be read-only counts as real-effect, and so does any lesson whose episode ran such commands. Its trial runs only in a sandbox named before the run, or not at all (see [trial.md](trial.md)).

## Reconcile and compare first

Read `learn.py index` before creating anything. A new skill that duplicates or contradicts an existing learned skill is a defect: patch the existing one instead, or fix the old statement in the same round. When two existing learned skills plainly cover the same class of work, merge them (see [curate.md](curate.md)).
