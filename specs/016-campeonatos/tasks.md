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
- [ ] T010 Teste no Chrome a 390 px e sem HTMX (como `tests/test_tela_admin.py`), mais a conferência visual registrada aqui (CT-18).

## Fase 4: Fechamento

- [ ] T011 Verificações completas: `ruff format`, `ruff check`, `mypy src`, `pytest`, cobertura de pelo menos 70% do diff, `jscpd` até 5% e `gitleaks` sem segredos.
- [ ] T012 README: seção dos campeonatos (como criar no computador e a limitação no Render) e linha 6 de "Próximos passos".

## Dependências

Fase 1 → Fase 2 → Fase 3 → Fase 4. T003 depende de T001; T004 depende de T003; T006 depende de T005; T007 a T009 dependem de T006.
