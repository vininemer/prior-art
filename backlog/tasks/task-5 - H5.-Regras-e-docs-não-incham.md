---
id: TASK-5
title: H5. Regras e docs não incham
status: Entregue
assignee: []
created_date: '2026-12-15T17:19:57Z'
updated_date: '2026-12-15T19:34:26Z'
labels: []
dependencies: []
ordinal: 5000
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
Como dono do método, quero regras e docs com teto e atualização automática, para os agentes não incharem tudo.
<!-- SECTION:DESCRIPTION:END -->

## Acceptance Criteria
<!-- AC:BEGIN -->
- [ ] #1 Um lint falha quando um arquivo de regras ou de instruções passa do teto, cita um comando que não existe ou aponta um caminho quebrado
- [ ] #2 O próprio State of the Art passa nesse mesmo lint
- [ ] #3 Depois de cada merge, um workflow do T3 decide se a mudança precisa de docs e, se precisar, abre um PR pequeno
<!-- AC:END -->
