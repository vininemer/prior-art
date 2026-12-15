# Choosing the route (step 1)

Read this before choosing the route. It defines the routes, their order when more than one matches, and what each one hands on.

## What the session names

The work starts from what the request and the conversation carry: a feature description, an issue reference, a plan path, a plan `plan` wrote earlier in this session. A plan file that exists in the project but that nothing in the session names is not the work: never search for one and act on it. Never plan from scratch over a plan the session names.

When the request passes an issue reference (`#123`, an issue URL, a tracker key), read the issue and state its title before any work starts. If the title cannot be read, say so instead of guessing it.

## Routes, in order

Classify from the request and short reads of what it names, only as far as needed to choose. Take the first route that matches.

1. **Plan path.** The request asks for a named plan to be carried out or continued. A plan that is only requirements, or one from an earlier session, goes to `plan` first, which checks it against the code as it is now. A plan `plan` wrote in this session and a reviewer approved (or, for a short plan, whose story and criteria the user confirmed) is the work. A request that only mentions a plan while asking something else ("is this plan sound?") is routed by what it asks.
2. **Defect.** A concrete report of failing or wrong behavior that the request asks to have fixed: an issue, a stack trace, a failing test, a description of broken behavior. The work starts by reproducing it with a test that fails for the bug's reason; then the fix, through `orchestrate` with the `bug-fix` role. A request for the diagnosis alone ("why does this test fail?") is route 5.
3. **Judgment on the way to a change.** The change depends on a decision the user did not settle: adopting or replacing a named tool, choosing among approaches, a "should we" attached to a build. Run `research` first. A verdict that supports the change continues to route 4 or 6, carried as evidence, never as a decision the user made. A verdict against it stops the loop with the verdict and its evidence.
4. **Product shape unsettled.** More than one product behavior is a plausible reading. When a person is there to answer, `plan` asks (at most 4 questions a round, recommended option first). When nobody is, `plan` records the open question as an explicit assumption, and the pull request body carries it.
5. **A result that is not a code change.** Research, a review of existing code, an explanation, a judgment with nothing to build: hand it to the piece that owns it (`research`, `review`) or answer it, and end. That is not a loop: no `loop.py start`.
6. **Plan.** Everything else that changes the code goes to `plan`.
   - **One pass, no plan.** Skip `plan` when the change can be stated, done and verified in one pass with no decision the user would weigh. Choosing a behavior, value or interface that the request and the code do not settle is such a decision, however small. Plan instead when a read surfaces a decision, when the change touches a risk surface (authentication, payments, migrations, stored data, external contracts), or when the request asks for a plan. Plan when unsure. Otherwise write a few sentences saying what changes, where, and how it is verified. That statement is the work.

When unsure between two routes, take the one that asks more of the evidence: `research` before a change that hangs on an unsettled judgment, the defect route when the report is concrete, a plan over one pass.

## Stop, and say why, when

- The work cannot be produced: `plan` returned blocked, the diagnosis found no safe fix, `research` did not support the change, or the model a role names is unavailable.
- A piece's result is anything but complete and evidenced.
- A decision the user settled turns out to be wrong.

A stop leaves nothing pushed that was not already pushed. Open the stop message with the stop itself: at which step, what blocks it, and the decision the user has to make, with your recommendation first. Then recap what was done and where it was left.
