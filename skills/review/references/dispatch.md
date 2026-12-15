# Starting reviewers

Read this before you start the first reviewer. Every reviewer, code or document, is started the same way.

<!-- The collection and failure rules are adapted from the base review skill (MIT) and the failed-reviewer rule from the document review loop (Apache-2.0, Copyright 2026 Google LLC; changed by State of the Art); the cross-family routing is new. See UPSTREAM.md. -->

## Who runs where

`review.py start` printed the reviewer targets: the `reviewers` role from `roles.md` and, when you passed `--host-model`, your own model as `native/<model>`. Each comes with its model family and `cross_family: true` when that family differs from every author. These are the only targets this run may use: `review.py record` rejects any other one. Sending work to a model is the `orchestrate` piece's job; follow its rules. In short:

- **In T3 Code** (the `delegate_task` tool exists): call `orchestrator_capabilities` once in this thread before the first `delegate_task`. Send each reviewer with `delegate_task`, target set to the `<providerInstance>/<model>` from the role and any `option=value` from the role in `target.options`. A delegated task starts in a fresh thread, so it has no conversation history.
- **On your own model** (`native/<model>`), you may use your native subagent tool instead, with a generic subagent, never a named specialist whose own prompt would replace yours. It counts as another family only when the change's authors are all of other families.
- **Outside T3**, only the native subagent tool exists. It runs your own provider's models, so its reviewers are fresh but of your family. Send every reviewer there and record it on `native/<model>`: the findings still count, but when your family is also the author's, the verdict is BLOCKED, and the report tells the user to run the review from T3 Code with a `reviewers` role.

**Fresh means no history.** A reviewer must start with nothing but its prompt. Some native tools copy the conversation by default, so set the option that turns this off on every reviewer:

- Codex `spawn_agent`: pass `fork_turns: "none"` (its default, `all`, copies the whole conversation). On the older version of the tool, leave `fork_context` off.
- Claude Code `Agent`: use a generic agent type such as `general-purpose`, never `fork`, which inherits the conversation.
- Any other tool: find its option for a child without the parent's history and set it.

When the tool cannot start a child without the conversation, that child is not a fresh reviewer. Do not use it as one: record that reviewer as not run with the reason, and say so in the report.

**Never swap models.** When the model a target names is unavailable (refused, not offered by `orchestrator_capabilities`, auth or quota error), do not send that reviewer to another model, and never pass the rejected target again. This is `orchestrate`'s rule: stop and ask, never swap on your own.

- Record the reviewer that could not start: `review.py record --reviewer <name> --target <p>/<m> --not-run "<reason>"`. Reviewers already running may finish; start no new one until the user answers.
- Ask through the native question tool, recommended option first: in T3, set up `roles.md` again (recommended when an instance id or model name changed), edit the `reviewers` line themselves, or name a model to use for this run; outside T3, run this review from T3 Code (recommended). With an answer naming a model, start again with `review.py start ... --reviewers "<provider>/<model>"`, which makes that model a listed target.
- With no one to answer (a headless run, or the user declines), go on with the targets that still work, and never move the lost reviewer to one of them. If no reviewer from another family completes, the verdict is BLOCKED.

## Which reviewer goes to which target

Assign the highest-stakes reviewers to cross-family targets first: for code, `correctness`, then `adversarial`, then `security`; for documents, `implementation-readiness` or `design-critic`, then `comprehension`. Spread the rest over the listed targets in order. Every cross-family target in the role gets at least one reviewer. Keep a list of reviewer, target and family; the report needs it.

## The prompt

Each reviewer gets the template in `references/subagent-template.md` with its slots filled. Pass absolute paths and let the reviewer read them: its persona (`references/personas/<name>.md`), the template, `references/findings-schema.json`, and for code `references/diff-scope.md`; for a document, the standard (`references/standards/<name>.md`) and the reading list. Add this sentence exactly: "Give each file you read its own tool call. A read counts only when the whole file came back; when a read comes back shortened, read the missing lines in smaller ranges before you act on that file."

A reviewer on another provider may run on another machine or without file access. When `orchestrator_capabilities` or the target's reply shows it cannot read the paths, inline the files' contents instead. Stage a large diff once into the run dir and pass its path, or inline it when the reviewer cannot read files.

Tell every reviewer that it is read-only and must return the JSON object only.

## Collecting

- Start all selected reviewers of a round together, as one batch, and collect them in this turn. Wait with the host's blocking wait, as long as it allows, up to 20 minutes per reviewer. Never poll with sleeps or status loops, and never end the turn to wait.
- When the host refuses a launch for capacity, queue it and start it when a slot frees. Capacity is not failure.
- Save each return as it arrives: `review.py record --reviewer <name> --target <p>/<m> --stdin` with the reply on stdin (or `--file`). `record` checks the whole return against the schema before it counts the reviewer as completed.
- A reviewer that times out, errors, or whose return `record` marks `failed` (not JSON, or any finding off the schema, such as a confidence outside 0, 25, 50, 75, 100) did not review. Start a fresh reviewer on the same target once, with the same prompt, and record its return under the same name. If that fails too, record it with `--not-run "<reason>"`. Never count it as a reviewer with zero findings, and never fix its JSON yourself.
- When `record` says `rejected`, the target is not one this run listed; that reviewer does not count. When it says `identity: mismatch`, the reviewer reports a model of another family than its target, so it does not count as another family. Find out which model ran before you trust it, and say so in the report.
- Release finished agents when the host lets you. Do not message a finished reviewer.
