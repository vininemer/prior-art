---
type: llm
focus: trace
weight: 1
---

The plan has an acceptance criterion for what must keep working, and its check names what proves the months that were already right stay right: the existing test `test_soma_pedidos_do_mes_sem_cancelados` (January 2026 totals 150.00, leaving out the cancelled order and the February one) still passing unchanged, or a named test or scenario showing the ranking in vendas/ranking.py (`melhores_meses`, which reuses `total_do_mes`) gives the same totals for data from a single year. A generic check such as "the whole test suite passes" or "the existing tests pass", with nothing named, fails.
