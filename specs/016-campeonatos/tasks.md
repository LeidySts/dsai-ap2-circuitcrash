# Tarefas: Campeonatos

*Spec:* SPEC/2026-11-29-campeonatos.md
*Plano:* specs/016-campeonatos/plan.md

Cada tarefa vira uma branch, um PR e commits pequenos, com os trailers do `CLAUDE.md` (`Spec: SPEC/2026-11-29-campeonatos.md`). Em cada tarefa, o teste vem antes do código. Os testes do repositório usam a fixture `repo` e rodam na memória e no SQL. Os casos de teste (CT) estão na spec.

## Fase 1: Domínio (`domain/campeonato.py`, Python puro)

- [ ] T001 `Campeonato` e `criar_campeonato`: nome não vazio, fim não antes do início, vagas de 2 a 16, partidas de 1 a 10 (CT-01 e CT-02). Teste em `tests/domain/test_campeonato.py`.
- [ ] T002 `validar_inscricao`: inscrição repetida, vagas esgotadas e inscrição a partir do dia do início (CT-04 a CT-07).
- [ ] T003 `PartidaDoCampeonato` e `classificacao`: período, só inscritos, primeiras partidas até o limite, soma dos pontos e desempate (CT-08 a CT-11).
- [ ] T004 `premios` e `validar_encerramento`: Coroa e Fagulhas do pódio, campeão que já tem a Coroa, só quem jogou e encerramento só depois do fim (CT-12, CT-13, CT-15 e CT-17).

## Fase 2: Dados (`dados/`)

- [ ] T005 Contrato `Repositorio` e `RepositorioMemoria`: campeonatos, inscrições, partidas com data e hora de término (relógio `agora` injetável) e `encerrar_campeonato` que paga uma vez só (CT-14 e CT-16). Combinar com o parceiro antes de mudar o contrato.
- [ ] T006 `RepositorioSQL`, tabelas `campeonatos` e `inscricoes_campeonato` e migração 0003, com os mesmos testes da T005.

## Fase 3: Telas (`app.py` e `web/`)

- [ ] T007 `/admin`: seção "Campeonatos" para criar e para encerrar e premiar; 403 para quem não é administrador (CT-03, CT-12 a CT-14).
- [ ] T008 `GET /campeonatos` com a lista e `POST /campeonatos/{id}/inscrever` com aviso de sucesso ou erro.
- [ ] T009 `GET /campeonatos/{id}` com os dados do campeonato e a tabela de classificação; links nas páginas de ranking e de início.
- [x] T010 Teste no Chrome a 390 px e sem HTMX (como `tests/test_tela_admin.py`), mais a conferência visual registrada aqui (CT-18).
  - Teste automático: `tests/test_tela_campeonatos.py` sobe o app com dados em memória (um campeonato em andamento com 5 inscritos e partidas, um com nome comprido e inscrições abertas e um já terminado) e abre as telas no Chrome a 390 px, com a rede externa bloqueada. Confere que nada rola para o lado e que as tabelas cabem inteiras em: `/campeonatos`, a página do campeonato com a classificação, a inscrição pelo botão, o 404, a seção Campeonatos do `/admin`, criar pelo formulário e encerrar pelo botão. As telas já estavam prontas desde T007 a T009, então o teste passou de primeira; para provar que ele pega problema, a linha de período e inscritos foi impedida de quebrar (`white-space: nowrap`): as páginas foram a 396 px e 4 dos 7 testes falharam. A mudança foi desfeita.
  - Conferência visual em 30/11/2026, no Chrome a 390 × 844 px: prints da lista, da classificação, do aviso de inscrição e da seção Campeonatos do admin. As quatro telas ficaram com 390 px; o nome comprido quebra em duas linhas, a linha de quem vê aparece destacada e o aviso cabe inteiro.
  - Observação para depois: o botão "Encerrar e premiar" aparece também nos campeonatos em andamento; o servidor recusa com mensagem clara, mas ele poderia aparecer só em "Aguardando encerramento".

## Fase 4: Fechamento

- [ ] T011 Verificações completas: `ruff format`, `ruff check`, `mypy src`, `pytest`, cobertura de pelo menos 70% do diff, `jscpd` até 5% e `gitleaks` sem segredos.
- [ ] T012 README: seção dos campeonatos (como criar no computador e a limitação no Render) e linha 6 de "Próximos passos".

## Dependências

Fase 1 → Fase 2 → Fase 3 → Fase 4. T003 depende de T001; T004 depende de T003; T006 depende de T005; T007 a T009 dependem de T006.
