# Playback before writing

Read this at step 7. The playback is the user's last cheap chance to correct the scope before the plan is written. It is not a preview of the plan: the plan is written from the confirmed playback.

## Two stages

**Stage 1, for you only.** Sort everything into three buckets:

- **Stated**: what the user said directly (the request, earlier conversation, answers, the approach they picked). Settled decisions go here with their provenance.
- **Inferred**: what you assumed to fill gaps: boundaries they never named, success criteria extrapolated from intent, technical assumptions nobody probed. This is where their corrections matter most.
- **Out of scope**: what you deliberately left out: adjacent work, refactors, nice-to-haves.

Do not paste the buckets into the chat.

**Stage 2, what the user sees.** Write it in your own words, the way a colleague plays a discussion back before writing it up ("So the real problem is X. We're building Y, leaving Z for later, and I'm assuming W. Right?"). Show what you understood and assumed, not a replay of their answers. Start with it directly, with no process narration above it. In this order:

- **The problem**: 1 or 2 sentences. Who has it, what it costs them now, and what is true once it is solved. The goal behind the request, not the feature restated. When they never said why, say what you inferred.
- **What we're building**: 1 to 3 sentences on the shape, in plain words: what the thing is and how it holds together, not the requested features listed back.
- **Carried over**: one line per decision settled before this conversation (an earlier session, a brief passed in): `Carried over: <decision> over <rejected alternative>, because <reason>.` Statements, never questions.
- **Call-outs**: flat bullets for what the user has not seen stated this way: bets you made without asking, deferrals they did not make, consequences of combining their answers. One sentence each, as you would say it aloud.

Leave out anything they cannot judge without reading code (file paths, names, data shapes), mechanical choices with no real alternative, and anything the prose already says. A bigger scope means naming the decisions at a higher level, not adding lines. On broad work, zero call-outs usually means you filtered out real consequences as "already implied": look again.

Resolve any question that cannot be defaulted before the playback; never show the playback with open questions beside it.

End with a line saying what happens next: "If this is right, I'll write the plan from it. Or tell me what to change; even something I got right earlier is fair game." Then ask for the confirmation through the question tool, with real options and room to write:

- **Right, write the plan** (recommended)
- **Keep discussing first**

The question says that any correction goes in the tool's own free-text answer, so the options never steer feedback toward the parts they list. A correction is a revision (below). Without a question tool, end the playback with that line in the chat and wait.

Example, for a notification-mute feature:

```
The problem: the support team gets paged at 3 AM by noisy channels they can't act on until morning, and today the only fix is deleting the rule.

What we're building: a per-channel mute on notification rules, with a 24-hour preset. The mute lives on the rule and survives edits to it.

Call-outs:
- A mute also silences @mentions routed through that rule; I'm assuming that's wanted.
- Muting by presence and quiet-hours schedules are left for later.
- Deleting a rule silently loses its mute; I'm assuming no warning is needed.

If this is right, I'll write the plan from it. Or tell me what to change.
```

## When the user already confirmed

When the request itself settles every decision, confirms the scope and asks for the plan to be written ("it's all decided, I confirm the scope, write the plan"), that is the confirmation. Do not ask it again: say in one line that you are writing the plan from what they confirmed, and record your call-outs in the plan as decisions marked `(assumed)`, where the approval round shows them.

## Revise, then confirm again

A revision is not a confirmation. After any change, even a small one, fold it in, show the revised playback and wait for an explicit yes before writing.

If the same item is revised twice (the same underlying decision, however it was reworded or moved), ask through the question tool: **Write the plan with this** (recommended) / **Keep discussing first**. Revisions to different items carry on without limit.

## Wrong skill

If the reply shows the user wants something else ("this is too small, just do it", "I want to think about this differently"), stop, say what you think they want instead, and offer it. Do not argue.

## Where the buckets go in the plan

- What we're building: the plain opening block.
- The problem as confirmed: Goal.
- Stated: Requirements, and Acceptance criteria where checkable.
- Inferred: Decisions, marked `(assumed)` unless the user confirmed them.
- Out of scope: Out of scope.
- Success signals from either bucket: Acceptance criteria.
- Call-outs: confirmed bets become Decisions; deferrals go to Out of scope.

The plan carries no section called playback or synthesis, and no note about when things were captured.

## When nobody can answer

In a run with no user present, do not wait: write the plan from the stage 1 draft, mark every inferred item `(assumed)`, and leave `status: draft`.
