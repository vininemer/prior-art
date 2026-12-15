# Plan format

Read this at step 8, before writing. It says what the plan contains and in what order. A great plan lets three readers act: the **builder** (an agent or a person) starts from the decisions everything rests on and clear step boundaries; the **reviewer** sees those decisions and the scope in one pass; the **future reader** can trace why the work was done and what shaped it. A section belongs only when it serves one of them.

## Order: plain words first, technical details last

1. The plain opening block (3 to 5 lines, no heading).
2. The map (a short `mermaid` diagram).
3. Goal, Requirements, Acceptance criteria, Steps, Decisions, and the other sections that apply, in plain words.
4. **Technical details**, always the last section: files, commands, code terms, unit-by-unit detail, test scenarios, sources.

Write the headings in the user's language. The checker in `plan.py` recognizes the last heading as "Technical details", "Detalhes técnicos", "Detalles técnicos" or "Détails techniques"; in any other language, put the line `<!-- technical-details -->` right before that heading.

## Template

````markdown
---
title: <short title>
date: <YYYY-MM-DD>
status: draft
---

(`plan.py confirm` adds `contract`, `contract_hash` and `task`; `plan.py verdict` adds `approved_by` and `rejections`.)

# <Short title>

<What changes in practice, in everyday words. Why this path. What can go wrong.
3 to 5 lines. No file names, commands, routes, tables or code terms.>

## Map

```mermaid
flowchart LR
  subgraph Today
    A[how it works now]
  end
  subgraph Comes in
    B[what this plan adds or changes]
  end
  subgraph After
    C[where we end up]
  end
  A --> B --> C
```

## Story

<Who wants what, and why: one or two sentences, the user's words where possible. One line for a small bug.>

## Goal

<The outcome someone can observe afterwards.>
Means: <the chosen approach in one line, citing its decision, e.g. (D-2)>

## Requirements

- R1. <what must be true, one sentence of intent plus at most one qualifier>

## Acceptance criteria

- **AC-1** WHEN <event> THE SYSTEM SHALL <behavior>. Check: <test to add or run, command, or end-to-end scenario>.
- **AC-2** <Existing behavior> keeps working. Check: <existing tests or command>.
- **AC-3** <Outcome no automated run can check>. Check (manual): <who checks what, and when>.

## Steps

- U1. <what this step delivers, in plain words> (needs: nothing)
- U2. <...> (needs: U1)

## Decisions

- D-1 <what was decided>, because <reason>. (user-directed, chosen over <alternative>)
- D-2 <...>. (assumed)

## Open questions

- Q-1 (blocking) <question> Suggested: <default>. Decides: <who>.

## Out of scope

- <Left for later, and where it goes.>
- <Considered and not built: why, and what evidence would change the call.>

## Technical details

<Context, design, each step in detail, verification, delivery. See below.>
````

Leave out any section with nothing to say, except the opening block, the map, Goal, Acceptance criteria and Technical details, which every plan has. A placeholder section is worse than none. An empty "Open questions: none" signals false uncertainty.

## The opening block

The reader is the user, not the builder. In everyday words, in the user's language: what changes in practice for the people who use it, why this path over the others, and what can go wrong. No file names, routes, tables, commands, library names or infrastructure terms; those go in Technical details. No openings like "Executive summary", no "robust" or "comprehensive", no lists of three adjectives.

## The map

A short `mermaid` diagram: where things are today, what comes in, and where we end up. A handful of boxes, labeled in the user's words. It complements the text and never replaces it: everything the map shows is also said in words. A second diagram of how the parts fit (components, a sequence, a state machine) belongs in Technical details, under Design, when the shape is hard to follow in prose: 3 or more components talking to each other, 3 or more steps of a protocol, 3 or more states, or 3 or more decision points.

## Story and contract

The Story section and the acceptance criteria (each without its check) are the contract the user confirms ([contract.md](contract.md)). They fit on one screen: the story's lines plus one line per criterion, at most 30, and `plan.py check` enforces it. The checker recognizes the heading "Story", "História", "Historia" or "Histoire"; in any other language, put the line `<!-- story -->` right before it. After the user's yes, `plan.py confirm` records the contract's fingerprint; editing the story or a criterion afterwards makes it `changed`, while editing a check does not.

## Goal

