# Self-check and the reviewer's approval

Read this at steps 7 and 8, after `plan.py check` passes. The user does not read the plan: you check it as a builder would, then a reviewer from another model family approves it or sends it back.

## Check the plan yourself

Go through the written plan once, as a builder who was not in the conversation:

- **Complete**: no placeholders or half-written sections; every open question is marked blocking or non-blocking.
- **Consistent**: Goal, Story, Acceptance criteria, Steps and Out of scope do not contradict each other.
- **Lazy**: every step serves a criterion; no guard, mode, option or abstraction that no criterion or contract needs; what you chose to leave out is in Out of scope with one line of why.
- **Usable**: a builder could start without inventing behavior, scope or success criteria, and an independent verifier could judge every criterion from its check.
- **Grounded**: every claim about existing code matches the repository; a missing prerequisite that blocks the build is a blocking question.
- **Steps and tests**: each step is concrete and ordered by what it needs; every step that adds behavior has test scenarios naming input, action and expected outcome.
- **Criteria**: each names a concrete check; one covers what must keep working; manual checks say who and when.
- **Plain opening**: someone who never opens Technical details still knows what changes, why this way, and what can go wrong.

Fix failures in place. When a fix would change the story or a criterion, go back to the user (step 4 of [SKILL.md](../SKILL.md)).

## The reviewer

Send the plan to one fresh reviewer from the `reviewers` role whose model family differs from the author's, through `orchestrate`. A new reviewer each round: one that saw the earlier rounds anchors on them. The brief carries only:

- the plan file's path and the repository it changes, with its test command;
- that the Story and the acceptance criteria (without their checks) are a contract the user confirmed: not to be changed, and a plan that cannot meet one is a finding;
- that everything else is the author's call and the reviewer's to judge, the way a lazy senior developer would: a step or mechanism no criterion needs is a finding, and so is a missing piece that makes a criterion fail;
- to check the plan against the real code where it cites it;
- that every finding needs a concrete failure case (given what, what goes wrong), or it is not a finding; style is not a finding;
- from the second round on, the earlier findings and how each was handled, so the reviewer confirms each fix;
- the reply shape: `VERDICT: APPROVED or REJECTED`, then numbered findings, most severe first, each with severity (blocking or minor), the plan ID, the problem, the failure case and the smallest fix.

Then record the verdict: `plan.py verdict <file> --approved|--rejected --reviewer <agent/model> --author <agent/model>`. It refuses a reviewer from the author's family and a contract the user has not confirmed.

- **Approved**: fix the minor findings that hold up (a fix to the story or a criterion goes back to the user), run `plan.py check` again, and go on to step 9.
- **Rejected**: keep each finding that shows a concrete consequence and is not already handled; one that would add a mechanism must also pass "Judge each concern" in [plan-format.md](plan-format.md), or it goes to Out of scope as considered and not built. Fix the plan and send it to a new reviewer. Do not call the user.
- **`"ask_user": true`** (3 rejections in a row): stop. Show the user, in plain words, what the reviewers and you disagree on, with your recommendation, and let them decide.

If no reviewer from another model family can run (none configured, a usage limit, an error), say exactly that and leave the plan at `status: draft`. Never describe the plan as reviewed or approved when it was not.

## After approval

Say in one line who approved it, give the plan file's absolute path and any manual checks a person will have to run, and carry the plan on (step 9).
