# The contract: story and acceptance criteria

Read this at steps 3 and 4. The contract is the only part of the plan the user reads and confirms: what to build and why, and how anyone can tell it is done. The plan behind it (how to build it, the checks, the steps) belongs to the AI and to the reviewer from another family. Borrowed from Writ's contract ("You decide what and why. The model decides how."), with the plan's review moved from the user to a reviewer.

## Two stages

**Stage 1, for you only.** Sort everything into three buckets:

- **Stated**: what the user said directly (the request, earlier conversation, answers). Settled decisions go here with their provenance.
- **Inferred**: what you assumed to fill gaps: boundaries they never named, success signals extrapolated from intent. Each one that changes what gets built becomes a criterion the user sees; each one about how goes to the plan as a decision marked `(assumed)`.
- **Out of scope**: what you deliberately left out.

Do not paste the buckets into the chat.

**Stage 2, what the user sees.** Start with it directly, with no process narration above it:

- **The story**: one or two sentences, in the user's words where possible: who wants what, and why. "As <someone>, I want <outcome>, so that <reason>" when it reads naturally; a plain problem statement when it does not. A small bug is one line: what is wrong and what right looks like.
- **The acceptance criteria**: one line each, each an outcome someone can observe afterwards, never a step or a file. No checks here: how each is proved is yours to write in the plan. A small bug gets at most 3. Put the one that says what must keep working last.
- **Left out**: one line naming what you chose not to do, when it is something the user might expect.

The contract fits on one screen: the story's lines plus one line per criterion, at most 30 (`plan.py check` counts it). Bigger work is more than one story: propose the split ([sizing.md](sizing.md)).

Then ask through the question tool, with room to write:

- **Confirm** (recommended)
- **Change something**

Any correction goes in the tool's free-text answer. Without a question tool, end with one line asking for a yes or a correction, and wait.

Example, for a notification-mute feature:

```
Story: the support team gets paged at 3 AM by channels they cannot act on until morning; they want to mute a channel for a while without deleting its rule.

Criteria:
- A rule can be muted for 24 hours, and pages from it stop until then.
- The mute survives edits to the rule.
- @mentions routed through a muted rule are silenced too.
- Rules that are not muted page exactly as today.

Left out: quiet hours and muting by presence.
```

## When the user already confirmed

When the request itself states the story and the criteria and asks for the work ("here are the story and criteria, go"), that is the confirmation. Say in one line that you are building from what they confirmed and go on.

## Revise, then confirm again

A revision is not a confirmation. After any change, even a small one, show the revised contract and wait for an explicit yes. If the same item is revised twice, ask through the question tool: **Confirm with this** (recommended) / **Keep discussing first**.

## After the plan is written

`plan.py confirm <file>` records the contract the user confirmed. When writing the plan shows that a criterion cannot be met as confirmed, or that one is missing, do not change it quietly: show the user the change and confirm again. A change to a check, a step or a decision needs no new confirmation; it goes to the reviewer.

## Wrong skill

If the reply shows the user wants something else ("this is too small, just do it"), stop, say what you think they want instead, and offer it. Do not argue.

## When nobody can answer

In a run with no user present, do not wait: write the plan from the stage 1 draft, mark every inferred item `(assumed)`, leave the contract unconfirmed and `status: draft`, and say that the user still has to confirm the story and criteria.
