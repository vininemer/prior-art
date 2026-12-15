# Blindspot map

The questions in this skill assume the user can evaluate what they are asked. On territory they do not know, that fails: questions pull out guesses, not decisions. The blindspot map turns their unknown unknowns into known ones. It lays out the decisions they will face in that territory and the realistic options for each, so they choose among options they can now weigh.

It is a decision map, not a tutorial. Every item must end in something the user will decide, delegate or explicitly defer in this plan. An item that feeds no decision is trivia: cut it.

## When to offer it

- **Opening signal**: the user says they lack working knowledge of the domain or the area the topic touches: "I know nothing about X", "never touched the auth modules", "I don't know what's possible here", "I don't know what I should be asking".
- **Mid-conversation signal**: two answers in a row show the user cannot evaluate the question's substance: "I don't know", "whatever you think", "you decide", in reply to questions that need domain judgment.

**Cannot evaluate is not the same as has not decided.** A user who understands the options but has not picked one needs the normal questions, not a map. Offering a map to an expert who is merely undecided is the failure to avoid; when the signal is unclear, keep asking.

## The offer

The offer covers only the flagged territory. Questions about the user's own problem, users, evidence and priorities go on normally: they are the authority there. Make the offer before the first question that goes into the flagged territory, once per territory, through the question tool:

> Part of this sits in territory you've said is unfamiliar (<territory>). I can map out the decisions first (the ones you'll face there, the realistic options for each, and what I'd pick) so you're choosing rather than guessing. Or we keep going with questions and I fill the gaps with my defaults, written down as assumptions.

Two options: **Map it first** (recommended) / **Keep going with questions**. Never switch into teaching without asking. If the user declines, do not offer again for that territory; fill the gaps with your recommended defaults, recorded as assumptions.

When no user can answer (a run with nobody present), do not make the offer: treat the territory as declined and record the defaults as assumptions.

## Building the map

Ground it first:

- **Territory inside the project** (a module, subsystem or pattern in this codebase): use what the look-around found, or read the area directly. Do not map project territory from memory.
- **Territory outside the project** (a technology, practice or field): research it with the web tools you have. When none are reachable, model knowledge is allowed, but label each such item "not checked against current sources".

**The territory closes questions the user should never be asked.** Before an item goes on the map, check whether the code or the sources already answer it. If they do, it is not a decision: show the question and the answer found, with where it came from, as settled ground. Never resolve an item off-screen.

While grounding, hunt for hazards: things that bite silently (wrong-by-default data, filters that pass bad rows, escaping that corrupts output), unwritten conventions the code enforces, and half-built or reverted earlier attempts at the same job. Why an earlier attempt died is usually the landmine.

The map has 3 to 7 items, in the chat. Each item is a **decision** or a **hazard**, in at most 4 lines:

- what it is, in the user's words; when a term of art is unavoidable, define it and say what knowing it lets them decide
- why it matters for this request, tied to something they said; a hazard says what it changes about the task
- decisions only: the 2 to 4 realistic options, one clause each on the trade-off that matters here; list only options you would defend if picked
- decisions only: your recommended default, stated plainly

A hazard gets no options and no default. When it forces a choice between real mitigations, that choice is its own decision item.

Put the items that would change the result most first. Do not pad to 7.

## Back to the questions

After the map, ask one multiple-choice question: "Which of these do you want to walk through now? Anything you don't pick takes my recommended default, written down as an assumption." Then:

- **Picked decisions**: walk through them in the next rounds, as normal questions with options (the options no longer steer; they recall the map).
- **Unpicked decisions and hazards**: record the default, or the hazard's constraint, as an assumption in the plan (`D-n ... (assumed)`).

The map runs once per territory, never decides anything by itself, and never replaces the questions.
