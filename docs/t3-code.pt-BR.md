# Como o State of the Art usa o T3 Code

[English](t3-code.md)

O [T3 Code](https://github.com/pingdotgg/t3code) roda o Claude Code, o Codex, o Antigravity e outros programas de agente lado a lado, numa máquina ou em várias. O State of the Art usa o T3 como base: ele decide qual modelo faz cada trabalho, dá a todos os agentes os mesmos servidores MCP e separa o trabalho em paralelo em worktrees. As skills, as regras e os hooks continuam dentro de cada programa de agente, carregados pelo plugin, então também funcionam sem o T3, com menos alcance (veja a última seção).

```mermaid
flowchart LR
  U[Você] --> T3[T3 Code]
  T3 --> C[Claude Code]
  T3 --> X[Codex]
  T3 --> A[Antigravity]
  T3 -. delegate_task .-> C & X & A
  P[Plugin State of the Art: skills, regras, hooks] --> C & X & A
  R[roles.md: trabalho para modelo] --> O[orchestrate]
  O -. escolhe o destino .-> T3
  G[Gateway MCP do T3] --> C & X & A
```

## Instâncias de agente

O T3 roda cada programa de agente como uma instância de provedor: um id (por exemplo `claudeAgent`, `codex`, `antigravity`), o programa por trás e as configurações dele. Qualquer agente que fale o Agent Client Protocol (ACP) também pode ser uma. O State of the Art não precisa de nada nessas configurações: o `python install.py` instala o plugin em cada programa, e o T3 abre cada um como ele é.

O Antigravity é a exceção a "como ele é": o T3 abre ele com uma pasta de configuração própria (`agy acp --gemini-dir ~/.t3/userdata/providers/antigravity/<id>`). O T3 liga suas pastas de skills nela e copia `AGENTS.md`, `GEMINI.md`, `skills.json` e `mcp_config.json` de `~/.gemini`, mas os plugins não são compartilhados. Por isso o `install.py` também copia o plugin que o Antigravity instalou para a pasta `config/plugins/` dela, e o `--undo` remove essa cópia. Um plugin que você instala à mão no Antigravity também não chega ao T3; precisa ser copiado do mesmo jeito.

## Mandar trabalho para um modelo: `delegate_task` e `roles.md`

O T3 dá duas ferramentas a todo agente: `orchestrator_capabilities`, que lista as instâncias, modelos e opções que o T3 consegue rodar, e `delegate_task`, que abre um agente filho numa instância e modelo escolhidos, só com a tarefa que recebeu. Quem usa as duas é a skill `orchestrate`.

O `roles.md` diz qual modelo faz qual trabalho. O instalador copia o exemplo para `~/.config/state-of-the-art/roles.md` (ou `$XDG_CONFIG_HOME/state-of-the-art/roles.md`) e nunca sobrescreve o seu. Com o T3 instalado, ele lê quais instâncias estão ligadas e aponta cada papel para as suas: se o `claudeAgent` de sempre está desligado e o `claudeAgent_2` está ligado, a cópia diz `claudeAgent_2`. Ele não confere os modelos; quem faz isso é o `orchestrate`, quando configura os papéis, e ele para se um modelo não puder rodar. Uma linha por papel:

```
<papel>: <instância>/<modelo> [opção=valor ...]
```

Vários destinos vão separados por vírgula. Os papéis são `feature`, `refactoring`, `bug-fix`, `perf-issue`, `judgment and prose`, `workers` e `reviewers`. A skill `orchestrate` também escreve o arquivo para você, a partir do que o `orchestrator_capabilities` mostra.

Duas regras valem sempre:

- Quando o modelo de um papel não está disponível, o trabalho para e avisa. Ele nunca troca de modelo por conta própria.
- Toda resposta que usou outros modelos diz qual agente e qual modelo fez cada passo.

O `review` precisa de pelo menos um revisor de outra família de modelos, diferente da do autor da mudança, pelo papel `reviewers`. Sem isso, a revisão diz BLOCKED em vez de aprovar.

## Servidores MCP: um lugar só, o gateway do T3

O gateway MCP do T3 dá os mesmos servidores MCP a todos os agentes que ele roda (nas Configurações, ou pela ferramenta `t3_mcp_server_update`). Com o State of the Art, cada servidor é configurado ali uma vez, e não de novo em cada agente. Só ficam dentro de um agente, cada um por um motivo:

- servidores que outra ferramenta instala e gerencia em cada agente (memória, gerenciadores de modelo), porque essa ferramenta reescreve a configuração;
- servidores cujo comando de início nomeia o agente que atendem;
- servidores que vêm dentro de um programa de agente para uso dele mesmo (os servidores de app e de uso do computador do Codex);
- conectores que vêm com uma conta, como os conectores do claude.ai no Claude Code, que a conta gerencia;
- servidores que vêm dentro do plugin de um fornecedor (os plugins Context7, Tavily, Supabase, Cloudflare, Vercel e Mobbin do Antigravity), que o plugin instala e atualiza;
- servidores que um projeto define para si na própria configuração.

Antes de mover servidores, guarde uma cópia da configuração de cada agente: na mudança feita na máquina do autor, ela ficou em `~/.state-of-the-art/mcp-record/`.

Não deixe uma segunda cópia de um servidor do gateway, com o mesmo nome, na configuração do próprio agente. No Antigravity dentro do T3, a cópia do agente vence, e falha quando o login dela fica fora da pasta com que o T3 abre o Antigravity (aconteceu com o graphify). Servidores que começam pelo `npx` (graphify, rea) levam alguns segundos, então o Antigravity pode deixá-los fora da lista de servidores que mostra no início da sessão; mesmo assim eles respondem quando chamados.

Programas de agente abertos fora do T3 não recebem os servidores do gateway. Se você usa um agente sozinho, configure nele também os servidores de que precisa.

## Hooks

O plugin tem um único hook de Stop. Ele fica em silêncio a não ser que haja uma pesquisa ou um loop ativo no projeto, ou que o agente tenha mudado um arquivo de instruções (`AGENTS.md`, `CLAUDE.md`, `GEMINI.md`, um `SKILL.md`, arquivos em `rules/` ou `references/`) que não passa no lint do `init`; aí ele segura o "pronto" até isso ser corrigido, no máximo três vezes, e depois deixa o agente parar dizendo o que faltou. Uma pesquisa ou um loop pertence à sessão que o começou; outras sessões na mesma pasta não são seguradas. O Claude Code e o Codex leem `hooks/hooks.json`; o Antigravity lê o `hooks.json` da raiz. A peça `learn` acrescenta hooks leves e silenciosos que registram as chamadas de ferramenta para revisão depois; eles nunca travam o agente.

O State of the Art não injeta texto no começo da sessão.

## Memória

A memória é o [Engram](https://github.com/Gentleman-Programming/engram): um binário e um arquivo SQLite neste computador, sem nuvem. O `install.py` instala e roda a configuração do próprio Engram em cada agente (`engram setup claude-code`, `codex`, `antigravity-cli`; o Antigravity dentro do T3 pega de `~/.gemini`), então o servidor MCP dele fica dentro de cada agente, escrito pelo Engram. Uma lição que é um fato ou uma regra vai para lá com `scope: project` (este repositório) ou `scope: personal` (todos os repositórios); os agentes buscam nos dois (a segunda busca com `all_projects: true`, porque sem isso o Engram só olha o repositório atual), atualizam uma lição em vez de gravar outra igual e apagam uma errada com `engram delete <id> --hard`. O que o `learn` produz (skills aprendidas e lições) fica em `~/.state-of-the-art/learned/`, fora da pasta do plugin, para nenhuma atualização apagar.

## Workflows e worktrees

Os workflows do T3 (`~/.t3/workflows/*.ts`) são automações de vários passos que sobrevivem a reinícios: conversas, agendamentos, webhooks, aprovações. São um recurso do Labs: ligue em Configurações → Labs → Workflows. O `loop` roda numa conversa normal.

O State of the Art traz um, o [`workflows/sota-after-merge.ts`](../workflows/sota-after-merge.ts), que o `install.py` copia para `~/.t3/workflows/`. A cada 10 minutos ele olha os pull requests mergeados de cada repositório que o `init` registrou (`init.py register`). Para cada um novo, um agente numa worktree nova passa para Entregue a história da linha `Roadmap: TASK-<n>` do pull request, com um commit só desse arquivo no branch principal, ou com um pull request pequeno quando o branch é protegido; depois decide se o merge deixou algum doc ou arquivo de instruções errado e, se deixou, abre um pull request pequeno numa branch `sota/docs-<n>`. Ele nunca faz merge. Na primeira passada por um repositório, ele só guarda o que já estava mergeado. Uma execução cujo agente falhou fica esperando você na página de Workflows.

Antes de confiar nele, confira uma vez num repositório de teste. Registre o repositório e espere a primeira passada do workflow (uns 10 minutos depois de o arquivo carregar; a página de Workflows mostra a execução), porque essa passada só guarda o que já estava mergeado. Depois mergeie um pull request que troca um comando citado no README (espera um pull request de docs) e um que só muda código interno (espera nenhum), uma vez com o branch principal sem proteção (espera o commit de status) e outra com proteção (espera o pull request pequeno).

O roadmap é o [Backlog.md](https://github.com/MrLesk/Backlog.md) na pasta `backlog/` de cada repositório, com as colunas A fazer, Em obra e Entregue. O `init` acrescenta ao projeto no T3 um botão Roadmap que roda o `backlog browser` e abre o quadro na prévia do T3; ele lê as outras branches também, então uma história em andamento numa branch aparece como Em obra.

O `delegate_task` com `isolation: "worktree"` dá a um agente filho uma cópia própria do repositório, para trabalho em paralelo que não pode se atropelar. O `orchestrate` usa isso quando dois trabalhadores mexeriam nos mesmos arquivos.

## Sem o T3

| Funciona igual | Funciona com menos alcance |
|---|---|
| Todas as skills, regras e hooks, em cada programa de agente | O `orchestrate` usa a ferramenta de subagente do próprio agente, que roda o mesmo modelo, e avisa |
| `research`, `style` | O `review` diz BLOCKED, e o `plan` não aprova um plano completo, quando não alcançam outra família de modelos |
| `install.py` | Os servidores MCP precisam ser configurados em cada agente |

## Como configurar

1. Instale o T3 Code e crie uma instância para cada programa de agente que você usa.
2. Rode `python install.py` neste repositório: o plugin e as regras em cada agente (inclusive na pasta com que o T3 abre o Antigravity), e o `roles.md` se você ainda não tiver um. Rode depois que o T3 já tiver aberto o Antigravity uma vez, para essa pasta existir.
3. Ligue o gateway MCP no T3 e cadastre seus servidores ali, uma vez. Tire as cópias da configuração de cada agente, menos as listadas acima.
4. Peça ao `orchestrate` para configurar os papéis, ou edite `~/.config/state-of-the-art/roles.md` à mão.
