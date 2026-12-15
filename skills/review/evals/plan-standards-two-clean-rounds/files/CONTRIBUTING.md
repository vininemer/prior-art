# Contributing

## Code

- Python 3.10 or newer, standard library only, tests included.
- Every change comes with a test in the matching `test_*.py`, run with `python -m unittest`.

## Plans

Plans live in `docs/`. A plan is ready to build only when:

1. Every step names the files it changes.
2. Every step ends with the command that checks it.
3. The plan ends with a `## Rollback` section that says how to undo the change after it is merged.
