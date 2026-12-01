# Tarefas: Jogar contra o computador

*Spec:* SPEC/2026-11-30-bots.md
*Plano:* specs/017-bots/plan.md

Cada tarefa vira uma branch, um PR e um commit feito com a skill `/commit`, com `Spec: SPEC/2026-11-30-bots.md`. Em cada tarefa, o teste vem antes do código e precisa falhar primeiro. Os testes que já existem, da demonstração e do servidor MCP, continuam passando sem mudança.

## Fase 1: Regras para vários jogadores (`domain/tabuleiro.py`)

- [ ] T001 Participantes, vez e uma mão por jogador (`estado.maos`, `estado.mao` continua sendo a do "Você"); a demonstração continua igual.
- [ ] T002 `jogar_na_casa`, `passar` e as cartas para qualquer jogador; ação fora da vez é recusada; a rodada avança quando todos jogaram; +3 para todo participante energizado no fim (CT-03).
- [ ] T003 `nova_partida_contra_bots(niveis, semente)` com o tabuleiro do zero, e `copiar(estado)` leve; mesma semente, mesmo tabuleiro (CT-01 e CT-02 no domínio).

## Fase 2: Os bots (`domain/bots.py`)

- [ ] T004 `Nivel`, `Jogada`, `jogadas_possiveis`, `aplicar`, `distancia` e `jogar_vez_dos_bots`; bateria de partidas só com bots em que nenhuma jogada é inválida (CT-04 e CT-10).
- [ ] T005 Bot fácil: sorteio com semente; mesma semente, mesmas jogadas (CT-05).
- [ ] T006 Bot médio: mais pontos agora, depois menor distância; usa a Ponte quando ela liga à fonte (CT-06, CT-07 e CT-09).
- [ ] T007 Bot difícil: diferença para o líder, corta o circuito de quem está na frente e usa o Isolante contra ele (CT-08 e CT-09).
- [x] T008 Torneio de força com sementes fixas (o nível mais alto vence a maioria) e tempo de um turno do difícil abaixo de 0,2 s (CT-13).
  - Primeiro torneio (8 sementes, 2 jogadores em cantos opostos, cada semente com os lugares trocados): médio × fácil 6 × 1 com 9 empates, difícil × médio 1 × 0 com 15, difícil × fácil 4 × 0 com 12. Quase todos os empates eram 0 a 0.
  - Causas: a distância do T004 ignorava para onde as peças apontam (o bot não via vantagem em girar a ponta do próprio circuito e passava a vez), e o difícil gastava turnos demais atrapalhando o adversário.
  - Ajustes, testados antes num script fora do projeto: a distância passa a contar 1 por giro da ponta do circuito (a base não gira), com os testes de distância do T004 atualizados; o difícil pesa o próprio progresso 2 vezes. Resultado: 12 × 1, 8 × 1 e 10 × 0.
  - Critério do CT-13 ajustado pela autora: contam só as partidas decididas (pelo menos metade das partidas, e o nível mais alto vence a maioria delas). Spec atualizada.
  - Tempo: média de um turno do difícil abaixo de 0,2 s e pior turno abaixo de 0,4 s (folga para a CI), numa partida com 4 jogadores.

## Fase 3: Dados (`dados/`)

- [x] T009 `partidas_no_periodo` só com partidas ranqueadas, na memória e no SQL; a memória guarda o tipo da partida (CT-12). Combinar com o parceiro antes.
  - Feito sem mudar o contrato `Repositorio` (`dados/repositorio.py`), porque o parceiro não podia revisar agora: `PartidaDoCampeonato` (domínio) ganhou `ranqueada` (padrão: sim) e a `classificacao` ignora as casuais. Na memória e no SQL, a mudança é só preencher esse dado (o SQL já guardava o tipo da partida; não precisou de migração). As linhas do parceiro que mudaram ficam apontadas no PR para a revisão dele.

## Fase 4: Telas e fechamento

- [ ] T010 `GET` e `POST /partida/contra-bots`: montar a partida, validar a escolha, os bots jogam depois do "Você" e o fim grava a partida casual, sem rating (CT-01, CT-02, CT-03 e CT-11).
- [ ] T011 Tela da partida: nível de cada bot, jogadores fora da partida, jogadas dos bots em "Últimas jogadas", aviso de que não muda o rating e links no início e na partida.
- [ ] T012 Teste no Chrome a 360 px, sem HTMX, com botões de pelo menos 44 px, e conferência visual registrada aqui (CT-14).
- [ ] T013 Verificações completas: ruff, mypy, pytest, cobertura de pelo menos 70% do diff, jscpd até 5% e gitleaks (CT-15).
- [ ] T014 README (como jogar contra o computador) e a contagem de linhas com o cloc, como o README descreve.

## Dependências

Fase 1 → Fase 2 → Fase 3 → Fase 4. T002 depende de T001; T004 depende de T003; T005 a T007 dependem de T004; T008 depende de T005 a T007; T010 depende de T008 e T009.
