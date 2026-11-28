# Tarefas: Painel de administração

*Spec:* SPEC/2026-11-26-painel-administracao.md
*Plano:* specs/015-painel-administracao/plan.md

Cada tarefa vira uma branch, um PR e commits pequenos, com os trailers Agent:, Spec: e Co-Authored-By:. Em cada tarefa, o teste vem antes do código. Os testes do repositório usam a fixture `repo` e rodam na memória e no SQL.

## Fase 1: Domínio (`domain/admin.py`, Python puro)

- [x] T001 `ajustar_saldo(saldo_atual, valor)`: soma ou subtrai Fagulhas e recusa saldo negativo (PR #23).
- [x] T002 `eh_admin(nome, admin_usuario)` e `AcaoAdmin` (quem, jogador, valor e horário vindo de fora) (PR #24).
- [x] T003 `resumo(saldos, total_partidas)`: total de jogadores, de partidas e de Fagulhas em circulação (PR #25).

## Fase 2: Dados (`dados/`)

- [x] T004 `RepositorioMemoria`: `ajustar_fagulhas` e `acoes_admin` (PR #26).
- [x] T005 `RepositorioSQL`: `ajustar_fagulhas` e `acoes_admin`, com a tabela `acoes_admin` (migração 0002) (PR #27).

## Fase 3: Tela (`app.py` e `web/`)

- [x] T006 `GET /admin`: números do jogo, jogadores do maior rating para o menor e lista de ações; quem não é admin recebe 403 e "Acesso restrito" (PR #30). Antes, o contrato `Repositorio` passou a declarar `ajustar_fagulhas`, `acoes_admin` (PR #28) e `total_partidas` (PR #29).
- [x] T007 `POST /admin/ajuste`: ajusta o saldo e registra a ação; recusa saldo negativo, valor que não é inteiro, valor 0 e jogador inexistente, com mensagem clara (PR #31).
- [x] T008 `admin.html` e CSS em `app.css` funcionando a 390 px de largura e sem HTMX.
  - Teste automático: `tests/test_tela_admin.py` abre o `/admin` no Chrome pelo Playwright (`playwright` no grupo `dev`), a 390 px e com toda a rede externa bloqueada (sem HTMX e sem fontes). Confere que a página não rola para o lado e que as tabelas cabem inteiras na visão do admin, no "Acesso restrito", depois de um ajuste pelo formulário (aviso de sucesso) e num ajuste recusado (aviso de erro). Sem Chrome na máquina, os testes são pulados. A tela já estava pronta desde T006 e T007, então o teste passou de primeira; para provar que ele pega problema, os três cartões de números foram forçados lado a lado (`repeat(3, 150px)`): a página foi a 490 px e 3 dos 4 testes falharam. A mudança foi desfeita.
  - Conferência visual em 28/11/2026, no Chrome 158 a 390 × 844 px: prints do painel do admin, do "Acesso restrito" e do aviso depois de ajustar +50 no `kai_k`. As três telas ficaram com 390 px de largura; números, formulário, tabelas e aviso aparecem inteiros, e a barra de navegação inferior mostra os quatro itens.

## Fase 4: Fechamento

- [x] T009 Verificações completas: `ruff format`, `ruff check`, `mypy src`, `pytest`, cobertura de pelo menos 70% nas linhas do diff, duplicação (`jscpd`) de até 5% e `gitleaks` sem segredos.
  - Rodadas uma vez em 28/11/2026, sobre a `main` em `906a1ed` (depois do PR #33), sem mudar o projeto. O "diff" é tudo o que a spec 015 mudou: de `882ecda` (merge do PR #22, antes do primeiro código) até a `main`.
  - `uv run ruff format`: 112 files left unchanged. `uv run ruff check`: All checks passed!. `uv run mypy src`: Success, 28 source files.
  - `pytest`: 397 passed, nenhum pulado (os 4 de `test_tela_admin.py` rodaram no Chrome). Cobertura geral de `src/`: 96%.
  - Cobertura do diff: **100%** (106 linhas de Python em `src/`, nenhuma sem teste), com `uv run --with pytest-cov --with diff-cover pytest --cov=src/circuitcrash --cov-report=xml:coverage.xml` e `diff-cover coverage.xml --compare-branch=882ecda --fail-under=70`. A migração 0002 (`migracoes/`) fica fora dessa conta.
  - Duplicação: **0,32%** (23 de 7.205 linhas) com `npx jscpd@4.0.5 src tests --threshold 5`. Os 3 trechos repetidos são anteriores à spec 015 (testes do MCP, `inicio.html`/`perfil.html` e `loja.py`); nenhum está nos arquivos do painel.
  - Segredos: **nenhum**, com `gitleaks git --redact` 8.21.2 (executável oficial das releases do GitHub, checksum conferido), nos commits da spec 015 (`--log-opts=882ecda..HEAD`, 12 commits sem os merges) e no histórico inteiro (`--log-opts=--all`, 103 commits).
- [x] T010 README (painel pronto e a variável `ADMIN_USUARIO`) e Render com `ADMIN_USUARIO` definida.
  - Repositório (PR #35): README com a seção "Painel de administração", o passo a passo do Render e a linha 5 de "Próximos passos" com o que ainda falta; `ADMIN_USUARIO` no `.env.example` e no `render.yaml` (`sync: false`, o valor é digitado no painel do Render).
  - Render, em 28/11/2026, em `https://circuitcrash-7ohn.onrender.com`: com `ADMIN_USUARIO=voltz_br`, o painel funcionou (ajustes de +10 e -10 na `ninacircuit`), mas **qualquer visitante sem login também abria o `/admin` e mudava saldos**. O site publicado não tem login, só os perfis de **Demo como**, e quem não entra é tratado como `voltz_br`. Um `POST /admin/ajuste` de teste sem login foi aceito (+1 Fagulha para `kai_k`, que some no próximo reinício, quando a carga recria o banco).
  - Decisão: o painel só é ligado quando existir login real. `ADMIN_USUARIO` ficou **vazio** no Render, e um `GET /admin` sem login responde 403 com "Acesso restrito" (conferido no mesmo dia). A limitação e a regra ficaram registradas no README.

## Dependências

Fase 1 → Fase 2 → Fase 3 → Fase 4. T009 roda depois de T008; T010 por último.
