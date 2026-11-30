# Spec: Campeonatos

*Data:* 2026-11-29
*Status:* rascunho
*Autora:* Leidiane Santos dos Santos
*Origem:* item 6 de "Próximos passos" do README (campeonatos)

## Objetivo

Dar aos jogadores um motivo para voltar ao jogo durante alguns dias: um campeonato com período definido, inscrição, tabela de classificação e prêmio para os melhores. O prêmio do campeão é o avatar exclusivo **Coroa**, que já existe na loja e hoje não tem como ser conseguido.

## Decisões principais

Tomadas com a autora em 29/11/2026:

1. **Quem cria:** o administrador, pelo painel `/admin` (spec 015).
2. **Formato:** pontos corridos, com até 16 inscritos. Cada inscrito joga as suas partidas durante o período do campeonato, e a classificação soma os pontos. Funciona com a partida de demonstração de hoje, sem multijogador.
3. **Prêmio:** o campeão ganha a Coroa; 1º, 2º e 3º lugares ganham Fagulhas.

## Regras

### Criar
- O administrador informa: nome, data de início, data de fim, quantas partidas contam por jogador e o limite de inscritos.
- O nome não pode ser vazio. A data de fim não pode ser antes da de início.
- O limite de inscritos vai de 2 a 16.
- Partidas que contam: de 1 a 10. *Padrão provisório: 3.*
- O campeonato começa com as inscrições abertas.

### Inscrever
- Qualquer jogador se inscreve pela página do campeonato, até o dia anterior ao início. *Decisão provisória: quem não se inscreveu antes do início fica de fora.*
- O mesmo jogador não se inscreve duas vezes.
- Com o limite atingido, a inscrição é recusada com mensagem clara.

### Jogar e pontuar
- Contam as partidas gravadas (spec 006) que o inscrito termina entre o início e o fim do campeonato, até o número de partidas que contam. Valem as primeiras, por ordem de término; as seguintes não mudam a tabela.
- Partidas de quem não está inscrito, ou terminadas fora do período, não contam.
- A pontuação do jogador é a soma dos pontos das partidas que contam.

### Classificação
- A tabela vai do maior total de pontos para o menor.
- Desempate, nesta ordem (*decisão provisória*): mais partidas em 1º lugar; depois, quem se inscreveu antes.
- A tabela mostra posição, apelido, partidas jogadas (das que contam) e pontos. Ela aparece durante e depois do campeonato.

### Encerrar e premiar
- Depois da data de fim, o administrador encerra o campeonato pelo `/admin`. *Decisão provisória: o encerramento não é automático.*
- Ao encerrar, os prêmios são pagos uma única vez. Encerrar de novo não paga de novo.
- **1º lugar:** avatar Coroa (entra no inventário) e 300 Fagulhas. **2º lugar:** 150 Fagulhas. **3º lugar:** 75 Fagulhas. *Valores provisórios.*
- As Fagulhas do prêmio não contam para o limite diário de 400 (spec 006).
- Quem já tem a Coroa e for campeão recebe só as Fagulhas.
- Só é premiado quem jogou pelo menos 1 partida no campeonato. Com menos de 3 premiáveis, só eles recebem.

## Requisitos

- FR-001: o administrador cria um campeonato com nome, início, fim, partidas que contam e limite de inscritos; dados inválidos são recusados com mensagem clara.
- FR-002: um jogador se inscreve uma única vez, até o dia anterior ao início, respeitando o limite.
- FR-003: a classificação soma os pontos das primeiras partidas que contam, terminadas dentro do período, e usa o desempate definido.
- FR-004: o administrador encerra o campeonato depois do fim, e os prêmios são pagos uma única vez.
- FR-005: a página `/campeonatos` lista os campeonatos (abertos, em andamento e encerrados), e cada campeonato tem uma página com inscrição e classificação.
- FR-006: só o administrador cria e encerra; quem não é recebe "Acesso restrito" (403), como no painel.
- FR-007: as telas funcionam a 390 px de largura e sem HTMX.
- FR-008: as regras ficam em `domain/`, em Python puro e com a data e a hora vindas de fora (sem relógio dentro das regras).

## Casos de teste

Cada caso vira pelo menos um teste antes do código. Os casos com dados rodam na memória e no SQL (fixture `repo`).

