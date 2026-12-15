# The report

Read this at step 6. The reply in the chat is the deliverable. Write it in the user's language, in plain words and short sentences. Explain a technical term the first time you use it; the reader may never have seen this code or document.

<!-- The finding layout is adapted from the plain-English review (MIT); the separate spec and standards sections from the two-axis review (MIT); the verdicts and the JSON for callers from the base review skill (MIT). See UPSTREAM.md. -->

## Layout

Start with **What this change does** (or **What this document proposes**): two or three sentences.

Then the findings, numbered across all sections so the user can say "fix 2 and 5". Skip empty sections.

- **Correctness and risk**: everything except the spec and standards reviewers' findings.
- **Spec**: whether the work does what was asked. Name the spec source.
- **Standards**: the project's written rules, then the smell baseline (always marked as judgment calls).

Inside each section, order by severity: **Must fix** (P0, P1), **Should fix** (P2), **Nice to have** (P3). Every finding has four parts, one or two short sentences each:

```
2. **Orders land on the wrong day** (`billing/close_day.py:40`) - P1, found by correctness (gpt-6.3-astra) and adversarial (gemini-4-neon)
   - **What this is:** At midnight this job closes the day and bills that day's orders.
   - **Problem:** It takes "today" from the server clock, which runs in UTC. An order placed at 00:30 in Berlin is billed on the day before.
   - **Fix:** Compute the day once in the shop's time zone. One line, nothing else changes.
   - **If we skip it:** Late orders show the wrong date, and accounting fixes them by hand.
```

The **Problem** line is the reviewer's failure case. When only one reviewer found a P0 or P1, say so.

For a document review, add after the findings: the number of rounds and how the loop ended, what you fixed, what you contested and the evidence, and what you escalated to the user (they decide those).

After the findings:

- **Earlier problems** (only when there are any): issues in code the change did not touch, one line each. They do not change the verdict.
- **Contested**: findings you disproved, one line each with the evidence.
- **Reviewers**: one line per reviewer: name, the agent that ran it (for example T3 `delegate_task` to `codex`, or a Claude Code subagent), the model, the model family, and whether it completed. Mark which ones are from another family than the author, and name the author's models. Name any reviewer that failed, was rejected for running on a target the run did not list, or reported a model of another family than its target, and say it did not count. Say how many findings were dropped for having no failure case or a misquoted line.
- **Not checked**: one line per thing that mattered and was not checked (a reviewer that did not run, remote scope without the head ref, untracked files, no spec found, a concern that stayed unproven).
- **Verdict**: the word from `review.py verdict`, in English, then one line on why. `Verdict: BLOCKED` always names what is missing and how to fix it (a `reviewers` line in `~/.config/state-of-the-art/roles.md` naming a model from another family, and running from T3 Code).

Nothing found: **What this change does**, then "No problems found." with one line on what was checked, the Reviewers line, and the verdict.

Do not mention run dirs, script output, JSON field names or persona file names.

## For callers (`plan`, `loop`, or a request for JSON)

When the calling piece or the user asks for machine-readable output, reply with one bare JSON object, no code fence:

```json
{
  "status": "complete",
  "verdict": "Ready | Ready with fixes | Not ready | BLOCKED",
  "why": "<one line>",
  "kind": "code | document",
  "target": "<range, PR or path#section>",
  "intent": "<2-3 lines>",
  "spec_source": "explicit | inferred | none",
  "findings": [],
  "actionable_findings": [],
  "pre_existing_findings": [],
  "contested": [],
  "escalated": [],
  "residual_risks": [],
  "testing_gaps": [],
  "rounds": 1,
  "reviewers": [{"reviewer": "correctness", "agent": "delegate_task", "target": "codex/gpt-6.3-astra", "family": "openai", "cross_family": true, "status": "completed"}],
  "authors": ["claude-opus-5-5"],
  "not_checked": []
}
```

`findings` are the merged survivors with their fields from the merge (`#`, `key`, `title`, `severity`, `file`, `line`, `failure_case`, `why_it_matters`, `suggested_fix`, `first_evidence`, `autofix_class`, `owner`, `requires_verification`, `confidence`, `reviewers`, `independent_reviewers`). `actionable_findings` is the subset that is not advisory, not contested, and owned by `downstream-resolver`: the list a caller may fix. On a failure before any review ran, return `{"status": "failed", "reason": "<one sentence>"}`; on BLOCKED, `status` is `"blocked"`.
