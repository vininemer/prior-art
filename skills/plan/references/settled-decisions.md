# Settled decisions

How to carry decisions the user already made, in this conversation or in a brief passed in, so the plan builds on them instead of reopening them.

## The settlement test

Classify each decision the conversation carries by whether it survived examination, not by how confident the user sounded.

- **Settled**: a trade-off, alternative or risk was raised and the user chose with it in view. Record it with its provenance (below).
- **Directive**: the user stated a choice nobody examined ("build it with X"). Not settled. It gets exactly one challenge, during the look-around, research or pressure test, backed by evidence; the outcome lands in the plan as a decision. Later steps do not challenge it again.
- **Unlabeled**: anything only you inferred or proposed without the user engaging. Ordinary input; never labeled.

Contrast: the user rejected option A after seeing the trade-off, so it is settled (`user-directed`); the user said "sounds good" to a passing mention, so it is at most `user-approved`; you proposed X and the user never engaged, so it has no label.

**No self-settling.** Never label your own unexamined proposal, and never upgrade bare assent to `user-directed`.

## Provenance

- `user-directed`: the user chose against or between options shown to them ("no, do X").
- `user-approved`: you proposed with the trade-off shown, and the user agreed.

In the plan, a settled decision is a `D-n` entry ending with its provenance in parentheses, readable without the conversation:

`D-3 Reminders go out by WhatsApp only, because most clients ignore email. (user-directed, chosen over email plus WhatsApp)`

## Rules

- Never re-ask a settled decision. When playing back, it is part of what you describe, never a question or a call-out.
- Research builds on settled decisions and may contradict them only with evidence. Nothing found: proceed. Workable but worse: proceed as settled and add a one-line note to the decision. It cannot work (infeasible, wrong thing, destructive): stop and put the evidence to the user before writing the plan.
- A settled label never hides a real defect: a bug or an infeasibility inside a settled approach keeps its full weight.
- When you send research to a subagent or another model, pass settled decisions as scope, with the alternatives they rejected so nobody re-surveys them, plus this line: "If you find evidence a settled decision cannot work, report it; do not suppress it." Do not pass the arguments for the decision, and never show a reviewer which decisions are settled.
