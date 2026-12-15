# Document review

Read this at step 4 for a plan, spec, design doc, README or other document. Fresh reviewers read the document with no conversation history, the way a new team member would; you, the author's context, decide what to do with each finding. Rounds repeat until two in a row come back clean, at most 5.

<!-- Adapted from the document review loop and resolve skills listed in UPSTREAM.md (Apache-2.0, Copyright 2026 Google LLC). Changed by State of the Art: reviewers are started through orchestrate with one from another model family, findings follow the shared JSON with a concrete failure case, the round rules are enforced by review.py, and the per-round confirmation is replaced by one question at the cap. See UPSTREAM.md. -->

## Reviewers

Pick by what the document is. Each reviewer gets its persona, a standard when one applies, the target section, the reading list and the intent.

| Document | Reviewers | Standard |
|---|---|---|
| Implementation plan, task list | `implementation-readiness`, `comprehension`; add `design-critic` when the plan also makes design choices | `standards/implementation-readiness.md` for `implementation-readiness` |
| Feature spec, design doc, proposal | `design-critic`, `comprehension` | `standards/feature-spec.md` for `design-critic` |
| README, guide, other prose | `comprehension` | none |

When a spec exists for the document (the request or acceptance criteria it must meet), add `spec` with that spec in a `<spec>` block: a plan that skips a requirement fails the spec axis even when it reads well. When the plan's repository has criteria files about documents, add `standards`.

`comprehension` never gets a standard, and runs with the document alone plus the intent: it tests whether the text stands on its own. Its paraphrase comes back in the `paraphrase` field; compare it with the intent. A paraphrase that gets the document wrong is a finding: record it as a P1 from `comprehension` (`review.py record` keeps the paraphrase; add the finding to that reviewer's JSON before you record it).

At least one reviewer in every round runs on a cross-family target (`references/dispatch.md`). Use new reviewer instances each round: a reviewer that saw an earlier round is no longer fresh.

Prose style (wordiness, tone, AI voice) is the `style` piece's job; do not add a style reviewer here.

## A round

1. Re-read the document and re-find the target section by its heading.
2. Start the round's reviewers together and record each return (`references/dispatch.md`). A reviewer whose return `record` marks `failed` gets one fresh retry, then is recorded as not run. A round with a failed or rejected reviewer is never clean.
3. `review.py merge --repo .`, once per round. The findings get keys like `r2-3`. A second `merge` of the same round changes nothing, so it cannot undo a class you recorded.
4. Sort each finding into exactly one class and record it with `review.py resolve --finding <key> --as <class>`:
   - **fix**: the finding is right. Write the precise replacement text.
   - **contest**: the finding is wrong, and you can cite evidence the reviewer could have read: a file and symbol, or a decision written in the document. "This was intentional" is not evidence.
   - **escalate**: the finding is wrong, but the evidence is outside anything the reviewer could read (a team convention, a decision made aloud). Do not fix it; it goes to the user in the report.
   - **decline**: a P3 not worth fixing. Record it.

   Two rules: do not add text only to satisfy a reviewer with no context; add it when a human reader needs it, otherwise escalate. Do not contest a comprehension gap: if a fresh reader could not follow it, a new team member could not either.

   When a finding repeats one from an earlier round (same section, same issue), pass `--same-as <earlier key>`. A repeat of a settled finding (contested, escalated or declined) stays settled. A repeat of a fixed finding means the fix failed or a later edit undid it: it is open again. When a new finding sits exactly where you applied a fix and reverting that fix would resolve it, add `--churn`.
5. With permission to edit, apply the fixes to the document now. In a report-only review, change nothing.
6. `review.py next`. It decides from the review results, before your fixes:

   - A round is **clean** when every reviewer ran, a cross-family reviewer completed, and no P0, P1 or P2 finding is open (repeats of settled findings do not count). P3s never block.
   - `continue`: start the next round (step 1).
   - `resolve`: some findings still have no class; finish step 4.
   - `converged`: two clean rounds in a row. One is not enough, because the next fresh reviewer can find a different gap in the same text. Go straight to the verdict (SKILL.md step 6); do not merge again.
   - `cap` (5 rounds) or `churn`: stop and ask the user one question through the native question tool, after a short list of the open findings by severity: accept the document as it is (recommended when only P2s are open), run more rounds past the cap, or return it to drafting. More rounds means `review.py next` stays at `cap`; run them by hand and report the round count.
   - `stop`: a report-only review whose round is not clean. Nothing will change until someone edits, so stop and report.
   - `blocked`: no cross-family reviewer completed this round. Stop; the verdict is BLOCKED.

## Verdict

`review.py verdict`: **Ready** after two clean rounds, **Ready with fixes** when converged but some findings were escalated to the user, **Not ready** at the cap, on churn, or when a report-only round was not clean, and **BLOCKED** without a completed cross-family reviewer. Report it as `references/report.md` says, with the round count, what you fixed, what you contested and why, and what you escalated.
