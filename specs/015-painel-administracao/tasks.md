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
- [ ] T008 `admin.html` e CSS em `app.css` funcionando a 390 px de largura e sem HTMX.

## Fase 4: Fechamento

- [ ] T009 Verificações completas: `ruff format`, `ruff check`, `mypy src`, `pytest`, cobertura de pelo menos 70% nas linhas do diff, duplicação (`jscpd`) de até 5% e `gitleaks` sem segredos.
- [ ] T010 README (painel pronto e a variável `ADMIN_USUARIO`) e Render com `ADMIN_USUARIO` definida.

## Dependências

Fase 1 → Fase 2 → Fase 3 → Fase 4. T009 roda depois de T008; T010 por último.
