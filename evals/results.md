# Resultados

## Rodada 1 — 2026-12-14

Configuração: `claude -p` em sessões novas e pastas vazias, com o modelo padrão (Opus 5.5) e as mesmas ferramentas nas quatro execuções. Na prática, só a busca web padrão funcionou, porque Exa e Tavily não estavam autorizados no modo headless. A skill foi carregada com `--plugin-dir`, e o prompt foi idêntico nos dois braços.

- **q1:** frameworks e skills para coding agents que ajudem a refinar uma ideia com pesquisa verificada e depois conduzir a engenharia.
- **q2:** sistema de notificações (email, WhatsApp e push) com retry, preferências e digest.

| | q1 base | q1 skill | q2 base | q2 skill |
|---|---|---|---|---|
| Skill acionada sozinha | — | sim | — | sim |
| Tempo | 2,0 min | 4,9 min | 1,4 min | 5,7 min |
| Custo | US$ 0,71 | US$ 2,52 | US$ 0,67 | US$ 2,76 |
| Buscas | 6 (+3 subagentes) | 9 | 8 | 21 |
| Páginas lidas por inteiro | algumas, via subagentes | 14 (14 grupos independentes) | **0**: respondeu só pelos resultados da busca | 15 (15 grupos independentes) |
| Rodadas / parada | — | 8/8, parou pelo orçamento | — | 8/8, parou pelo orçamento |
| Afirmações conferidas à mão (amostra) | 1/1 correta | 3/3 corretas | 3/3 corretas | 3/3 corretas |
| Contra-evidência real (issues, benchmarks) | fraca | forte | média | média |
| Termina com uma decisão | lista de peças | sim, com ressalvas | recomendação + perguntas | sim, com spike |

### O que a skill trouxe que o baseline não trouxe
- **q1:** achou o único benchmark independente de harnesses (Surge AI): Superpowers +2,4 pontos a 1,1× o custo, Compound Engineering a 8× o custo sem ganho claro, e esforço xhigh +11,3 pontos. Trouxe também issues reais como contra-evidência (Superpowers #2530 e #1152, CE #1999). É a evidência que mais muda a decisão, e o baseline não chegou nela.
- **q2:** um plano de spike com critérios de saída, os limites da versão gratuita auto-hospedada do Novu, e o caminho de construir com Temporal ou BullMQ.

### O que o baseline trouxe que a skill perdeu
- **q1:** gstack `/office-hours` e o estudo ESEM 2026 (88 mil PRs; ter spec não reduziu defeitos).
- **q2:** padrões de engenharia (outbox, DLQ, idempotência) e o detalhe de que o Novu **descarta** email, SMS, push e chat fora da janela do subscriber. Conferi na documentação: o baseline está certo.

### Conclusão provisória (n=2)
- Nas afirmações conferidas, a precisão foi igual nos dois braços. A amostra é pequena demais para separar os dois.
- A skill lê de verdade e encontra contra-evidência mais forte, por cerca de 3,8× o custo e 2,5 a 4× o tempo. O tempo continua dentro de "minutos".
- O baseline da q2 confirmou o problema que motivou o projeto: ele não abriu nenhuma página. Mesmo assim, a resposta foi boa, porque a busca padrão devolve bastante texto das páginas.

### Ajustes indicados
1. Nenhuma das duas rodadas com skill atingiu a saturação; ambas pararam pelo orçamento de 8 rodadas. A regra de saturação (menos de 20% de resultados novos por 2 rodadas) quase nunca dispara nesse volume. Calibrar.
2. A paisagem não tem uma frente de "padrões de engenharia / como construir". A q2 perdeu outbox, DLQ e idempotência por isso.
3. A paisagem precisa garantir os candidatos que aparecem por nome nas primeiras buscas. A q1 perdeu o gstack.
4. Repetir com Exa e Tavily autorizados no modo headless e com mais perguntas (meta: 5), conferindo 10 afirmações por execução.

## Rodada 2 — 2026-12-14 (perguntas do usuário)

Mesma configuração, já com as frentes de busca obrigatórias e a parada por "nenhuma solução nova".

- **q3:** "Já uso o Hindsight como memória para meus coding agents. Vale migrar? E se passei um tempo sem usá-lo?"
- **q4:** "Melhores co-workers (agentes) para configurar meu PC usando minhas assinaturas, de preferência com app no celular."

| | q3 base | q3 skill v1 | q3 skill v2 | q4 base | q4 skill v1 | q4 skill v2 |
|---|---|---|---|---|---|---|
| Skill acionada | — | **não** | sim | — | **não** | sim |
| Tempo | 1,3 min | 0,8 min | 3,7 min | 1,0 min | 0,9 min | 4,0 min |
| Custo | US$ 0,74 | US$ 0,63 | US$ 1,82 | US$ 0,47 | US$ 0,46 | US$ 1,66 |
| Busca web | nenhuma | nenhuma | 9 rodadas, 21 candidatos, 7 leituras | 3 buscas | 3 buscas | 8 rodadas, 18 candidatos, 12 leituras |
| Gate | — | — | passou | — | — | passou |

**v1 → v2:** a descrição da skill não cobria "vale migrar de X?" nem "quais os melhores projetos para X". A v2 incluiu "which tools or projects are best for a job" e "whether to switch from a tool they use to an alternative", e com isso a skill passou a ser acionada nas duas perguntas.

### Resultado mais importante (q4)
As duas execuções sem skill recomendaram **Claude Cowork + Dispatch** como primeira opção. A execução com skill leu as páginas de suporte da Anthropic e achou que **o Dispatch está sendo aposentado e não está disponível para novos usuários**, e que **o Cowork roda na nuvem desde 06/10/2026**. Conferi as duas páginas e a skill está certa. As execuções sem skill pegaram o mesmo link de suporte, mas leram uma versão antiga ou só o trecho da busca. É exatamente o problema de responder pelo snippet que motivou o projeto.

### q3
- As execuções sem skill e a v1 não fizeram nenhuma busca na web e responderam "não migre" sem olhar nenhuma alternativa.
- A v2 comparou 21 candidatos (agentmemory, claude-mem, memória nativa do Claude Code, Mem0, Zep, Letta, entre outros) e chegou à mesma conclusão, agora com motivos e com a ressalva da Thoughtworks: medir se o ganho compensa as chamadas extras de LLM.
- Tanto a execução sem skill quanto a v2 acharam a falha local: o `/dev/shm` de 64 MB no container `hindsight`. A v1 não achou.

### Ajustes
1. A saturação de novo não disparou (q3 com 9 rodadas, q4 com 8). Desta vez com motivo legítimo: todas as rodadas trouxeram candidatos novos.
2. `--found` passou a aceitar `;` como separador, porque um agente o usou.