The outcome: what is true for users or operators afterwards, phrased so it would still be the goal under a different implementation, and checkable by someone who does not know the internals of what changes. Test: if the implementation changed, would this still be the goal? Could someone outside the changed part tell whether it was met? No to the first makes it the Means; no to the second means the real goal is whatever depended on that part.

When the request supplies only an approach ("move X out of A into B"), that approach is the **Means** line, and the Goal is the outcome it serves, taken from the request's motivation, the project's stated problem, or asked for. Never the approach restated.

## Requirements

What must be true, each `R<n>.` one sentence of intent plus at most one qualifier. Group them under short bold labels when they cover distinct concerns ("Sending", "Opting out"); numbering stays continuous across groups. A requirement commits only what the user asked for or chose, what those need in order to work, or what passes the recommendation test in [interaction-rules.md](interaction-rules.md). For a very small plan, the acceptance criteria can carry the requirements and this section can go.

## Acceptance criteria

Every criterion states an observable outcome and then names its check. This is what lets a builder and an independent verifier judge the work without asking you.

- Use the form that fits: `WHEN <event> THE SYSTEM SHALL <behavior>`, `IF <unwanted situation> THEN THE SYSTEM SHALL <response>`, or `THE SYSTEM SHALL <property>` for limits that always hold. Write them in the user's language (in Portuguese: `QUANDO ... O SISTEMA DEVE ...`, `SE ... ENTÃO O SISTEMA DEVE ...`).
- The check label is `Check:`, or `Verificação:` in Portuguese (`Comprobación:` in Spanish, `Vérification:` in French). A check is concrete: a test to add or run, a command, or an end-to-end scenario with its expected result.
- Cover a failure or edge case inside the criterion whose check covers it.
- One criterion covers what must keep working, such as the existing tests or an unchanged public interface. For refactors and upgrades it is the main one; in a new project it is the project's own test command.
- If nothing can run a check yet, say the builder adds the test. Flag a criterion that cannot be checked at all.
- Use `Check (manual):` only for what an automated run cannot do: production, real devices, other platforms, credentials, paid services, settings outside the repository, or a person's judgment. Say who checks what and when, preferably before merge. A run lists these for a person and never reports them as passed.
- Limits and non-goals go in Out of scope or the requirements, not in criteria.

Fit the checks to the work:

- **Bug or slowdown**: a test that reproduces it first. If the cause is not confirmed, the plan is the reproduction, a measurement or an investigation, not a fix for a guess.
- **Investigation**: each question answered with evidence and a recommendation; no code change unless the plan says so.
- **Something people look at**: screenshots or a visual review against the reference named in the plan, plus accessibility checks.
- **Performance**: a threshold, how it is measured, and the variance allowed.
- **Documentation**: accurate against the code, examples run, the docs build if there is one.
- **Infrastructure or configuration**: a dry run, plan diff or contract test, and how it is undone.
- **Security fix**: describe the fix, not how to exploit the flaw.

Then consider compatibility and migration, security, rollout, observability, failing external services, data volume and concurrency, and empty, loading and error states. Add a criterion only for those the change really affects, with numbers instead of vague words.

## Steps

Start from how the result will be used: who calls it, runs it or depends on it, what they see when it works, and who finds out when it fails. Steps deliver that use and keep existing contracts working.

Each step `U<n>.` is one meaningful change a builder could land as one commit: focused on one component or behavior, ordered by what it needs, concrete enough to build without inventing the plan. No 2-minute micro-steps; no step spanning unrelated concerns. Here, one plain line each; the files, approach and test scenarios go in Technical details under the same ID.

IDs are stable: never renumber. A new step takes the next free number; a split keeps the original ID on the original idea; a deleted step leaves a gap.

## Decisions

Each `D-n` is the decision, then at most one line of reason, then its provenance: `(user-directed, chosen over <alternative>)`, `(user-approved)`, or `(assumed)` for your own calls the user has not confirmed (see [settled-decisions.md](settled-decisions.md)). When a decision governs specific requirements, cite them ("governs R2, R4"). The rule itself lives on the requirement; the decision does not restate it.

When there was a real choice of approach, add **Approaches considered**: the 2 or 3 ways, what each trades off, which one was picked and why.

## Open questions

`Q-n (blocking)` stops the build until answered; `Q-n (non-blocking)` can be answered during the build. Each has a suggested default and says who decides. A plan with a blocking question stays `status: needs-input`. Record execution-time unknowns honestly (exact helper names, final query details, behavior that depends on seeing real test failures) instead of pretending they are settled.

