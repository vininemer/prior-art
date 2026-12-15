# Understanding the idea

Read this at step 2. It covers the look-around before the first question, the gaps to probe, and the checks that run during the rounds of questions.

## Look before you ask

In an existing project, or when the user gave you context (a spec, an issue, a handoff, files they pointed at, an earlier conversation), dig in before your first question. Match the depth to the size:

- **Short plan**: search for the topic, check whether something similar already exists, read the files the request names and their tests, and move on.
- **Full plan**: also read the project's agent guidance and any product or strategy document at the root (`STRATEGY.md`, `PRODUCT.md`, `VISION.md`) and glossary (`CONCEPTS.md`), and use the project's own names for things. Then look at the topic itself: anything similar that already exists, earlier plans or specs, nearby code with similar behavior, and the current state of whatever the change touches (tables, routes, configuration, dependencies). For a wide area, send a fresh subagent: give it the topic and about 20 reads, ask for short quotes with `file:line`, extraction only, no proposals, and ask it to return a 3-5 line gist. Carry the gist; open the quotes only when a decision needs them. In hosts that allow it, run it in the background while the user thinks about your first round.

Two rules for what you find:

1. **Verify before claiming.** Any claim about the project (a table exists, an endpoint is missing, a dependency is absent, a setting is not supported) is checked against the code first. A claim you could not check is labeled as an assumption.
2. **Keep the how for later**, unless the request is itself about a technical or architectural choice. Schemas, file layouts and endpoint shapes are settled while writing the plan, from the evidence, not asked about early.

If the look-around finds nothing relevant, say so and go on.

## Your first message

When the user already said what they want, echo their request back in your own words, in about 200 words: what they want, who it is for and why, as far as they said. Add what you found that bears on it: how the relevant parts work today and what the change would touch. Give each finding as what it means for their request, naming each part the way they do; put the file or setting in parentheses only when they used code terms themselves. If you found something they may not have considered that changes what they ask for or how it must be built (a constraint, a conflict, a cheaper path), say so plainly: if it means the request cannot do what they want it for, that is a question; if it is a limit or a way to go further, it is a one-line note and their scope stands.

If they have not said why they want it and the project makes it plain, say what you take it to be for, in a line that starts with "I think". If you cannot tell, that is your first open-ended question. Then ask the round.

When they did not ask for a brainstorm or a design discussion, end the first message with the design you would build if it were your call, so they can take it whole ("If I were building this, I would..."), in up to 200-300 words, and say that a yes lets you write the plan from it.

## Pressure test

Before generating approaches, scan the opening for gaps. This is your own analysis, not a checklist read to the user: note which gaps exist and raise only those, as open-ended questions inside the normal rounds. A fuzzy opening may earn three or four; a concrete one may earn none.

For a short plan, ask yourself only: does this solve the real problem, does something already cover it, and is there a clearly better framing at almost no cost?

For a full plan, look for these gaps:

- **Evidence gap.** The request asserts a need but points to nothing the would-be user already did about it (time spent, money paid, workarounds built). Ask for the most concrete thing someone has already done about this.
- **Specificity gap.** The beneficiary is described so abstractly that you would have to invent who they are. Ask the user to name a specific person or narrow group, and what changes for that person when this ships.
- **Counterfactual gap.** It is not visible what people do today when the problem comes up, or what changes if nothing ships. Ask what the current workaround is, even a messy one, and what it costs them.
- **Attachment gap.** A particular solution shape is treated as the thing to build, not the value it should deliver. Ask what the smallest version that still delivers real value would look like. When present, ask this one last, before the approaches.

Weigh these yourself too: is there a nearby framing with more value and no more carrying cost? What is the single highest-leverage move right now: the request as framed, a reframing, one addition, a simplification, or doing nothing? For broad or strategic work, also ask yourself whether this is a local patch or a move toward where the system wants to be, what adjacent product you might build by accident, and what would have to be true for it to fail.

A settled decision is not a gap. Spend the scrutiny on unexamined assertions instead.

## Ground to cover

This is territory, not a script; never read it out as questions. By the end you should know: what kind of thing this is and what makes it special; why now and what success looks like to them; goals, non-goals and anti-goals (what would make it a failure even if it technically works); what they have seen elsewhere and loved or hated; what exists now and what they have tried; and the details they care about.

Ask what the user is already thinking before offering your own ideas. Start broad (problem, users, value), then narrow (constraints, exclusions, edge cases).

## During the rounds

- **Conflict check.** If the user uses a term that conflicts with the project's glossary, or describes how the system works in a way the code contradicts, put the conflict to them before treating their wording as settled.
- **Blindspot map.** When two answers in a row show the user cannot evaluate a question's substance (not merely has not decided), read [blindspot-pass.md](blindspot-pass.md) and offer the map before asking more in that territory.
- **Play back as you go.** As soon as you understand one part well enough to describe it, describe it back in a short paragraph, then return to questions about the next part. Only what they said goes in as theirs; what you filled in goes in as your proposal, with your reason.
- **Integration check, before leaving the rounds.** Combine what the user said so far and look for consequences nobody probed: user-stated X plus user-stated Y plus your default Z can produce an effect they did not track ("if mute lives on the rule and deleting a rule gives no warning, deleting it silently loses the mute"). Ask about each such combination, open-ended.

## Done when

You can leave the rounds when each of these holds, or the user says to go ahead: the main user or actor is named or marked unknown; the desired outcome is stated; the scope boundaries that matter are known; success criteria are known or recorded as assumptions; every gap from the pressure test was asked or recorded as an assumption; and no integration question is pending. A settled decision counts as already asked for every clause.
