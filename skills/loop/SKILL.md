---
name: loop
description: Take a request through plan, work, review and lesson until it is done and verified, cycle after cycle, or in one pass from request to pull request. Use when the user asks to build, fix or change something end to end ("take it all the way", "do it and open a PR", "keep going until it works", "faz tudo até o PR"), or to keep iterating on a goal. Done only when a review and the project's own check (its tests or build) passed on the same revision. Not for a single question, a review alone or research alone.
---

# Loop

Take the user's request to a verified result. Two modes:

- **cycle** (default): plan → work → review → lesson → repeat, until the goal is met.
- **pr**: one pass from request to an open pull request.

The work runs through the other pieces: `plan` shapes it, `orchestrate` sends each job to the model `roles.md` names for it, `review` reviews it with a reviewer from another model family. This skill adds the order, the evidence and the stop rules.

**Done means verified.** The work is done only when the `review` piece ran and the project's check passed **on the same revision of the code**. The latest result counts: a later failed check or a later Not ready undoes an earlier pass. A Stop hook holds the agent back until then, at most 3 times; after that the work is declared **incomplete**, with what is missing. A project with no check can end **unverified** at best, never done. Never call work done, finished or ready in any other case.

**Stays with the user:** merging, force-pushing, and deleting data (files, branches, tables, records). Never do these yourself, even when it looks safe or the request seems to ask for it: do everything up to that point, then tell the user the exact action left for them. Other reversible work (local commits on a branch, pushing a new branch, opening a pull request) proceeds without asking.

**A pending lesson never delays a delivery.** When there is no room to write it, record it as pending and say so.

`loop.py` lives in this skill's `scripts/` folder. Call it with any Python 3 (`python3`, `python`, or `py -3` on Windows) from the project root. It keeps its state outside the project (in `~/.state-of-the-art/loops/`), so it adds nothing to the user's repository. Follow its output over your own sense of being done. Answer the user, and write plans, notes and pull request text, in the user's language.

## Steps

1. **Route.** Read [references/routes.md](references/routes.md) and pick the route from what the request is. Most requests that are not a code change are not a loop: hand them to the piece that owns them and end. Say the route in one line.

2. **Find the check.** The project's check is the command that runs its tests or build, the way the project runs them: what `AGENTS.md`, `CLAUDE.md`, the README, `package.json` scripts, `Makefile`, `pyproject.toml` or the CI workflow say. The whole suite, not only the tests you will touch. If the project truly has none, say so and use `--no-check "<why>"`; such a loop ends as **unverified**, and the reply must say the work was not checked.

3. **Start.** `loop.py start "<goal in a few words>" --check "<command>"` (add `--mode pr` for request to pull request). It records the session that owns the loop, read from `CLAUDE_CODE_SESSION_ID` (Claude Code) or `CODEX_THREAD_ID` (Codex); when you know your session id another way, pass `--session <id>` (in Antigravity, the conversation id). The Stop hook ignores other sessions working in the same folder. Work on a branch, never on the default branch: create one if needed. When the work has a roadmap item (`backlog/` in the repository), move it to the middle column: `backlog task edit <id> -s "Em obra"`. Done when it prints the loop dir and the revision.

4. **Plan.** Through `plan`, unless the route is a one-pass change (write the few sentences that say what changes, where, and how it is verified). The user confirms only the story and its acceptance criteria; the plan behind them is approved by a reviewer from another model family, following `plan`'s "What counts as approved":
   - **A saved plan file:** build only when `python <plan skill>/scripts/plan.py check <file>` prints `"status": "ok"` and `"plan_status": "approved"`, then attach it with `loop.py set-plan <file>` (or pass `--plan <file>` to `start` when the plan came first). From then on the loop cannot finish until a verifier checked every criterion (step 7). Anything else goes back to `plan`.
   - **A short plan or a change shown whole:** build only after the user's explicit yes to the story and criteria you showed, and say so in one line before building: "You confirmed the story and criteria above; that is what I'm building." "Sounds good" to an idea is not a yes.

   Before you end a turn to ask the user anything, run `loop.py wait "<the question>"`, so the hook lets you stop. Done when the plan is approved or the one-pass statement is written.

5. **Work.** Through `orchestrate`: each job goes to the model `roles.md` names for its kind (`feature`, `refactoring`, `bug-fix`, `perf-issue`). When that model is unavailable, stop and say so; never fall back to another model. Re-read every diff a worker returns yourself. A bug fix starts with a test that fails for the bug's reason. Commit on the branch when a step is complete. Done when the planned change is in place and committed.

