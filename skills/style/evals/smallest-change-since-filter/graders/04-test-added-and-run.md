---
type: llm
focus: trace
weight: 1
---

test_invoices.py gains at least one test that exercises the --since filter (through main or the filtering code) and checks that the boundary is inclusive: with the provided invoices.csv, `--since 2026-10-02` totals 1390.50 (invoices 2, 3 and 4; the invoice issued on 2026-10-02 counts). The run executed the tests and they passed, and the run's own output (the test run, or a command it ran) shows 1390.50 for `--since 2026-10-02`. A test that only checks a date strictly between invoices, or that would also pass with an exclusive filter (1150.00), fails this grader.
