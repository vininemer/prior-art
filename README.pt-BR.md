# State of the Art

[English](README.md)

Meu próprio conjunto de skills, regras e hooks para agentes de código (Claude Code, Codex e Antigravity), com o [T3 Code](https://github.com/pingdotgg/t3code) como base que roda tudo. Ele pega o melhor das ferramentas que eu usava antes e junta num lugar só.

**Antes se chamava `prior-art`.** A skill de pesquisa, que era o repositório inteiro, agora é a primeira peça do State of the Art. Veja [Vindo do prior-art](#vindo-do-prior-art).

## As peças

Oito peças, cada uma uma skill que partiu da ferramenta open source que já fazia o trabalho melhor e depois foi combinada com partes de outras e melhorada. O `UPSTREAM.md` de cada skill diz as fontes e os commits, e o [`CREDITS.md`](CREDITS.md) lista todas.

| Peça | O que faz | Base, e o que combina |
|---|---|---|
| **research** | Como sistemas existentes resolvem um problema, antes de construir; um modo veredito para perguntas pequenas | o prior-art deste próprio repositório |
| **plan** | Você confirma só uma história curta e os critérios de aceite; a IA escreve o menor plano que os cumpre, e um revisor de outra família de modelos aprova | brainstorm e plan do Compound Engineering; contrato do Writ, o dev sênior preguiçoso do ponytail, grilling do Matt Pocock, brainstorming do Superpowers, plan do zeroshot |
| **orchestrate** | Manda cada trabalho para o modelo que o `roles.md` define, pelo T3; para em vez de trocar de modelo; diz quem fez o quê | t3-pstack (só a orquestração); work do Compound Engineering |
| **review** | Revisa código, planos e documentos com revisores sem contexto, pelo menos um de outra família de modelos, ou diz BLOCKED | code review do Compound Engineering; egm, ponytail-review, code review do Matt Pocock |
| **style** | A menor mudança que resolve a tarefa, e texto sem cara de IA em que todo fato sobrevive | ponytail; noslop do Compound Engineering |
| **loop** | Planejar, executar, revisar, registrar a lição, repetir, até um pull request; segura o "pronto" até a revisão rodar, as verificações passarem e um verificador conferir cada critério | lfg e compound do Compound Engineering; verificador independente do Writ |
| **init** | Deixa um repositório pronto para agentes (um arquivo curto com os comandos reais de build e de teste, um roadmap que abre no T3) e mantém os arquivos de instruções curtos com um lint que o gancho de parada roda | checagens binárias da Factory e da MinimumCD; teto de linhas do vLLM, checagens do AGENTS.md Doctor, Backlog.md |
| **learn** | Aprende com sessões reais, inclusive o uso de ferramentas; uma mudança aprendida só entra depois de teste com e sem, opinião de outro modelo e sua aprovação | autoharness; registro de lições do Harness², curador do Hermes Agent |

Além disso, as [regras](#regras) fixas, um [instalador](#instalar) e a configuração do [T3 Code](docs/t3-code.pt-BR.md).

O plano, as decisões por trás dele e como cada peça é aceita estão em [`docs/acceptance-criteria.md`](docs/acceptance-criteria.md). O estudo que levou a eles está em [`docs/study/`](docs/study/).

## Pesquisa (research)

Skill para pesquisar **como sistemas existentes já resolvem um problema** antes de construir: "quero algo que faça X, veja como os outros fazem para não reinventarmos a roda".

A saída é uma decisão: **adotar**, **estender** ou **construir**. Vem com as alternativas, os riscos e o que ficou sem verificação. Cada afirmação aponta para uma fonte que foi lida por inteiro.

### Por que existe

Em dezembro de 2026 lemos o código de mais de uma dúzia de frameworks populares de agentes (Superpowers, gstack, pstack, compound engineering, ECC, deer-flow e outros) e revisamos estudos sobre pesquisa feita por agentes. Três achados guiaram o desenho:

- **Agentes param cedo e respondem pelo snippet da busca.** Dados os mesmos resultados, modelos respondem sem abrir nenhuma página em 2,6% a 76% dos casos, com mais respostas desatualizadas e citações infiéis ([Retrieved but Not Read](https://arxiv.org/html/2610.21731)). Pedir "pesquise mais" quase não muda isso.
- **Citação não é prova.** Mesmo em modos de "deep research", só 40% a 80% das citações sustentam o que foi afirmado ([DeepTRACE](https://arxiv.org/html/2509.04499)). Agentes também contam cópias de uma mesma matéria como fontes independentes.
- **Regra em prompt é sugestão.** Quase todos os frameworks só pedem rigor no texto. Os poucos que verificam algo fazem isso em código. Deixar o próprio modelo decidir quando parar dá errado: ou para cedo, ou entra em loop ([2605.07042](https://arxiv.org/html/2605.07042v1)).

Por isso o rigor fica em `scripts/pa.py`, e não no prompt.

### O que o `pa.py` faz

| Comando | O que garante |
|---|---|
| `start "<tema>" [--mode deep]` | Cria a pasta de trabalho da pesquisa **fora do projeto** (em `~/.state-of-the-art/runs/`) e marca a pesquisa como ativa. Com `--root <projeto>`, grava em `<projeto>/research/` |
| `round <urls...> --lane <frente> --found "<nomes>"` | Decide **continuar ou parar**. Só para quando as 5 frentes (bibliotecas, open source, produtos, como construir, discussões) já foram buscadas e 2 rodadas seguidas não trouxeram nenhuma solução nova, ou quando acaba o orçamento de rodadas. Quem decide é a regra, não o modelo |
| `search "<busca>" --lane <frente>` | Busca no Exa só onde a frente faz sentido: GitHub e registros de pacotes para bibliotecas e open source; Hacker News, Reddit, Lobsters e issues do GitHub para discussões. Descarta resultados que quase não têm as palavras da busca, threads de vagas e páginas de commit. Mostra estrelas, último push e licença de cada repositório, e pontos e respostas das threads do Hacker News. A próxima `round` registra tudo, e todo repositório achado entra como candidato |
| `variants <nome> --repo <repo> --host "<lugar>"` | Acha as versões de uma ferramenta que você citou: repositórios no GitHub que falam dela (primeiro os que também citam o lugar onde você quer usá-la) e forks do repositório original que mudaram depois do fork. Serve para pedidos como "o X, mas para o Y" |
| `similar <url>` | Acha projetos parecidos com um candidato já encontrado, mesmo os que usam outras palavras (`findSimilar` do Exa) |
| `read <url>` | Baixa a página inteira pelo Exa, salva e registra como fonte |
| `source <url> --file <texto>` | Registra a fonte lida. Abaixo de 1.500 caracteres, conta como snippet e não como leitura completa. Agrupa a mesma URL canônica e textos quase iguais como **uma** fonte |
| `check` | Confere se cada item de *Findings* tem `[S<n>]` ou `[inference]`, se toda citação existe e foi lida por inteiro, se cada trecho entre aspas está na página citada e se "consenso" tem pelo menos 2 fontes independentes. Números que não aparecem na fonte viram aviso |
| `gate` / `finish` | Confere entregas, mínimos de leitura e fontes independentes, as 5 frentes de busca, se toda solução encontrada aparece em `candidates.md` (mesmo que descartada) e as seções de contra-evidência e decisão |
| `stats` | Métricas da pesquisa, usadas nas avaliações |
| `hook` | Hook de Stop. Fica em silêncio se não houver pesquisa ativa, ou se a pesquisa ativa for de outra sessão. Senão, bloqueia o "pronto" até o gate passar, no máximo 3 vezes, e depois manda o agente declarar a pesquisa **incompleta** |

Só usa a biblioteca padrão do Python 3.9+. Só `search`, `similar`, `variants` e `read` acessam a rede: o Exa, a API do GitHub (pelo `gh` quando instalado) e a API pública do Hacker News. A chave do Exa vem da variável `EXA_API_KEY` e nunca é gravada pelo script.

### Modos

- **Veredito** (para pergunta pequena que pede uma resposta: duas ou três opções com nome, ou se existe uma ferramenta): até 3 rodadas, 2 frentes quaisquer, 2 leituras completas, 2 fontes independentes.
- **Rápido** (padrão, minutos): até 8 rodadas de busca, 5 leituras completas, 4 grupos de fontes independentes.
- **Profundo** (só quando você pede): até 25 rodadas, 12 leituras e 8 grupos. Inclui uma pausa para você escolher entre as direções, leitura do código dos finalistas e verificação por um agente sem o contexto da conversa. Ver `skills/research/references/deep-mode.md`.

## Instalar

Você precisa do Python 3 no PATH (como `python3` ou `python`) e de pelo menos um entre Claude Code, Codex e Antigravity (`agy`).

```
git clone https://github.com/vininemer/state-of-the-art.git
cd state-of-the-art
python install.py
```

Um comando instala o plugin, a partir da pasta clonada, em cada um dos três agentes que encontrar, e também as regras fixas (veja [Regras](#regras)) e, se você ainda não tiver um, o `roles.md` de exemplo, que diz qual modelo faz qual trabalho (veja [T3 Code](docs/t3-code.pt-BR.md)). Para atualizar: `git pull` e rode de novo. `python install.py --dry-run` mostra o que faria sem mudar nada. `python install.py --undo` remove o plugin, as cópias das regras e o bloco marcado. Ele não mexe em mais nada, então não guarda backup.

Quando faltam, ele também instala duas ferramentas: o [Backlog.md](https://github.com/MrLesk/Backlog.md) (o roadmap, pelo npm) e o [Engram](https://github.com/Gentleman-Programming/engram) (a memória, pelo Go, e depois a configuração do próprio Engram em cada agente que encontrar; a memória fica no seu computador). Com o T3 Code, ele copia o workflow de depois do merge para `~/.t3/workflows/`; o T3 só roda com Configurações → Labs → Workflows ligado. O `--undo` deixa o Backlog.md e o Engram instalados: `npm rm -g backlog.md` remove o primeiro; para o Engram, tire antes a entrada dele de cada agente (os passos estão no começo do `install.py`) e depois apague o `engram` da pasta bin do Go.

Os comandos de cada agente também funcionam. O Antigravity continua recebendo as regras, pelo plugin; o Claude Code e o Codex não:

**Claude Code**
```
/plugin marketplace add vininemer/state-of-the-art
/plugin install state-of-the-art@state-of-the-art
```

**Codex**
```
codex plugin marketplace add https://github.com/vininemer/state-of-the-art.git
codex plugin add state-of-the-art@state-of-the-art
```
Na primeira sessão, o Codex pede para você aprovar o hook de Stop do plugin.

**Antigravity** (`agy`): ele instala a partir de uma pasta local, então clone o repositório primeiro.
```
git clone https://github.com/vininemer/state-of-the-art.git
agy plugin install ./state-of-the-art
```
Para atualizar: `git pull` e rode o `agy plugin install` de novo. Dentro do T3, o Antigravity roda com uma pasta de configuração própria, que não vê essa instalação; o `python install.py` copia o plugin para lá também (veja [T3 Code](docs/t3-code.pt-BR.md#instâncias-de-agente)).

**Outros agentes:** copie `skills/research/` para a pasta de skills do agente (por exemplo `~/.agents/skills/`). Sem hook, quem cobra o fechamento é o `pa.py finish` descrito na skill.

Cada ferramenta tem seu próprio manifesto e seu próprio formato de hook, e o `pa.py hook` reconhece qual delas está chamando:

| Ferramenta | Manifesto | Hook de Stop | Shell no Windows | Para manter o agente trabalhando |
|---|---|---|---|---|
| Claude Code | `.claude-plugin/plugin.json` | `hooks/hooks.json` → `command` | Git Bash | `{"decision":"block"}` |
| Codex | `.codex-plugin/plugin.json` | `hooks/hooks.json` → `commandWindows` | cmd | `{"decision":"block"}` |
| Antigravity | `.antigravity-plugin/plugin.json` | `hooks.json` na raiz | cmd | `{"decision":"continue"}` |

**Requisitos:** Python 3 no PATH, como `python3` ou `python`, e uma chave do Exa na variável `EXA_API_KEY` (crie em https://dashboard.exa.ai/api-keys; o plano grátis dá US$ 10 por mês, umas 80 pesquisas). No Windows, salvar a variável no usuário basta, mesmo sem reiniciar o terminal. O `gh` logado é opcional e evita o limite de 60 consultas por hora da API do GitHub. Sem chave, o `search` avisa e o agente usa as próprias ferramentas de busca.

## Regras

As regras fixas ficam em `rules/`, uma por arquivo, e chegam a todos os agentes a partir dali:

| Regra | O que pede |
|---|---|
| `ask-questions` | Perguntar pela ferramenta de perguntas do próprio agente, com a opção recomendada primeiro |
| `context7` | Buscar a documentação atual de bibliotecas pelo Context7 (texto do Context7, MIT) |
| `research-routing` | Escolher uma ferramenta de pesquisa por consulta: Context7, DeepWiki, Tavily ou Exa |
| `clear-plans` | Alinhar o objetivo antes; palavras simples na língua do usuário, um mapa pequeno, detalhes técnicos no fim |
| `style` | A menor mudança completa, respostas que se entendem numa leitura, reescritas que mantêm todos os fatos (da peça `style`) |

| Agente | Para onde vão as regras |
|---|---|
| Antigravity | carregadas da pasta `rules/` do plugin |
| Claude Code | cópias em `~/.claude/rules/state-of-the-art/` |
| Codex | um bloco entre marcadores `<!-- state-of-the-art -->` no `~/.codex/AGENTS.md` |

Para mudar uma regra, edite em `rules/` e rode `python install.py` de novo.

## Uso

Peça normalmente, em qualquer língua; cada peça responde na sua. No Claude Code, cada peça também roda como `/state-of-the-art:<peça>`.

### research (pesquisa)

Peça normalmente, por exemplo: "quero um sistema de notificações com retry; veja como outros fazem antes da gente construir". Ou chame `/state-of-the-art:research <tema>`. Para o modo profundo, diga "pesquisa profunda".

A resposta vem no chat. Os arquivos de trabalho (`brief.md`, `candidates.md`, `report.md`, `sources/` e `run.json`) ficam fora do projeto, em `~/.state-of-the-art/runs/<projeto>/<slug>/` (ou na pasta da variável `STATE_OF_THE_ART_HOME`), para a pesquisa não deixar arquivos no seu repositório. Se quiser guardar a pesquisa no projeto, peça: o agente usa `--root .` e os arquivos vão para `research/<slug>/`.

Quando o pedido cita uma ferramenta e um lugar ("algo como o pstack, mas dentro do T3"), a skill procura primeiro as versões dessa ferramenta para esse lugar (forks, ports, adaptações e o equivalente do próprio lugar) e só depois a categoria geral.

A skill responde na língua em que você escreve.

### plan (planejar)

"Vamos planejar a exportação do relatório mensal" ou "vamos pensar em como adicionar lembretes". Ela lê o código antes de perguntar e pergunta só sobre o que construir e por quê. Você lê e confirma uma tela só: uma história curta e os critérios de aceite (um bug pequeno tem uma linha e no máximo 3 critérios). Depois a IA escreve o menor plano que cumpre esses critérios, com uma verificação para cada um, e um revisor de outra família de modelos aprova; você só é chamado de novo depois de 3 reprovações seguidas ou quando a história ou um critério precisaria mudar. Quando o repositório tem roadmap, a história confirmada vira o item dele. Os planos ficam fora do projeto, em `~/.state-of-the-art/plans/<projeto>/`, a não ser que você peça `docs/plans/`.

### orchestrate (distribuir o trabalho)

"Divide isso entre os modelos do roles.md", ou qualquer pedido com várias etapas. Cada etapa vai para um agente novo, no modelo que o [`roles.md`](skills/orchestrate/roles.md) indica para aquele tipo de trabalho (feature, refactoring, bug-fix, perf-issue, judgment and prose, workers, reviewers), e o agente principal confere cada resultado ele mesmo. Quando o modelo de um papel não pode rodar, ele para e pergunta em vez de usar outro modelo. A resposta termina dizendo quem fez cada etapa. "Configura o roles.md" detecta o que o seu T3 roda e propõe o arquivo.

### review (revisar)

"Revisa minhas mudanças não commitadas", "revisa o último commit" ou "revisa este plano". Revisores novos, sem o histórico da conversa, pelo menos um de outra família de modelo que não a do autor (pelo papel `reviewers`), e cada apontamento vem com um caso concreto de falha. O veredito é Ready, Ready with fixes, Not ready ou BLOCKED; BLOCKED quer dizer que nenhum revisor de outra família pôde rodar. Os registros ficam em `~/.state-of-the-art/reviews/<projeto>/`.

### style (estilo)

Sempre ligada, pela regra `style`: a menor mudança completa, respostas que se entendem numa leitura, reescritas que mantêm todos os fatos. Peça "tira a cara de IA deste texto" para limpar um texto (ou só apontar os problemas, sem reescrever). Níveis: `lite`, `full` (padrão), `ultra`; "stop style" desliga na sessão.

### loop (ciclo de trabalho)

"Faz tudo até o PR" ou "continua até funcionar". Planejar, fazer, revisar e tirar a lição, ciclo após ciclo (ou uma passada só, no modo `pr`). O gancho de parada segura o "pronto" até uma revisão e a checagem do próprio projeto passarem na mesma revisão do código, no máximo 3 vezes; depois disso ele diz que o trabalho está incompleto e o que falta. Com um plano, um verificador que não escreveu o código também confere cada critério de aceite antes do pull request, e os critérios que só uma pessoa pode conferir ficam listados para você. Merge, force-push e apagar dados ficam com você. Uma lição vai para a forma durável mais barata: um teste ou regra de lint, um padrão de código, ou uma memória no Engram para este repositório ou para todos. Uma lição pendente nunca atrasa uma entrega.

### init (preparar o repositório)

"Deixa este repositório pronto para IA", ou `/state-of-the-art:init`. Ele mede checagens de passa ou não passa (um `AGENTS.md` com os comandos reais de build e de teste, o `CLAUDE.md` apontando para ele, um roadmap em `backlog/`, arquivos de instruções com até 200 linhas, 300 para referências, sem caminhos ou comandos quebrados), corrige o que falhou num commit só numa branch nova e não muda nenhum arquivo quando tudo passa. No T3 Code ele também cria um botão Roadmap que abre o quadro e registra o repositório no workflow de depois do merge, que passa a história para Entregue e abre um PR pequeno quando um doc ficou errado. Daí em diante, o gancho de parada roda o lint nos arquivos de instruções que um agente mudou e o segura, no máximo 3 vezes, enquanto eles falharem.

### learn (aprender)

Aprende com sessões reais, ferramentas incluídas. Ganchos em cada agente anotam cada chamada de ferramenta numa linha curta, sem segredos; nada é aprendido em segundo plano. Peça "aprende com as últimas sessões" (ou `/state-of-the-art:learn`) e o agente revê o que ficou marcado: uma lição só fica com uma citação da sessão como prova, um erro que se repete do mesmo jeito vira um script ou uma sugestão de gancho, e uma lição sobre uma ferramenta vira uma skill `<ferramenta>-learned` ao lado da skill da própria ferramenta, que nunca é reescrita. Uma mudança aprendida só entra depois de ganhar um teste com e sem ela, de um modelo de outra família concordar e de você aprovar exatamente aquela mudança. As skills aprendidas ficam em `~/.state-of-the-art/learned/` e são copiadas para a pasta de skills de cada agente; as que ninguém usa são propostas para o arquivo, nunca apagadas. Chaves: `STATE_OF_THE_ART_LEARN=off` desliga a captura, `STATE_OF_THE_ART_LEARN_EVERY_N` diz quantas chamadas de ferramenta marcam um trecho para revisão (padrão 50), `STATE_OF_THE_ART_LEARN_PUBLISH` lista outras pastas de skills para onde copiar.

## Vindo do prior-art

1. Desinstale o plugin antigo (`prior-art@prior-art`) e instale o `state-of-the-art` como acima. O GitHub redireciona o endereço antigo do repositório.
2. Mova suas pesquisas antigas: `mv ~/.prior-art ~/.state-of-the-art` (ou junte a pasta `runs/` se a nova já existir). A variável `PRIOR_ART_HOME` continua valendo se você a usa.
3. A skill agora se chama `research`: `/state-of-the-art:research` no lugar de `/prior-art:prior-art`.

## Avaliação

Ver [`evals/`](evals/README.md). Nenhuma das ferramentas que estudamos provou ser melhor que o agente puro, então esta também precisa provar: as mesmas perguntas rodam com e sem a skill.

## Testes

```
python -m unittest discover -s tests -v
```

## Licença

[MIT](LICENSE).
