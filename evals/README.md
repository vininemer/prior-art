# Avaliação

Objetivo: medir se a skill melhora a pesquisa de prior art em relação ao **mesmo agente sem a skill**, nas mesmas perguntas.

## Protocolo

1. Preencha `questions.yaml` com 3 a 5 perguntas reais de projetos seus. Para cada uma, liste as soluções que você **já sabe** que existem (`known`). Elas servem de gabarito parcial de cobertura.
2. Rode cada pergunta duas vezes, em sessões novas, com o mesmo modelo e as mesmas ferramentas:
   - **baseline:** `Pesquise como sistemas existentes resolvem: <pergunta>. Não quero reinventar a roda.` (com a skill desativada);
   - **skill:** o mesmo pedido, com a skill ativa.
3. Para cada execução, anote em `results.md`:

| Métrica | Como medir |
|---|---|
| Tempo (min) | Relógio, ou `pa.py stats` na execução com skill |
| Cobertura | Quantos itens de `known` apareceram ÷ total de `known` |
| Achados novos úteis | Soluções relevantes fora de `known` (julgamento seu) |
| Afirmações sustentadas | Sorteie 10 afirmações do relatório e abra a fonte citada. Quantas a fonte realmente diz? |
| Fontes lidas por inteiro | `pa.py stats` com skill. No baseline, conte as páginas que o agente realmente abriu |
| Contra-evidência | O relatório traz riscos ou falhas reais das opções? (sim/não) |
| Decisão útil | Você agiria com base na recomendação? (1 a 5) |

4. A skill só "ganha" se melhorar **afirmações sustentadas** ou **cobertura** sem dobrar o tempo. Quando perder, registre o motivo em `results.md` e ajuste a skill ou o `pa.py`.

Checar 10 afirmações à mão é lento de propósito: o julgamento automático por LLM é uma das fontes de erro que medimos nos estudos.