| # | Situação | Resultado esperado |
| --- | --- | --- |
| CT-01 | Admin cria "Copa de Dezembro", 01/12 a 07/12, 3 partidas, 16 vagas | Campeonato criado, com inscrições abertas |
| CT-02 | Nome vazio, fim antes do início, 17 vagas, 1 vaga ou 0 partidas | Recusado, cada um com mensagem clara, e nada é gravado |
| CT-03 | Jogador comum tenta criar ou encerrar | 403 "Acesso restrito", e nada muda |
| CT-04 | Jogador se inscreve antes do início | Aparece na lista de inscritos |
| CT-05 | O mesmo jogador se inscreve de novo | Recusado ("Você já está inscrito") |
| CT-06 | 17º jogador num campeonato de 16 vagas | Recusado ("Inscrições esgotadas") |
| CT-07 | Inscrição no dia do início ou depois | Recusada ("Inscrições encerradas") |
| CT-08 | Inscrito termina 4 partidas no período, com 3 que contam | Só as 3 primeiras somam na tabela |
| CT-09 | Partida terminada antes do início ou depois do fim | Não conta |
| CT-10 | Partida de quem não está inscrito | Não aparece na tabela |
| CT-11 | Dois inscritos empatados em pontos | Fica na frente quem tem mais 1º lugares; persistindo o empate, quem se inscreveu antes |
| CT-12 | Admin encerra depois do fim | 1º ganha Coroa e 300 Fagulhas, 2º 150, 3º 75 |
| CT-13 | Admin tenta encerrar antes do fim | Recusado com mensagem clara |
| CT-14 | Admin encerra duas vezes | O segundo encerramento não paga nada |
| CT-15 | Campeão que já tem a Coroa | Recebe só as 300 Fagulhas; a Coroa não duplica |
| CT-16 | Prêmio recebido no mesmo dia em que o jogador já ganhou 400 Fagulhas em partidas | O prêmio é pago inteiro |
| CT-17 | Só 2 inscritos jogaram; um terceiro tem 0 partidas | Só os 2 recebem prêmio |
| CT-18 | `/campeonatos` e a página do campeonato a 390 px, sem HTMX | Não rolam para o lado; inscrição funciona |

## Tarefas

Cada tarefa vira uma branch, um PR e commits pequenos; o teste vem antes do código. A lista detalhada vai para `specs/016-campeonatos/tasks.md`, junto com o plano.

### Fase 1: Domínio (`domain/campeonato.py`, Python puro)
- [ ] T001 Criar campeonato e validar os dados (CT-01 e CT-02).
- [ ] T002 Inscrição: prazo, inscrição repetida e limite de vagas (CT-04 a CT-07).
- [ ] T003 Classificação: partidas que contam, período e desempate (CT-08 a CT-11).
- [ ] T004 Premiação: Coroa, Fagulhas do pódio, pagamento único e quem é premiável (CT-12 a CT-17).

### Fase 2: Dados (`dados/`)
- [ ] T005 Contrato `Repositorio` e `RepositorioMemoria`: campeonatos, inscrições, partidas com data e hora, encerramento.
- [ ] T006 `RepositorioSQL` e migração 0003 (tabelas de campeonatos e inscrições), com os mesmos testes da memória.

### Fase 3: Telas (`app.py` e `web/`)
- [ ] T007 `/admin`: criar e encerrar campeonato, só para o administrador (CT-03, CT-12 a CT-14).
- [ ] T008 `/campeonatos`: lista e inscrição.
- [ ] T009 Página do campeonato com a tabela de classificação.
- [ ] T010 Teste no Chrome a 390 px e sem HTMX, mais a conferência visual (CT-18).

### Fase 4: Fechamento
- [ ] T011 Verificações completas: ruff, mypy, pytest, cobertura de pelo menos 70% do diff, jscpd até 5% e gitleaks.
- [ ] T012 README: campeonatos prontos e linha 6 de "Próximos passos".

## Fora do escopo

- Chaves eliminatórias e partidas com 4 pessoas de verdade (multijogador).
- Jogadores criarem campeonatos.
- Prêmios configuráveis pelo administrador.
- Avisos por e-mail ou notificações.
- Encerramento automático pelo relógio.

## Limitações conhecidas

- **No Render, criar e encerrar ficam desligados enquanto não existir login real.** Esses passos dependem do painel `/admin`, que só deve ser ligado com login real (spec 015). No computador, funcionam com `ADMIN_USUARIO`.
- Sem login, todo visitante do site publicado é `voltz_br` ou `luma_dev`, então só esses dois perfis conseguiriam se inscrever lá.
- Para o plano: a versão em memória guarda só "hoje", "ontem" ou "dd/mm" de cada partida, sem a hora. O T005 precisa guardar a data e a hora de término para o período e a ordem funcionarem.
