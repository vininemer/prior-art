# Code review

Read this at step 4 for a code review. It picks the depth, the reviewers, and how their findings become the report.

<!-- Adapted from the base review skill's depth, persona-catalog and reviewer-selection references (MIT), with the two review axes (spec and standards) of the two-axis review (MIT). See UPSTREAM.md. -->

## Depth

**Full** when any of these hold; otherwise **small**:

- the user asked for a deep, thorough or full review;
- about 200 or more changed lines of executable, non-test code;
- the change touches authentication or permissions, money, data migrations or schema, a public API other code or users depend on, secrets, or a check that guards something else (CI, a deploy step, a test harness that could pass while production fails);
- a credible failure has material consequences: unauthorized access, data loss or corruption, financial loss, an irreversible external effect, or a service outage. Name that scenario in the report; size, keywords or vague worry alone do not count.

A depth may only move toward full as you learn more, never back.

## Reviewers

**Small:** `correctness` with the adversarial lens added to its prompt ("also try to break it: violated assumptions, bad combinations, abuse through normal use"), on a cross-family target. Add `spec` when a spec exists, and `standards` when criteria files govern the change. You also do the host read (below).

**Full:** start from the small roster, run `adversarial` as its own reviewer, and add each conditional reviewer whose surface the diff really touches. Judge from the diff, not from file names.

| Reviewer | Run it when the diff touches |
|---|---|
| `correctness` | always |
| `spec` | a spec exists (`references/scope.md`) |
| `standards` | criteria files govern a changed file; on full, also with none, for the smell baseline |
| `adversarial` | full depth, or the user asked for an adversarial review |
| `security` | auth, permissions, feature gates, public endpoints, user input, secrets, crypto |
| `testing` | tests or test infrastructure, or behavior changed (new branches, state changes, error paths) with no test work |
| `reliability` | error handling, retries, timeouts, background jobs, health checks |
| `performance` | query shape, loops over large data, batching, caching with real resource cost |
| `api-contract` | routes, request or response shapes, published events or schemas, a public package signature with outside callers |
| `data-migration` | migration files, schema dumps, backfills (not model or query changes alone) |
| `maintainability` | a large refactor, new abstractions, moved files, or 200+ executable changed lines |
| `frontend-races` | browser UI code with async updates, timers, listeners or lifecycle cleanup |
| `agent-native` | an agent tool surface (MCP tools, tool definitions, system-prompt construction), or a new capability in a product that already has one |
| `previous-comments` | a PR that already has review comments |

Tell the user the team before you start it: each reviewer, why a conditional one was added (the real concern, in one line), and the model and family it runs on.

The `spec` and `standards` reviewers are the two axes: whether the code does what was asked, and whether it follows the project's written rules. A change can pass one and fail the other, so the report keeps them apart.

## Host read

While the reviewers run, read the diff yourself for the obvious: unsafe data or SQL, injection, broken control flow, a missing `await`, swapped arguments, an off-by-one, a new enum value with an unchanged switch, a null the diff makes reachable. Quote the line and write the failure case for each. If you find a P0 or P1, tell the user now, marked as preliminary. Record your read as reviewer `host` on your own model: `review.py record --reviewer host --target native/<your model> --file <json>`. The merge caps it at confidence 50, so it reaches the report only when a fresh reviewer finds the same thing, or when it is a P0. Never show it to a reviewer.

## Merge and check

After every reviewer is recorded, run `review.py merge --repo .` (without `--repo` in remote scope). Read its output:

- `findings`: survivors, numbered, with the reviewers that found each and whether another family agreed (`independent_reviewers`).
- `suppressed_findings`: below the bar (confidence under 75 and not P0). They do not go in the findings list; mention a P1 or P2 among them under "Not checked" only when its concern is real and unproven.
- `pre_existing_findings`: problems in code the change did not touch or make newly relevant. Report them in their own short section; they never change the verdict.
- `dropped_findings`, `quotes_not_found`, `malformed_returns`: count them in the report's coverage line.
- `coverage.cross_family_completed`: false means the verdict will be BLOCKED.

Then check each survivor yourself (step 5 of SKILL.md). Apply the review policy's severity rules, exclusions and caps. When two reviewers disagree about the fix class or owner, the merge keeps the more cautious one; when one of them says the finding needs action, it stays actionable, at the higher severity. A finding that asks to loosen a check the change added is `manual`, and a person decides.

Findings from `spec` go in the Spec section of the report and findings from `standards` in the Standards section; everything else is Correctness and risk. Do not rerank across sections.

## Verdict

Record each finding your own check disproved: `review.py resolve --finding <key> --as contest --note "<the evidence>"`. Then `review.py verdict` gives **Not ready** for any actionable P0 or P1, **Ready with fixes** when only P2 or P3 remain, **Ready** with no actionable findings, and **BLOCKED** when no reviewer of another family completed. Contested findings do not count; list them in the report with the evidence. The verdict it prints is the verdict you report.
