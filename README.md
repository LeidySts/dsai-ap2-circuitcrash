# CircuitCrash

Puzzle de circuitos por turnos para 4 jogadores, jogado no navegador do computador ou do celular. Ligue sua base à fonte de energia central, capture objetivos e troque Fagulhas por avatares.

**Dupla (AP2):** Leidiane Santos e Didimo Luan

Este projeto continua o CircuitCrash criado por Henrique Lima e Severino Sobrinho na AP1 ([henriquelm-io/dsai-ap1-circuitcrash](https://github.com/henriquelm-io/dsai-ap1-circuitcrash)).

**Jogue online:** <https://circuitcrash-7ohn.onrender.com> (plano gratuito do Render: o primeiro acesso depois de um tempo parado pode levar alguns segundos)

Esta versão traz a **interface web completa**: partida de demonstração jogável, perfil, loja de avatares, ranking e regras. Os dados ficam num **banco SQLite** (ou PostgreSQL), ou em memória se nenhum banco for configurado. Quem quiser entra com a **conta Google** e ganha um perfil próprio; sem login, os perfis de demonstração continuam funcionando. Quem administra o jogo tem um **painel de administração** em `/admin`, onde também cria os **campeonatos**, com inscrição, classificação e prêmios.

## O que mudou na AP2

- **Jogar contra o computador:** uma partida do zero contra 1 a 3 bots, cada um no seu nível (fácil, médio ou difícil), em `/partida/contra-bots`.
- **Regras da partida para vários jogadores:** cada jogador tem a sua mão, a sua vez e as suas cartas, e os bots seguem as mesmas regras do "Você".

Especificação: [SPEC/2026-11-30-bots.md](SPEC/2026-11-30-bots.md). Issue: [#72](https://github.com/LeidySts/dsai-ap2-circuitcrash/issues/72).


## Cartas especiais

Cada jogador tem uma carta de cada tipo por partida, e usar uma carta gasta o turno. Na tela da partida, escolha a carta, informe a linha e a coluna (de 0 a 6) e, no caso da Ponte, a direção.

- Isolante: bloqueia uma casa vazia até o fim da partida.
- Curto: remove uma peça de adversário que não encosta numa base.
- Ponte: liga uma peça sua, por cima de uma peça adversária, a uma casa vazia.

Especificação: SPEC/2026-11-24-cartas-especiais.md.

## Painel de administração

A página `/admin` mostra os números do jogo (jogadores, partidas e Fagulhas em circulação), os jogadores do maior rating para o menor e a lista de ajustes de saldo (quem ajustou, em qual jogador, valor e horário). Pelo formulário da página, o administrador soma ou tira Fagulhas de um jogador; o saldo nunca fica negativo e um ajuste de 0 é recusado. A página funciona no celular e sem HTMX.

O administrador é o jogador cujo **apelido** está na variável `ADMIN_USUARIO` (sem diferenciar maiúsculas). Com a variável vazia, ninguém entra. Quem não é o administrador vê só "Acesso restrito".

- **No computador:** coloque `ADMIN_USUARIO=luma_dev` no `.env`, reinicie o servidor, escolha `luma_dev` em **Demo como** e abra `/admin`.
- **No Render:** o painel fica **desligado** (`ADMIN_USUARIO` vazio). Veja a limitação abaixo.

**Limitação desta versão: o painel só deve ser ligado quando existir login real.** A proteção é só pelo apelido, e o site publicado hoje não tem login: só os perfis de **Demo como**. Em 28/11/2026, com `ADMIN_USUARIO=voltz_br` no Render, qualquer visitante abria o `/admin` sem login e conseguia mudar o saldo dos jogadores. Por isso, no Render, `ADMIN_USUARIO` fica vazio e todo visitante vê "Acesso restrito".

- Nunca use um perfil de demonstração como administrador fora do computador: quem abre o site sem login já é `voltz_br`, e qualquer visitante troca para `luma_dev` em **Demo como**.
- O painel pode ser ligado quando o site tiver login de verdade, por exemplo o [login com Google](#login-com-google) configurado no Render, com `ADMIN_USUARIO` igual ao apelido da conta de quem administra (o apelido vem do nome da conta, como "Leidiane Santos" → `leidiane_santos`, e aparece no **Perfil**). Mesmo assim fica um risco: como o banco é recriado a cada reinício, o apelido fica com quem entrar primeiro com aquele nome. O caminho seguro, previsto em [Próximos passos](#próximos-passos), é definir o administrador pelo e-mail da conta.

Especificação: SPEC/2026-11-26-painel-administracao.md. Plano e tarefas em `specs/015-painel-administracao/`.

## Campeonatos

Campeonatos de pontos corridos, com até 16 inscritos. Cada um tem um período (início e fim), um número de partidas que contam por jogador e um prêmio para o pódio.

- **Criar (administrador):** no `/admin`, seção **Campeonatos**, informe o nome, o início, o fim, as partidas que contam (de 1 a 10, padrão 3) e as vagas (de 2 a 16).
- **Inscrever-se (qualquer jogador):** em `/campeonatos` (links no início e no ranking) ou na página do campeonato, até o dia anterior ao início.
- **Jogar:** do início ao fim, contam as primeiras partidas de cada inscrito, pela hora em que terminaram. A página do campeonato mostra a classificação: mais pontos na frente; no empate, mais 1º lugares e depois quem se inscreveu antes.
- **Encerrar e premiar (administrador):** a partir do dia seguinte ao fim, o botão **Encerrar e premiar** no `/admin` paga uma vez só: 1º lugar ganha o avatar exclusivo **Coroa** e 300 Fagulhas, 2º ganha 150 e 3º ganha 75. As Fagulhas do prêmio não contam no limite diário de 400. Só recebe quem jogou pelo menos 1 partida no campeonato.

**No computador:** com `ADMIN_USUARIO=luma_dev` no `.env`, escolha `luma_dev` em **Demo como**, crie o campeonato no `/admin` com o início a partir de amanhã e inscreva os perfis de demonstração em `/campeonatos`. As partidas só contam a partir do início, e o encerramento só a partir do dia seguinte ao fim; para ver o ciclo inteiro sem esperar, os testes usam datas fixas (`tests/test_admin_campeonatos.py`).

**Limitações desta versão:**

- **No site publicado não há campeonatos.** Criar e encerrar dependem do painel `/admin`, que fica desligado no Render até existir login real (veja [Painel de administração](#painel-de-administração)).
- Mesmo com o painel ligado, os campeonatos do Render sumiriam a cada reinício: o banco do plano gratuito é recriado com `--recriar` (veja [Publicação (Render)](#publicação-render)).
- Sem login, quem se inscreve é o perfil da sessão (`voltz_br` ou `luma_dev`).
- Não há chaves eliminatórias nem partidas com 4 pessoas de verdade; o encerramento é feito à mão pelo administrador.

Especificação: SPEC/2026-11-29-campeonatos.md. Plano e tarefas em `specs/016-campeonatos/`.

## Stack
| Camada | Tecnologia |
| --- | --- |
| Linguagem | Python 3.12+ (gerenciado com o `uv`) |
| Servidor web | Starlette, servido pelo Uvicorn |
| Telas | HTML gerado no servidor com Jinja2, CSS próprio e HTMX (o único JavaScript, carregado pronto) |
| Dados | SQLAlchemy 2 com migrações Alembic; SQLite por padrão, PostgreSQL opcional, ou dados em memória |
| Qualidade | pytest, ruff e mypy (modo estrito) |

## Como rodar (Windows)

1. Instale o **uv** no PowerShell (ele também instala o Python certo se precisar):
   ```powershell
   powershell -ExecutionPolicy ByPass -c "irm https://astral.sh/uv/install.ps1 | iex"
   ```
   Feche e abra o terminal depois.
2. Na pasta do projeto, instale as dependências e crie o `.env`:
   ```powershell
   uv sync
   Copy-Item .env.example .env
   ```
3. Crie o banco e carregue os dados de exemplo (o `.env` já aponta para `sqlite:///circuitcrash.db`):
   ```powershell
   uv run python -m circuitcrash.dados.carga
   ```
4. Suba o servidor e abra <http://127.0.0.1:8000>:
   ```powershell
   uv run python -m circuitcrash
   ```

Se o `uv` der erro de certificado (`invalid peer certificate: UnknownIssuer`), algum antivírus ou proxy está inspecionando o HTTPS: rode `$env:UV_SYSTEM_CERTS = "1"` antes dos comandos.

### Banco de dados
| Para | Comando |
| --- | --- |
| Criar ou atualizar as tabelas | `uv run alembic upgrade head` |
| Carregar os dados de exemplo (só se o banco estiver vazio) | `uv run python -m circuitcrash.dados.carga` |
| Apagar tudo e recarregar o exemplo (antes de apresentar) | `uv run python -m circuitcrash.dados.carga --recriar` |
| Usar só dados em memória | deixe `DATABASE_URL=` vazio no `.env` |

Para usar **PostgreSQL**: `uv sync --extra postgres`, suba o banco (por exemplo, `docker run -d -p 5432:5432 -e POSTGRES_PASSWORD=senha -e POSTGRES_DB=circuitcrash postgres:17`) e troque no `.env`: `DATABASE_URL=postgresql://postgres:senha@localhost:5432/circuitcrash`. Os mesmos comandos de carga funcionam.

No Linux ou macOS os comandos são os mesmos; o uv se instala com `curl -LsSf https://astral.sh/uv/install.sh | sh`.

### Testar no celular
Com o celular e o computador na mesma rede Wi-Fi:
```powershell
$env:HOST = "0.0.0.0"; uv run python -m circuitcrash
```
Descubra o IP do computador com `ipconfig` e abra `http://<ip>:8000` no celular. Se o Windows perguntar sobre o firewall, permita em redes privadas.

### Login com Google
Sem as credenciais no `.env`, o botão **Entrar com Google** não aparece e o site funciona só com os perfis de demonstração. Para ligar o login (spec `specs/008-login-google/`):
1. Em <https://console.cloud.google.com>, crie (ou escolha) um projeto.
2. Em **APIs e serviços → Tela de consentimento OAuth**, escolha **Externo**, preencha o nome do app e os e-mails de contato, e em **Usuários de teste** adicione o e-mail de cada pessoa que vai entrar (em modo de teste, só elas conseguem).
3. Em **APIs e serviços → Credenciais → Criar credenciais → ID do cliente OAuth**, escolha **Aplicativo da Web** e cadastre em **URIs de redirecionamento autorizados**:
   - `http://127.0.0.1:8000/auth/google/retorno` (local)
   - `https://circuitcrash.onrender.com/auth/google/retorno` (publicado)
4. Copie o ID do cliente e a chave secreta para o `.env` (`GOOGLE_CLIENT_ID` e `GOOGLE_CLIENT_SECRET`) e reinicie o servidor. Abra pelo endereço `http://127.0.0.1:8000` (não `localhost`), igual ao cadastrado.
5. No Render, preencha as mesmas duas variáveis em **Environment** (o `render.yaml` já as declara sem valor). Nunca coloque os valores no repositório nem no chat; se a chave vazar, gere outra no Console.

Na versão publicada, o banco volta ao exemplo a cada reinício, então os perfis criados pelo Google somem quando o serviço dorme.

## Servidor MCP
O servidor [MCP](https://modelcontextprotocol.io) (Model Context Protocol) `circuitcrash` deixa um agente de IA, como o Claude Code, operar o CircuitCrash: consultar o ranking e jogar a partida de demonstração como um jogador. No fim da partida, Fagulhas e rating são gravados como no site. Ele usa o mesmo banco do site (`DATABASE_URL` do `.env`) e, sem banco, os dados de exemplo em memória. Specs em `specs/011-servidores-mcp/` e `specs/012-mcp-publico/` (servidor público).

| Tool | Tipo | Quando o agente usa |
| --- | --- | --- |
| `ver_ranking(limite)` | leitura | classificação, do maior rating para o menor (padrão 10, máximo 50) |
| `posicao_do_jogador(apelido)` | leitura | posição e rating de um jogador, ou quantas partidas faltam para um provisório entrar |
| `ver_partida(partida_id)` | leitura | placar, mão, casas ocupadas e jogadas válidas, antes de cada jogada |
| `iniciar_partida(apelido)` | escrita | começar a partida de demonstração jogando como esse jogador; devolve o `partida_id` |
| `jogar_peca(peca, giros, linha, coluna, partida_id)` | escrita | colocar uma peça da mão, girada, numa casa ligada ao circuito |
| `passar_vez(partida_id)` | escrita | quando não há jogada útil |

O `partida_id` identifica a partida entre uma chamada e outra (o protocolo MCP não guarda sessão). No servidor local ele é opcional: vazio, vale a última partida iniciada.

O `.mcp.json` liga o servidor, e o `.claude/settings.json` (versionado) põe as tools de leitura em `allow` (sem perguntar) e as de escrita em `ask` (o Claude Code pede licença a cada jogada).

Para usar no Claude Code:
1. Rode `uv sync` e, se for usar o banco, faça a carga do exemplo como em **Como rodar**.
2. Abra o Claude Code na pasta do projeto e aceite a confiança na pasta e o servidor `circuitcrash`. Sem aceitar a confiança, o Claude Code ignora o `allow` do projeto e pergunta também nas leituras.
3. Confira com `/mcp` e peça, por exemplo: "jogue uma partida do CircuitCrash como luma_dev e me diga quanto o rating e as Fagulhas mudaram". Depois confira em `/perfil` como `luma_dev`.

### Servidor público (sem instalar nada)
O site publicado também serve o MCP em **`https://circuitcrash.onrender.com/mcp`** (Streamable HTTP). Qualquer pessoa conecta o próprio agente sem clonar o repositório. No Claude Code:

```bash
claude mcp add --transport http circuitcrash https://circuitcrash.onrender.com/mcp
```

Depois confira com `/mcp` e peça, por exemplo, "quem lidera o ranking do CircuitCrash?" ou "jogue uma partida do CircuitCrash como luma_dev". Outros clientes compatíveis com MCP remoto (como os conectores personalizados do Claude) usam o mesmo endereço.

Diferenças em relação ao servidor local:
- **Não grava:** no fim da partida, colocação, Fagulhas e rating são calculados e mostrados (`gravado: false`), mas o perfil do jogador não muda. Sem login no MCP, gravar deixaria qualquer pessoa mudar o rating de qualquer jogador.
- **`partida_id` obrigatório** nas tools da partida, para cada pessoa jogar a sua. Uma partida parada por 30 minutos é descartada, e um reinício do Render apaga as partidas em andamento.
- **Permissões são de quem conecta:** o `allow`/`ask` versionado vale só dentro desta pasta. Para repetir em outro projeto, ponha as três tools de leitura em `permissions.allow` e as três de escrita em `permissions.ask` do seu `settings.json`, com o prefixo `mcp__circuitcrash__`.
- O plano gratuito do Render dorme sem uso: a primeira conexão pode levar perto de um minuto.

### Rodar à mão
Servidor local (fica esperando mensagens MCP na entrada padrão): `uv run circuitcrash-mcp`. O público sobe junto com o site (`uv run python -m circuitcrash`), em `http://127.0.0.1:8000/mcp`.

O registro do agente usando o servidor, com as tools escolhidas, os erros e a análise da tríade, está em [`diario/2026-10-08.md`](diario/2026-10-08.md).

## Publicação (Render)
O serviço é descrito no `render.yaml` (spec `specs/004-publicacao/`). Um push na `main` publica a versão nova sozinho. A cada início, a carga roda com `--recriar` antes do servidor subir, então a demonstração sempre começa com os dados de exemplo; trocas de avatar somem quando o serviço reinicia ou dorme.

Para refazer a publicação do zero:
1. Entre em <https://dashboard.render.com> com a conta do GitHub e dê acesso ao repositório `dsai-ap1-circuitcrash`.
2. Clique em **New** → **Blueprint**, escolha o repositório e a branch `main`. O Render lê o `render.yaml` e mostra o Web Service `circuitcrash` (plano free).
3. Confirme em **Deploy Blueprint**. A `SECRET_KEY` é gerada pelo Render e quase todas as outras estão no `render.yaml`. O Render pede para digitar só as que não podem ficar no repositório: `GOOGLE_CLIENT_ID` e `GOOGLE_CLIENT_SECRET` (veja [Login com Google](#login-com-google)) e `ADMIN_USUARIO` (veja [Painel de administração](#painel-de-administração)). Elas podem ficar em branco e ser preenchidas depois em **Environment**.
4. Acompanhe o log do deploy até aparecer o servidor no ar (o build leva alguns minutos). Se o build falhar por causa do `PYTHON_VERSION`, troque no `render.yaml` por uma versão disponível a partir da 3.12.
5. Abra a URL que o Render mostra no topo da página do serviço e confira `/health`, que deve responder `{"status":"ok"}`. Depois navegue por início, partida, perfil, loja, ranking e regras, no computador e no celular.
6. Se a URL mudar, atualize o link **Jogue online** no começo deste README.

Para voltar ao estado inicial antes de apresentar, reinicie o serviço pelo painel do Render (**Restart service**) ou faça um novo deploy.

O painel de administração fica desligado no Render (`ADMIN_USUARIO` vazio) enquanto o site não tiver login real; veja a limitação em [Painel de administração](#painel-de-administração). Nunca preencha `ADMIN_USUARIO` com `voltz_br` ou `luma_dev`. Para ligar depois que o [login com Google](#login-com-google) estiver configurado no serviço: entre no site com a sua conta Google e anote o apelido que aparece no **Perfil**. No painel do Render, abra o serviço `circuitcrash` → **Environment** → **Add Environment Variable**, crie `ADMIN_USUARIO` com esse apelido e salve escolhendo a opção que faz o deploy. Depois do deploy, entre de novo com o Google e abra `/admin`. Para conferir que está protegido, abra `/admin` numa janela anônima: deve aparecer "Acesso restrito".

## Qualidade
```powershell
uv run pytest
uv run ruff check
uv run ruff format --check
uv run mypy
```

## Como o projeto está organizado
| Pasta | O que tem |
| --- | --- |
| `src/circuitcrash/domain/` | Regras do jogo e da loja, em Python puro |
| `src/circuitcrash/dados/` | Contrato `Repositorio`, versão em memória (`memoria.py`) e com banco (`sql.py`, `tabelas.py`, `carga.py`) |
| `migracoes/` | Migrações do banco (Alembic) |
| `src/circuitcrash/mcps/` | Servidor MCP: consultas de ranking e partida jogada pelo agente |
| `src/circuitcrash/login/` | Conversa com o Google no login (OpenID Connect com PKCE, só biblioteca padrão) |
| `src/circuitcrash/web/` | Templates Jinja2, CSS e conversão do estado para a tela |
| `src/circuitcrash/app.py` | Rotas |
| `SPEC/` | Uma spec por funcionalidade, com data: o quê e por quê, critérios de aceitação e fora do escopo |
| `specs/` | Spec, plan e tasks de cada funcionalidade (Spec Kit) |
| `.specify/memory/constitution.md` | Regras do projeto |
| `docs/banco-de-dados.md` | Guia para ligar o banco de dados |
| `diario/` | Diário dos exercícios (servidor MCP, loop) |
| `loop/` | Loop da contagem de linhas: `PROMPT.md` do agente, permissões da volta, porteiro `conferir.py` e `ESTADO.md` das voltas |
| `prompts/sessoes/` | Exportações das sessões com o agente de IA |

## Demonstração
- No cabeçalho, **Demo como** alterna entre `voltz_br` (veterano, com avatar) e `luma_dev` (usuário novo, sem avatar).
- Na partida, toque numa casa vazia ao lado do seu circuito para colocar a peça selecionada, ou numa peça do tabuleiro para girá-la. Dica: a curva da mão colocada à direita da sua peça em T liga você à fonte e captura a bateria.
- Com o banco, compras e trocas de avatar continuam depois de reiniciar o servidor. Para voltar ao estado inicial, rode a carga com `--recriar`. Sem banco (`DATABASE_URL` vazio), reiniciar volta tudo ao início.
- As missões do dia são carregadas para a data da carga: rode `--recriar` no dia da apresentação.
- No fim da partida (12 rodadas), o resultado fica gravado: o jogador ganha Fagulhas pela colocação (1º +40, 2º +25, 3º +15, 4º +10, até 400 por dia), o rating muda pelo Elo, e a partida aparece no topo do perfil. Para chegar rápido ao fim, passe a vez 7 vezes: "Você" fica em 3º (+15 Fagulhas). Spec em `specs/006-partidas-gravadas/`.

## Próximos passos
Funcionalidades planejadas em 05/10 que ficaram para depois da entrega por falta de tempo. Cada uma vai seguir o mesmo fluxo: spec, plano e tarefas em `specs/NNN-nome/` e spec datada em `SPEC/`, antes do código.

| # | Funcionalidade | O que entrega | Base que já existe |
| --- | --- | --- | --- |
| 2 | **Cartas especiais** | As três cartas que a tela de regras já descreve: **Isolante** (bloqueia uma casa vazia), **Ponte** (passa por cima de outro circuito) e **Curto** (remove uma peça adversária que não encosta numa base), uma de cada por jogador, com a regra de não girar a mesma peça duas rodadas seguidas | Regras do tabuleiro em `domain/tabuleiro.py` e a tela da partida |
| 4 | **Missões e conquistas com progresso real** | As missões do dia e as conquistas avançam com as partidas jogadas, renovam a cada dia e pagam a recompensa em Fagulhas ao serem concluídas, respeitando o limite diário | Tabelas `missoes`, `progresso_missoes`, `conquistas` e `progresso_conquistas` (spec 002) e as partidas gravadas (spec 006) |
| 5 | **Painel de administração** (primeira versão pronta, spec 015) | Falta: telas para cadastrar e editar avatares, missões e jogadores, e definir os administradores pelo e-mail do Google em vez do apelido | O painel `/admin` com números, jogadores e ajuste de Fagulhas (spec 015) e o login com Google (spec 008) |
| 6 | **Campeonatos** (primeira versão pronta, spec 016) | Falta: chaves eliminatórias com partidas de 4 pessoas de verdade (multijogador), campeonatos no site publicado (depende do login real e de um banco que não seja recriado a cada reinício) e encerramento automático no fim do período | Campeonatos de pontos corridos com inscrição, classificação e prêmios (spec 016), partidas gravadas (spec 006) e o avatar exclusivo Coroa |

Hoje, na partida de demonstração, as cartas especiais aparecem só na tela de regras, e as missões e conquistas do perfil mostram o progresso dos dados de exemplo.

## Fluxo de trabalho
Cada funcionalidade nasce como `spec.md` → `plan.md` → `tasks.md` em `specs/NNN-nome/`, numa branch com o mesmo nome, e entra na `main` por Pull Request revisado pelo outro membro da dupla. A partir de 05/10, cada funcionalidade também tem uma spec datada em `SPEC/AAAA-MM-DD-nome.md`, commitada antes do código. Detalhes em `AGENTS.md`.

## Ferramentas e modelos de IA
| Ferramenta | Modelo | Para quê |
| --- | --- | --- |
| Claude Code (CLI da Anthropic) | Claude Opus 5.5 (`claude-opus-5-5`) | Specs, planos, tarefas, código, testes e documentação, sempre revisados pela dupla |
| Claude (app claude.ai, sessão de 01 a 05/10) | Claude Opus 5.5 | Telas de referência, cronograma, constituição e código inicial da spec 001 |

- O fluxo segue o **Spec Kit**: constituição em `.specify/memory/constitution.md` e `spec.md` → `plan.md` → `tasks.md` antes de qualquer código.
- As instruções para o agente ficam em `AGENTS.md` (o `CLAUDE.md` só aponta para ele), e a skill `/commit` (`.claude/skills/commit/SKILL.md`) roda os checks antes de cada commit.
- Todo commit diz quem ajudou e qual spec cumpre, nos trailers `Agent:` (ex.: `claude-code/claude-opus-5-5`) e `Spec:` (caminho da spec, ou `nenhuma`).
- As sessões exportadas do Claude Code estão em `prompts/sessoes/`.

## Contagem de linhas
Contado em 30/11/2026, às 19:05, com o [cloc](https://github.com/AlDanial/cloc) 2.10 e o comando do enunciado da AP1, que exclui `prompts/`, dependências, arquivos de lock e Markdown, JSON, YAML, CSV, Text e SVG:

```bash
cloc . --vcs=git   --exclude-dir=node_modules,vendor,dist,build,prompts   --exclude-lang=Markdown,JSON,YAML,CSV,Text,SVG   --not-match-f='(lock|\.min\.)'
```

Os testes aparecem separados: a tabela de código usa o mesmo comando com `tests` a mais em `--exclude-dir`, e a de testes roda o mesmo filtro só na pasta `tests`.

| Parte | Linhas de código |
| --- | --- |
| Código (sem `tests/`) | 4.436 |
| Testes (`tests/`) | 2.581 |
| **Total** | **7.017** |

### Código
```
-------------------------------------------------------------------------------
Language                     files          blank        comment           code
-------------------------------------------------------------------------------
Python                          27            752            315           3375
HTML                            12             23              0            622
CSS                              1             20             13            338
TOML                             1              9              0             51
INI                              1              9              0             33
Mako                             1              7              0             17
-------------------------------------------------------------------------------
SUM:                            43            820            328           4436
-------------------------------------------------------------------------------
```

### Testes
```
-------------------------------------------------------------------------------
Language                     files          blank        comment           code
-------------------------------------------------------------------------------
Python                          28           1032            163           2581
-------------------------------------------------------------------------------
SUM:                            28           1032            163           2581
-------------------------------------------------------------------------------
```
