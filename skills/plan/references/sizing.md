# Sizing and routing

Read this at step 1, before the first question. It decides how much ceremony the work gets and whether this skill is the right one at all. Ground the choice in the request and a few quick reads of what it names; do not send subagents yet.

## What do you actually know?

Before you reply, ask yourself what you know about what the user wants, and why.

- **Everything that matters is in the request** ("make the icon cornflower blue"). This is a quick, clear task, and the whole change fits in a message: show the one-line story and its criteria (at most 3), with the lines you would change, and ask for a yes. With the yes, make it, test-first where there is behavior to test. No plan file.
- **Something that matters is missing.** Start the conversation (steps 2 to 4), about what to build and why only.
- **The user already specified it** (a spec, an issue with acceptance criteria, a detailed request): turn it into the contract, ask only what is still open, and confirm it. Specs are often incomplete, so confirm before you build on one.

## The three sizes

- **Shown whole.** The change can be stated, made and verified in one pass, with no decision the user would weigh. Show the story and criteria, and say what changes, where, and how it is verified, in a few sentences; then ask for the yes. The yes approves exactly what you showed.
- **Short plan.** Bounded work with at most one decision the user would weigh and no risk surface. Show the contract in the chat and ask for the yes; the plan (the steps with their files and how each criterion is checked) stays yours and needs no reviewer. Save it to a file only when the user asks.
- **Full plan.** Everything else. Always full, whatever the size: authentication, permissions, payments, data migrations or anything that changes stored data, external contracts (public APIs, CLI flags, environment variables other systems read, CI configuration), work that will span sessions or be handed to another agent, and any request that asks for a plan, a plan file or a format.

When a quick read turns up a decision the user would weigh, a risk surface, or verification that takes several passes, move up a size before writing anything. When still unsure after those reads, take the bigger size.

## Route out instead

- **Not software.** The key question is whether the task builds, modifies or architects software, not whether it mentions software. A study plan about Rust is not software; a Rust library refactor is. A trip, a talk, a renovation, a hiring process or a business decision goes to [non-software.md](non-software.md), which replaces steps 2 to 9. When the domain is genuinely unclear, ask.
- **A verdict on a named outside option.** "Should we adopt Biome?", "X vs Y vs Z for this project, which one?": the user wants a decision on options that live outside the project. That is the `research` piece's job; offer it, and if the user accepts, run it and come back to planning with its decision. "Help me think through how to design Y" stays here.
- **A question, not a task.** A factual question, an error message to explain, or a one-step task gets a direct answer. Do not narrate that it is not a planning task; just answer.
- **A bug whose cause is not confirmed.** If neither the code nor the evidence confirms the cause, do not plan a fix for a guess. Plan the reproduction, a measurement or an investigation first; the fix becomes a later step or a later plan.

## One piece of work per plan

Before step 2, check whether the request holds more than one outcome that could be planned and delivered on its own: each has its own value to the user and its own way to be accepted, and could ship without the others. Shared users, one end-to-end outcome, or coverage across several named devices or providers do not justify a split by themselves.

When it does hold several:

1. Propose a breakdown in plain words, saying only what is known now: which parts depend on or enable others, and which can proceed on their own.
2. Ask which one this plan should cover. If the user already chose, carry that forward.
3. That one part is the only source of requirements, criteria and steps. The others appear in the plan only as context, under Out of scope, marked as the current understanding and not a committed roadmap.

Keep the work together when the outcomes cannot be useful or checked separately, or when splitting would force this plan to invent behavior they share.

## Tripwires (read the reference when one fires)

- **The user does not know the territory** ("I know nothing about X", "never touched the auth code", "I don't know what I should be asking"): read [blindspot-pass.md](blindspot-pass.md) now.
- **The request describes in everyday words something whose field has established names** that the request never uses: read [domain-vocabulary.md](domain-vocabulary.md) now. The lens goes in your first reply, before any question.
- **The result is something people will look at** (a screen, a page, a printout, command output, an API response): plan to show a text sketch, sample output or example request and response before asking about its shape. Match an existing reference in the project when there is one, and say which.

## Task list

For a full plan, show the run in the host's task list when it has one (`TaskCreate` in Claude Code, `update_plan` in Codex). Five tasks, named for what the user can hold you to: Check what already exists; Confirm the story and criteria; Pick the approach; Write the plan; Get the plan approved by a reviewer. Add a task for conditional work only once it starts (a research run, a review). When a task will not run, mark it skipped and say why; never mark it plainly done. Skip the list for the smaller sizes and when the host has none.
