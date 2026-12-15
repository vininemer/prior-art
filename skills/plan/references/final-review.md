# Final review and approval

Read this at step 9, after `plan.py check` passes. It covers the review before the user sees the plan, the review by another model, and the approval question.

## Check the plan yourself

Go through the written plan once, as a builder who was not in the conversation:

- **Complete**: no placeholders or half-written sections; every open question is marked blocking or non-blocking.
- **Consistent**: Goal, Requirements, Acceptance criteria, Steps and Out of scope do not contradict each other. Could someone find a contradiction in each section in one pass? Could a colleague who was not in the conversation say what this work is from the Goal alone?
- **Focused**: the plan covers one piece of work; anything around it appears only as context or Out of scope.
- **Usable**: a builder could start without inventing behavior, scope, users or success criteria, and an independent verifier could judge every criterion from its check.
- **Grounded**: every major decision rests on the conversation, the code or research; every claim about existing code matches the repository. A prerequisite that is missing and blocks the build is recorded as a blocking question. Planned additions need not exist yet.
- **Nothing invented**: the plan does not add behavior the user never discussed; your own calls are marked `(assumed)`.
- **Steps**: each is concrete and ordered by what it needs; IDs are unique and were not renumbered.
- **Tests**: every step that adds behavior has real test scenarios naming input, action and expected outcome; `Test expectation: none` appears only on steps with no behavior change. A test-first, characterization or smoke-test signal found during research is carried as a note on the relevant steps.
- **Criteria**: each names a concrete check; one covers what must keep working; manual checks say who and when; vague words became numbers.
- **Design picture**: when the work has 3 or more components talking to each other, protocol steps, states or decision points, Technical details has a diagram for each such shape.
- **Scope**: work planned elsewhere is under Out of scope as left for later, separate from concerns considered and not built.
- **Delivery**: more than one pull request only for a reason the format accepts, each saying what it waits on.
- **Settled decisions**: kept as the user made them, never silently rewritten; each step that carries one cites it.
- **Plain opening**: someone who never opens Technical details still knows what changes, why this way, and what can go wrong.

When the plan came from an earlier draft or spec, reread it and confirm nothing it discussed was silently dropped, its boundaries and success criteria survived, and its blocking questions were answered, assumed or kept open.

Fix failures in place when the fix keeps the user's intent. When a fix would choose or change behavior or scope, ask one targeted question (in the next round) and update after the answer. If nobody can answer, keep the plan at `status: needs-input` rather than letting the builder invent the answer.

Then confirm the plan got stronger in specific ways, not merely longer.

## Review by another model

Send every full plan to `review` before asking for approval. Give it the plan file's path and the goal of the work, not your reasoning or the conversation: it reads the plan cold, through a reviewer from another model family. The review is read-only, so it runs before approval, even though `review` sends it through `orchestrate`.

- Keep a finding only when it shows a concrete consequence if the plan stays as it is, and the plan or a settled decision does not already handle it. A finding that would add a mechanism must also pass "Judge each concern" in [plan-format.md](plan-format.md); one that fails goes to Out of scope as considered and not built.
- Fix the findings you keep in place, then run `plan.py check` again.
- A finding that needs the user's decision becomes a question in the approval round, with your recommendation.
- If `review` is not installed, could not start, or reports BLOCKED (no reviewer from another model family is available), say exactly that in the reply. Never describe the plan as reviewed when it was not.

A short plan skips this; offer it in the approval question instead.

## Ask for approval

Show the plan in the chat: the plain opening, the map, the acceptance criteria one line each, the decisions you took as `(assumed)`, the open questions, the review result in one line, and the plan file's absolute path. Then ask through the question tool, recommended option first:

- **Approve the plan** (recommended when no blocking question is open)
- **Change something**: the user says what; revise and ask again
- **Answer the open questions first** (recommended instead, and Approve not offered, while a blocking question is open): ask them in the same round
- **Have another model review it first**: only for a short plan, or a full plan whose review did not run

The user can also say they are done. A revision is not an approval: after any change, show what changed and ask again.

## After approval

1. Record the approval as "What counts as approved" in [SKILL.md](../SKILL.md) says: set `status: approved` in the plan file, or, for a plan that lives only in the chat, say in the chat that this version is the approved one. Save a full plan if it was not saved: `plan.py path "<topic>"`.
2. Offer the next step, without starting it: `orchestrate`, to build the plan step by step with the models `roles.md` names; or `loop`, to carry it from here to a pull request with review. If the user's request already said what happens after approval, do that instead of asking again.
3. Close with the plan's path, the key decisions, and any manual checks a person will have to run.

If the user stops with blocking questions open, say the plan is paused, list what holds it, and say they can tell you to go ahead anyway, in which case each open item becomes an explicit assumption.
