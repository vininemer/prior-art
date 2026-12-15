# Capturing the lesson (step 8)

The goal: the lesson of one solved problem, held in the cheapest form that stops the repeat, checked against the code as it is now, and easy for the next agent to find. One lesson per run. When nothing qualifies, write nothing and say why.

This is about the user's project. Lessons about State of the Art itself (its skills, rules, roles) belong to the `learn` piece.

## Does it qualify?

Only a problem that is solved and verified. Then apply this test:

> Without a record of this lesson, would someone working from the current code still be likely to repeat the mistake or redo substantial investigation?

A lesson earns a durable form only when it holds reasoning that is not readily recoverable from the current code, tests, checks, coding standards, comments or documentation, and losing it would plausibly cause the mistake again, real risk, or a long rediscovery. Effort, completion and diff size do not make a lesson. If the test fails, record `loop.py lesson --none "<why>"` and move on.

An existing lesson in Engram that became wrong or incomplete qualifies: correct it instead of saving a second one.

## Choosing the form

Try these in order and take the first that holds. Do not ask the user first: the commit or pull request that carries it is its review.

1. **One owner and one way.** The mistake was possible because two ways to do the same thing exist. Merging them changes product code, which this step never does: report it in the reply as work for whoever owns that code (`--form report`).
2. **A check.** A type, lint rule or test can detect the defect, it runs where the project already runs its checks, and its failure tells the reader what to fix. Write only an added test, or a lint rule added or tightened in lint tooling the project already runs. Report it instead of writing it when it needs product code changed, a new tool, a new dependency, or a new rule-writing setup. Keep a check only after you have seen it pass on the current code, run the way the project runs it, and fail on the defect's shape in a throwaway copy of the project. The working tree never holds the defect, not even briefly. A regression test written for a bug fix in step 5 already is this form: do not write a second one.
3. **A standard.** The defect is one an author must avoid while writing and a reviewer can see in a diff, no check can hold it, and it already showed up in a review finding, a fix commit or a cleanup. Add one condition to the `CODING_STANDARDS.md` (or the project's equivalent) nearest the affected code, in that file's style. If no such file exists, do not create one; use a memory.
4. **A memory** in Engram, for a fact or reasoning that code, tests, types and standards cannot carry. One that holds only for this repository is saved with `mem_save` and `scope: project` (Engram ties it to the repository); one that holds in every repository gets `scope: personal`. Before saving, look for one on the same problem with two searches: `mem_search` as usual (this repository) and `mem_search` with `scope: personal` and `all_projects: true` (every repository; without `all_projects`, Engram searches only this one). Correct a match with `mem_update` instead of saving a second one, passing as `expected_project` the project the search shows on that memory (a memory for every repository still belongs to the one it was saved in). A lesson that turned out wrong is deleted from the command line, `engram delete <id> --hard` (the agents' Engram tools cannot delete; without `--hard` it is only hidden). Record it with `loop.py lesson --captured engram:<id> --form memory`.

If a check or standard already states the lesson, save nothing and say which file holds it. After writing a check or standard, save a memory only for what would still be lost (measured facts, rejected alternatives), and have it cite the check or standard. A log field, metric or assertion in product code stays a proposal in the reply.

## Timing

- A check (form 2) changes what the project's check runs: write it before the last `loop.py check --run` and review, so they cover it.
- A memory lives in Engram, outside the code, so it never makes the review or check stale and can be saved last.
- When there is no room to write it well (the delivery is ready, the lesson needs more evidence), record `loop.py lesson --pending "<the lesson in one sentence>"` and put it in the reply. A pending lesson never delays a delivery.

## Before you finish

- Before stating how code behaves in a memory (values, defaults, limits), read the line that defines it in the current code. Soften or attribute what you cannot verify.
- Without Engram (no `mem_save` tool and no `engram` command), record `loop.py lesson --pending "<the lesson in one sentence>"` and say in the reply that Engram is missing.
