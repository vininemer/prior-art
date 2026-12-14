# prior-art

Skill para agentes de código (Claude Code, Codex, Cursor e outros que leem `SKILL.md`) pesquisarem **como sistemas existentes já resolvem um problema** antes de construir: "quero algo que faça X, veja como os outros fazem para não reinventarmos a roda".

A saída é uma decisão: **adotar**, **estender** ou **construir**. Vem com as alternativas, os riscos e o que ficou sem verificação. Cada afirmação aponta para uma fonte que foi lida por inteiro.

## Por que existe

Em dezembro de 2026 lemos o código de mais de uma dúzia de frameworks populares de agentes (Superpowers, gstack, pstack, compound engineering, ECC, deer-flow e outros) e revisamos estudos sobre pesquisa feita por agentes. Três achados guiaram o desenho:

- **Agentes param cedo e respondem pelo snippet da busca.** Dados os mesmos resultados, modelos respondem sem abrir nenhuma página em 2,6% a 76% dos casos, com mais respostas desatualizadas e citações infiéis ([Retrieved but Not Read](https://arxiv.org/html/2610.21731)). Pedir "pesquise mais" quase não muda isso.
- **Citação não é prova.** Mesmo em modos de "deep research", só 40% a 80% das citações sustentam o que foi afirmado ([DeepTRACE](https://arxiv.org/html/2509.04499)). Agentes também contam cópias de uma mesma matéria como fontes independentes.
- **Regra em prompt é sugestão.** Quase todos os frameworks só pedem rigor no texto. Os poucos que verificam algo fazem isso em código. Deixar o próprio modelo decidir quando parar dá errado: ou para cedo, ou entra em loop ([2605.07042](https://arxiv.org/html/2605.07042v1)).

Por isso o rigor fica em `scripts/pa.py`, e não no prompt.

## O que o `pa.py` faz

| Comando | O que garante |
|---|---|
| `start "<tema>" [--mode deep]` | Cria a pasta de trabalho da pesquisa **fora do projeto** (em `~/.prior-art/runs/`) e marca a pesquisa como ativa. Com `--root <projeto>`, grava em `<projeto>/research/` |
| `round <urls...> --lane <frente> --found "<nomes>"` | Decide **continuar ou parar**. Só para quando as 5 frentes (bibliotecas, open source, produtos, como construir, discussões) já foram buscadas e 2 rodadas seguidas não trouxeram nenhuma solução nova, ou quando acaba o orçamento de rodadas. Quem decide é a regra, não o modelo |
| `search "<busca>" --lane <frente>` | Busca no Exa só onde a frente faz sentido: GitHub e registros de pacotes para bibliotecas e open source; Hacker News, Reddit, Lobsters e issues do GitHub para discussões. Descarta resultados que quase não têm as palavras da busca, threads de vagas e páginas de commit. Mostra estrelas, último push e licença de cada repositório, e pontos e respostas das threads do Hacker News. A próxima `round` registra tudo, e todo repositório achado entra como candidato |
| `variants <nome> --repo <repo> --host "<lugar>"` | Acha as versões de uma ferramenta que você citou: repositórios no GitHub que falam dela (primeiro os que também citam o lugar onde você quer usá-la) e forks do repositório original que mudaram depois do fork. Serve para pedidos como "o X, mas para o Y" |
| `similar <url>` | Acha projetos parecidos com um candidato já encontrado, mesmo os que usam outras palavras (`findSimilar` do Exa) |
| `read <url>` | Baixa a página inteira pelo Exa, salva e registra como fonte |
| `source <url> --file <texto>` | Registra a fonte lida. Abaixo de 1.500 caracteres, conta como snippet e não como leitura completa. Agrupa a mesma URL canônica e textos quase iguais como **uma** fonte |
| `check` | Confere se cada item de *Findings* tem `[S<n>]` ou `[inference]`, se toda citação existe e foi lida por inteiro, se cada trecho entre aspas está na página citada e se "consenso" tem pelo menos 2 fontes independentes. Números que não aparecem na fonte viram aviso |
| `gate` / `finish` | Confere entregas, mínimos de leitura e fontes independentes, as 5 frentes de busca, se toda solução encontrada aparece em `candidates.md` (mesmo que descartada) e as seções de contra-evidência e decisão |
| `stats` | Métricas da pesquisa, usadas nas avaliações |
| `hook` | Hook de Stop do Claude Code. Fica em silêncio se não houver pesquisa ativa. Se houver, bloqueia o "pronto" até o gate passar, no máximo 3 vezes, e depois manda o agente declarar a pesquisa **incompleta** |

Só usa a biblioteca padrão do Python 3.9+. Só `search`, `similar`, `variants` e `read` acessam a rede: o Exa, a API do GitHub (pelo `gh` quando instalado) e a API pública do Hacker News. A chave do Exa vem da variável `EXA_API_KEY` e nunca é gravada pelo script.

## Modos

- **Rápido** (padrão, minutos): até 8 rodadas de busca, 5 leituras completas, 4 grupos de fontes independentes.
- **Profundo** (só quando você pede): até 25 rodadas, 12 leituras e 8 grupos. Inclui uma pausa para você escolher entre as direções, leitura do código dos finalistas e verificação por um agente sem o contexto da conversa. Ver `skills/prior-art/references/deep-mode.md`.

## Instalar

**Claude Code**
```
/plugin marketplace add vininemer/prior-art
/plugin install prior-art@prior-art
```

**Codex**
```
codex plugin marketplace add https://github.com/vininemer/prior-art.git
codex plugin add prior-art@prior-art
```
Na primeira sessão, o Codex pede para você aprovar o hook de Stop do plugin.

**Antigravity** (`agy`): ele instala a partir de uma pasta local, então clone o repositório primeiro.
```
git clone https://github.com/vininemer/prior-art.git
agy plugin install ./prior-art
```
Para atualizar: `git pull` e rode o `agy plugin install` de novo.

**Outros agentes:** copie `skills/prior-art/` para a pasta de skills do agente (por exemplo `~/.agents/skills/`). Sem hook, quem cobra o fechamento é o `pa.py finish` descrito na skill.

Cada ferramenta tem seu próprio manifesto e seu próprio formato de hook, e o `pa.py hook` reconhece qual delas está chamando:

| Ferramenta | Manifesto | Hook de Stop | Shell no Windows | Para manter o agente trabalhando |
|---|---|---|---|---|
| Claude Code | `.claude-plugin/plugin.json` | `hooks/hooks.json` → `command` | Git Bash | `{"decision":"block"}` |
| Codex | `.codex-plugin/plugin.json` | `hooks/hooks.json` → `commandWindows` | cmd | `{"decision":"block"}` |
| Antigravity | `.antigravity-plugin/plugin.json` | `hooks.json` na raiz | cmd | `{"decision":"continue"}` |

**Requisitos:** Python 3 no PATH, como `python3` ou `python`, e uma chave do Exa na variável `EXA_API_KEY` (crie em https://dashboard.exa.ai/api-keys; o plano grátis dá US$ 10 por mês, umas 80 pesquisas). No Windows, salvar a variável no usuário basta, mesmo sem reiniciar o terminal. O `gh` logado é opcional e evita o limite de 60 consultas por hora da API do GitHub. Sem chave, o `search` avisa e o agente usa as próprias ferramentas de busca.

## Uso

Peça normalmente, por exemplo: "quero um sistema de notificações com retry; veja como outros fazem antes da gente construir". Ou chame `/prior-art:prior-art <tema>`. Para o modo profundo, diga "pesquisa profunda".

A resposta vem no chat. Os arquivos de trabalho (`brief.md`, `candidates.md`, `report.md`, `sources/` e `run.json`) ficam fora do projeto, em `~/.prior-art/runs/<projeto>/<slug>/` (ou na pasta da variável `PRIOR_ART_HOME`), para a pesquisa não deixar arquivos no seu repositório. Se quiser guardar a pesquisa no projeto, peça: o agente usa `--root .` e os arquivos vão para `research/<slug>/`.

Quando o pedido cita uma ferramenta e um lugar ("algo como o pstack, mas dentro do T3"), a skill procura primeiro as versões dessa ferramenta para esse lugar (forks, ports, adaptações e o equivalente do próprio lugar) e só depois a categoria geral.

## Avaliação

Ver [`evals/`](evals/README.md). Nenhuma das ferramentas que estudamos provou ser melhor que o agente puro, então esta também precisa provar: as mesmas perguntas rodam com e sem a skill.

## Testes

```
python -m unittest discover -s tests -v
```