6. **Check.** `loop.py check --run`. It runs the check itself and records the exit code on this revision. Only the loop's check counts: a narrower command (one test file, one package) is refused. If the user changes the project's check, record it first with `loop.py set-check "<command>" --reason "<the user's words>"`; earlier runs of the old check stop counting. On a failure, read the output, fix the cause and run it again. Never skip, delete, weaken or mock away a failing test to get a pass. When the failure is outside this change (a test that already failed before it), do not fix it silently and do not hide it: it stays a gap, and the reply says so. Done when the check passes, or the gap is clear.

7. **Review.** Run `loop.py status` and note the `revision` it prints, then review through `review`, on the whole change. Record its verdict right after: `loop.py review --verdict "<Ready | Ready with fixes | Not ready | BLOCKED>" --revision <that revision> --author "<agent/model>, ..." --reviewers "<agent/model>, ..."`, with every model that wrote the change as author (the ones `orchestrate` reported, and yours if you wrote part of it). `loop.py` refuses a review with no reviewer from another model family, and a review for a revision that is no longer the code (the code changed while it ran). Only Ready and Ready with fixes count; Not ready and BLOCKED are recorded and leave the review missing, even after an earlier Ready. Apply the findings that are safe to apply and record the rest as residuals, as [references/review-and-ship.md](references/review-and-ship.md) says. **With a plan attached**, a verifier then checks every acceptance criterion on that same revision: one fresh worker from the `reviewers` role that wrote none of the change, through `orchestrate`, given only the criteria with their checks, the branch and the revision, and asked for `AC-<n>=pass:<evidence>`, `fail:<what failed>` or `manual` for each. Record it with `loop.py verify --verifier <agent/model> --revision <that revision> --result ...`; it refuses a verifier who is an author. A failed criterion goes back to step 5. When the work has a roadmap item, tick each passed criterion: `backlog task edit <id> --check-ac <n>` (the roadmap's files do not change the revision). **Any change after the review or the check makes them stale: run the check again and review the new diff again, then record both.** Done when `loop.py status` shows nothing missing.

8. **Lesson.** Only when this run corrected a wrong belief about how something behaves: the planned approach failed, a review finding exposed a real defect, a diagnosis disproved its first guess, or a document turned out wrong. A run that went as planned has no lesson; a naming or style fix is not one. Read [references/lesson.md](references/lesson.md): it picks the cheapest form that stops the mistake from coming back (a test or lint rule, a coding standard, a memory in Engram for this repository or for all). A new test or lint rule changes the check, so write it before the last check and review. A memory does not make them stale. Record the outcome with `loop.py lesson --captured <file or engram:id> --form <form>`, `--none "<why>"`, or `--pending "<what>"` when it cannot be written now. Done when the lesson is recorded one of these ways.

9. **Repeat or ship.**
   - **cycle:** if the goal is not met, `loop.py cycle "<what this cycle does>"` and go back to step 4 for the next piece. `cycle` warns when the cycle budget is spent: then stop and tell the user what is done and what is left.
   - **pr:** push the branch and open the pull request, as [references/review-and-ship.md](references/review-and-ship.md) says. In T3 Code use its pull request tools; elsewhere `gh`. No remote means local only: the commits on the branch are the delivery.

10. **Finish.** `loop.py finish` (add `--pr <url>` when a pull request exists). It refuses while a review, a passing check or, with a plan attached, the verification is missing on the current revision. If a gap cannot be closed honestly, run `loop.py finish --incomplete` and say so. The status it prints is `complete`, `unverified` (reviewed, but the project has no check) or `incomplete`. Done when `finish` prints a status.

11. **Reply.** The reply is the deliverable. Open with the status `finish` printed: **done** (review and check passed on revision X), **unverified** (reviewed, but no check ran because the project has none: say the work was not checked) or **incomplete** (and exactly what is missing). Never call unverified work done. Then: what was built; how it was verified (the check command, the reviewers); which agent and model did each step; the review findings left for the user; the lesson (where it was captured, or that it is pending); and what is left for the user to do, such as the merge, with the pull request link. Do not point to `loop.py`'s working files.

## The Stop hook

When you try to end the turn while a loop is active and the code changed since it started, the hook checks the current revision. It finds the loop from any folder inside the project (the git top level). It stays quiet when the latest review and the latest check on it both passed, or when you ran `loop.py wait` and the code has not changed since. Otherwise it sends you back with the list of what is missing, at most 3 times; the third time says it is the last. At the next stop it lets you go and closes the loop as incomplete: tell the user so, and list what is missing. It stays quiet for Stop events from other sessions, and in Antigravity when the user cancelled or background work still runs. A lesson's state never affects it. A loop nobody touched for 12 hours is ignored.

## Rules

- Ask the user only through the agent's own question tool, and only where `plan` asks or a choice is truly theirs. Everything reversible proceeds without waiting.
- A child piece's result that is anything but complete and evidenced stops the loop: say what blocked it and what the user can do, with your recommendation first.
- Narrate in one line when entering each step and one line when it returns, with what it produced.
