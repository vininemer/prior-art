# Research

Read this at step 6, before gathering anything beyond the step 2 look-around. Research is for decisions: if a finding would change nothing in the plan, it is not worth gathering.

## Inside the project

A short plan does not send subagents: read the files the request names and their tests, and any earlier plan or learning note whose title matches the topic.

A full plan gathers, in parallel when the host allows:

- **Patterns**: how the project already does what this plan needs, with the files, modules and tests that implement it. Exact dependency or runtime versions only when the plan or an outside lookup depends on them.
- **Learnings**: lessons in Engram on the same area (`mem_search` in this repository, and again with `scope: personal` and `all_projects: true`), and earlier notes (`docs/learnings/`, `docs/solutions/`, past plans) when the project keeps any.
- **Behavior the decision depends on**: when a choice depends on how the system behaves today (what triggers what, what state changes, who owns it, how it fails), trace that path before fixing the choice. Label what you could not trace.
- **Flows and edge cases**: for broad work, walk the user flows and list missing edge cases, state changes or handoff gaps. Keep only those that materially change the plan, and judge each one by the test in [plan-format.md](plan-format.md) ("Judge each concern").

For a wide area, give each lookup to a fresh subagent with only the question, the places to look, the settled decisions (see [settled-decisions.md](settled-decisions.md)), and a request for a short gist plus quotes with `file:line`. Read the quotes only when the gist can change a decision. To send a lookup to the model `roles.md` names for workers, go through `orchestrate`; lookups are read-only, so they may run before approval.

Watch for signals about how the work should be built: the user asks for test-first; the area is old or weakly tested (add characterization tests before changing behavior); the work is mostly configuration or packaging (a smoke run proves more than unit tests). Carry such a signal into the relevant steps as a one-line note. Ask the user only when it changes sequencing or risk and cannot be inferred.

## Outside the project

Decide whether outside research adds value, in this order:

1. **An explicit request wins.** If the user asks for outside input (what others do, prior art, "what should we borrow", best practices, official docs, alternatives, a named outside technology to consult), outside research is required, however strong the local patterns look. Only an explicit opt-out ("no web research") skips it. Verbs like "improve" or "make better" are not such a request.
2. **Classify the need**:
   - **How to build it well**: the approach is settled; the question is current docs, constraints, known pitfalls, deprecations. Fetch the official docs for the exact versions the project uses (through Context7 when it is available).
   - **What options exist**: libraries, products, prior art, build vs buy, what competitors do. Run the `research` piece with the question; it finds, reads and compares existing solutions and returns a decision (adopt, extend or build). Bring its decision and sources back into the plan.
   - **Both**: options first, through `research`, then the docs for the chosen option only.
3. **Without an explicit request, lean toward outside research when** the topic is high-risk (security, payments, privacy, external APIs, migrations, compliance); the project has fewer than three direct examples of the pattern this plan needs; the project has patterns for an adjacent area but not this exact one (HTTP clients but no webhook receivers), in which case aim the research at that gap; the user is in unfamiliar territory; or the plan depends on an unsettled choice among outside options that shapes a decision, a dependency or the architecture, with no settled team choice already in place.
4. **Skip it when** the project already shows a strong, current local pattern with several direct examples, the user already knows the shape they want, or it would add little.

When an explicit request meets a settled team choice, narrow the research to that choice's current docs and pitfalls instead of re-surveying the options.

Say the decision in one line before continuing: "The project has solid patterns for this, so no outside research." or "This touches payments, so I'll check current practice first."

If outside research was requested but could not run (no web tools, a failed run), never present the plan as researched: say so, and record it in the plan as an assumption or an open question.

## Using what you found

- Findings land where they change a choice: a decision's reason, a risk, an out-of-scope line, or the sources in Technical details. A finding that shaped nothing does not go in the plan.
- When research shows the work touches something other systems depend on (environment variables read elsewhere, public APIs, CLI flags, CI configuration, shared types, docs linked from outside), a short plan becomes a full plan. Say so in one line.
- Do not run tests, build the app or probe runtime behavior while planning. Changing code to see what happens is building.
