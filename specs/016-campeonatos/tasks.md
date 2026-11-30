# Tarefas: Campeonatos

*Spec:* SPEC/2026-11-29-campeonatos.md
*Plano:* specs/016-campeonatos/plan.md

Cada tarefa vira uma branch, um PR e commits pequenos, com os trailers do `CLAUDE.md` (`Spec: SPEC/2026-11-29-campeonatos.md`). Em cada tarefa, o teste vem antes do código. Os testes do repositório usam a fixture `repo` e rodam na memória e no SQL. Os casos de teste (CT) estão na spec.

## Fase 1: Domínio (`domain/campeonato.py`, Python puro)

- [x] T001 `Campeonato` e `criar_campeonato`: nome não vazio, fim não antes do início, vagas de 2 a 16, partidas de 1 a 10 (CT-01 e CT-02). Teste em `tests/domain/test_campeonato.py` (PR #43).
- [x] T002 `validar_inscricao`: inscrição repetida, vagas esgotadas e inscrição a partir do dia do início (CT-04 a CT-07) (PR #44).
- [x] T003 `PartidaDoCampeonato` e `classificacao`: período, só inscritos, primeiras partidas até o limite, soma dos pontos e desempate (CT-08 a CT-11) (PR #45).
- [x] T004 `premios` e `validar_encerramento`: Coroa e Fagulhas do pódio, campeão que já tem a Coroa, só quem jogou e encerramento só depois do fim (CT-12, CT-13, CT-15 e CT-17) (PR #46).

## Fase 2: Dados (`dados/`)

- [x] T005 Contrato `Repositorio` e `RepositorioMemoria`: campeonatos, inscrições, partidas com data e hora de término (relógio `agora` injetável) e `encerrar_campeonato` que paga uma vez só (CT-14 e CT-16). Combinar com o parceiro antes de mudar o contrato (PR #47). A declaração no contrato ficou para o T006: com os métodos no contrato e ainda sem o SQL, o `mypy src` falharia.
- [x] T006 `RepositorioSQL`, tabelas `campeonatos` e `inscricoes_campeonato` e migração 0003, com os mesmos testes da T005 (PR #48). Também declara os 7 métodos no contrato e faz o `--recriar` apagar os campeonatos.

## Fase 3: Telas (`app.py` e `web/`)

- [x] T007 `/admin`: seção "Campeonatos" para criar e para encerrar e premiar; 403 para quem não é administrador (CT-03, CT-12 a CT-14) (PR #49).
- [x] T008 `GET /campeonatos` com a lista e `POST /campeonatos/{id}/inscrever` com aviso de sucesso ou erro (PR #50).
- [x] T009 `GET /campeonatos/{id}` com os dados do campeonato e a tabela de classificação; links nas páginas de ranking e de início (PR #51).
- [x] T010 Teste no Chrome a 390 px e sem HTMX (como `tests/test_tela_admin.py`), mais a conferência visual registrada aqui (CT-18).
  - Teste automático: `tests/test_tela_campeonatos.py` sobe o app com dados em memória (um campeonato em andamento com 5 inscritos e partidas, um com nome comprido e inscrições abertas e um já terminado) e abre as telas no Chrome a 390 px, com a rede externa bloqueada. Confere que nada rola para o lado e que as tabelas cabem inteiras em: `/campeonatos`, a página do campeonato com a classificação, a inscrição pelo botão, o 404, a seção Campeonatos do `/admin`, criar pelo formulário e encerrar pelo botão. As telas já estavam prontas desde T007 a T009, então o teste passou de primeira; para provar que ele pega problema, a linha de período e inscritos foi impedida de quebrar (`white-space: nowrap`): as páginas foram a 396 px e 4 dos 7 testes falharam. A mudança foi desfeita.
  - Conferência visual em 30/11/2026, no Chrome a 390 × 844 px: prints da lista, da classificação, do aviso de inscrição e da seção Campeonatos do admin. As quatro telas ficaram com 390 px; o nome comprido quebra em duas linhas, a linha de quem vê aparece destacada e o aviso cabe inteiro.
  - Observação: o botão "Encerrar e premiar" aparecia também nos campeonatos em andamento (o servidor recusava com mensagem clara). Resolvido depois: o `/admin` só mostra o botão em "Aguardando encerramento"; nos outros estados aparece o nome do estado. A recusa no servidor continua valendo.

## Fase 4: Fechamento

- [x] T011 Verificações completas: `ruff format`, `ruff check`, `mypy src`, `pytest`, cobertura de pelo menos 70% do diff, `jscpd` até 5% e `gitleaks` sem segredos.
  - Rodadas uma vez em 30/11/2026, sobre a `main` em `3770566` (depois do PR #52), sem mudar o projeto. O "diff" é tudo o que os campeonatos mudaram: de `bb0c94e` (merge do PR #42, antes do primeiro código) até a `main`.
  - `uv run ruff format`: 130 files left unchanged. `uv run ruff check`: All checks passed!. `uv run mypy src`: Success, 29 source files.
  - `pytest`: 602 passed, nenhum pulado (os testes de tela rodaram no Chrome). Cobertura geral de `src/`: 96%; `domain/campeonato.py`: 100%.
  - Cobertura do diff: **99%** (318 linhas de Python em `src/`, 2 sem teste), com `uv run --with pytest-cov --with diff-cover pytest --cov=src/circuitcrash --cov-report=xml:coverage.xml` e `diff-cover coverage.xml --compare-branch=bb0c94e --fail-under=70`. As 2 linhas são proteções: dois cliques simultâneos em "Encerrar" (`app.py:292`; o clique repetido comum é barrado antes e tem teste) e um campeonato sem id na lista (`app.py:310`, só para o mypy). A migração 0003 (`migracoes/`) fica fora da conta; ela foi conferida no T006 comparando o banco migrado com `tabelas.py`.
  - Duplicação: **1,28%** (120 de 9.385 linhas) com `npx jscpd@4.0.5 src tests --threshold 5`. Nenhum trecho repetido no código dos campeonatos em `src/`; 7 dos 10 trechos são as fixtures de banco e de servidor copiadas entre os testes dos campeonatos (`test_admin_campeonatos.py`, `test_campeonatos_pagina.py`, `test_campeonato_detalhe.py`, `test_tela_campeonatos.py` e `test_tela_admin.py`). Dá para juntá-las no `conftest.py` numa limpeza futura.
  - Segredos: **nenhum**, com `gitleaks git --redact` 8.21.2 (o mesmo executável oficial da spec 015, checksum conferido), nos commits dos campeonatos (`--log-opts=bb0c94e..HEAD`) e no histórico inteiro (`--log-opts=--all`).
- [x] T012 README: seção dos campeonatos (como criar no computador e a limitação no Render) e linha 6 de "Próximos passos".
  - README com a seção "Campeonatos" (criar, inscrever-se, jogar, encerrar e premiar; como testar no computador; limitações: sem campeonatos no site publicado enquanto o `/admin` estiver desligado, banco do Render recriado a cada reinício, inscrição pelo perfil da sessão, sem chaves eliminatórias), a menção no começo e a linha 6 de "Próximos passos" com o que ainda falta.

## Dependências

Fase 1 → Fase 2 → Fase 3 → Fase 4. T003 depende de T001; T004 depende de T003; T006 depende de T005; T007 a T009 dependem de T006.