## Out of scope

Two kinds, kept apart:

- **Left for later**: real work, planned elsewhere (another plan, another pull request).
- **Considered and not built**: a concern you, research or a reviewer raised and that failed the test below, with one line on why and on what evidence would change the call.

Adjacent cleanup, "while we're here" refactors and features nobody asked for go here, not into the steps, unless the user explicitly asked for them.

## Judge each concern

Any design has one more way to fail, so a concern is a claim to judge, not an item to build. Build a mechanism the request did not ask for (a guard, retry, recovery path, mode, option, abstraction or extra procedure) only when an existing contract requires it, or when:

- **leaving it out causes harm nobody would catch in time**: the failure can actually happen here (trace it; do not assume it), and the way the result is used would not surface it quickly to someone who can fix it cheaply; or
- **adding it later would be expensive**, because it concerns stored data or its format, a public or shared interface, money, or security.

A mechanism that passes gets the smallest form that closes its gap. This test sizes what the request did not ask for; it never trims what it did. When a needed safeguard and a requested behavior truly conflict, plan the behavior as requested and record the conflict as an open question. When you cannot tell whether leaving something out lets harm land, build it.

## Technical details

The last section. It holds everything a builder needs that the user does not need to read:

- **Context**: the files, entry points and evidence the plan rests on, with `path:line` where it helps; the target repository when it is not this one; sources from research, next to what they justify. A record of the planning process itself is not context.
- **Design**: diagrams or short pseudo-code when the shape is hard to follow in prose. Directional, not code to copy.
- **Each step in detail**, under its ID (`U1. <name>`):
  - Requirements and criteria it advances (`R1, AC-2`)
  - Needs (`U1`)
  - Files: repository-relative paths to create, change or test, including the test file for any step that adds behavior
  - Approach: key choices, data flow, boundaries; cite the requirements and decisions instead of restating them; sequenced work as a short ordered list
  - Patterns to follow: existing code or conventions to mirror
  - Test scenarios: one per line, each naming the input, the action and the expected outcome, covering the happy path and the edge cases, failure paths and cross-layer behavior the step really has. A step with no behavior change (pure configuration, scaffolding, styling) says `Test expectation: none, because <reason>`
  - Done when: the outcome that shows the step is complete
- **Verification**: the project's real commands that prove the plan (its test command, linters, build), not a generic "run the tests". For an optimization goal, the measured threshold.
- **Delivery**: one pull request by default. Split only when the project's own rules require a separate approval, a person must review and one change would be too big to review well, a part must reach production first, or a later part cannot merge until an earlier one is deployed or has migrated data. Name the reason for each extra pull request and what it waits on. A part blocked by something that will not clear during this work goes to Out of scope as left for later.

## Writing rules

- **Lead with the decision or outcome**, then the reason, then background.
- **One owner per rule.** A rule (a limit, threshold or protocol) is stated in full once, on its requirement or decision; everything else cites the ID. The same rule written out again elsewhere drifts.
- **Keep precision verbatim**: paths, IDs, dates, domain terms, conditions and thresholds. Cut the connective tissue around them, never the precision.
- **Rewrite superseded text in place.** No strikethrough, no "resolutions" layer stacked on top.
- **No implementation code** (imports, exact signatures, framework syntax), no git commands and no commit messages in the plan.
- **No secrets, personal data, raw data rows or customer names** in the plan, even in Technical details; summarize evidence and say where it lives.
- A sentence with more than one parenthetical, a chain of more than two semicolons, or an item specifying two outcomes fails: split it, or send the fork to Open questions.

## A short plan in the chat

The same order, smaller: the opening block, a tiny map, the story, the acceptance criteria with their checks, the steps, any decision the builder must honor, and a short Technical details section with the files and the verification command. No frontmatter and no file unless the user asks for one.

## Status

`status` in the frontmatter is `draft` while you write, `needs-input` while a blocking question is open, and `approved` only after a reviewer from another model family approved this version through `plan.py verdict`, with the contract the user confirmed unchanged. It tells whoever builds the plan next whether this exact version was approved; the full rule, including how a builder checks it and what counts for a plan in the chat, is "What counts as approved" in [SKILL.md](../SKILL.md).
