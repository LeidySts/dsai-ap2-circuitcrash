# Plano técnico: Campeonatos

*Spec:* SPEC/2026-11-29-campeonatos.md
*Data:* 2026-11-29

## Abordagem

As regras ficam em Python puro, num módulo novo de domínio. O banco ganha duas tabelas e um contrato maior no `Repositorio`, implementado na memória e no SQL com os mesmos testes (fixture `repo`). As telas reaproveitam o painel `/admin` (spec 015) para criar e encerrar, e ganham páginas públicas para listar, se inscrever e ver a classificação. As partidas que contam são as partidas gravadas da spec 006; nada muda na partida em si.

## Domínio (`src/circuitcrash/domain/campeonato.py`, Python puro)

Sem banco e sem relógio: as datas e horas entram como parâmetro, para os testes serem previsíveis.

- `Campeonato`: id, nome, início, fim, partidas que contam, vagas e se está encerrado.
- `criar_campeonato(nome, inicio, fim, partidas, vagas)`: valida (nome não vazio, fim não antes do início, vagas de 2 a 16, partidas de 1 a 10) e recusa com `ValueError` e mensagem clara.
- `validar_inscricao(campeonato, inscritos, jogador_id, hoje)`: recusa a inscrição repetida, as vagas esgotadas e a inscrição a partir do dia do início.
- `PartidaDoCampeonato`: jogador, término, colocação e pontos.
- `classificacao(campeonato, inscricoes, partidas)`: filtra as partidas pelo período e pelos inscritos, pega as primeiras por ordem de término até o limite, soma os pontos e ordena com o desempate (mais 1º lugares, depois inscrição mais antiga).
- `premios(classificacao, tem_coroa)`: quem recebe o quê. Fagulhas do pódio em `PREMIOS = {1: 300, 2: 150, 3: 75}`, o avatar `coroa` para o 1º (se ainda não tiver) e só para quem jogou pelo menos 1 partida.
- `validar_encerramento(campeonato, hoje)`: recusa antes do fim e quando já está encerrado.

## Dados (`src/circuitcrash/dados/`)

- Tabelas novas em `tabelas.py`: `campeonatos` (nome, início, fim, partidas que contam, vagas, encerrado) e `inscricoes_campeonato` (campeonato, jogador, quando), com um jogador uma vez por campeonato. Migração nova `0003` (nunca alterar a 0001 nem a 0002).
- O contrato `Repositorio` ganha: `criar_campeonato`, `listar_campeonatos`, `obter_campeonato`, `inscrever`, `inscricoes`, `partidas_no_periodo(jogadores, inicio, fim)` e `encerrar_campeonato(campeonato_id, premios)`.
- `encerrar_campeonato` faz tudo ou nada: marca como encerrado, soma as Fagulhas e põe a Coroa no inventário. Se o campeonato já estiver encerrado, não paga de novo.
- As Fagulhas do prêmio entram direto no saldo, sem virar partida, e por isso ficam fora do limite diário (`fagulhas_ganhas_hoje` só soma as partidas).
- **Memória:** hoje guarda só "hoje", "ontem" ou "dd/mm" de cada partida. Passa a guardar também a data e a hora de término das partidas gravadas por `registrar_partida`, com um relógio `agora` injetável, como o `RepositorioSQL` já tem. As partidas de exemplo ficam sem hora e não entram em campeonato nenhum (elas são de antes de qualquer campeonato).
- **SQL:** as partidas já têm `terminada_em` e a colocação e os pontos ficam em `participacoes`; basta consultar.

## Telas (`src/circuitcrash/app.py` e `web/`)

- `/admin` ganha a seção "Campeonatos": formulário para criar e, em cada campeonato, o botão "Encerrar e premiar". Rotas `POST /admin/campeonatos` e `POST /admin/campeonatos/{id}/encerrar`, só para o administrador (403 "Acesso restrito" para os outros, como na spec 015).
- `GET /campeonatos`: lista os campeonatos com inscrições abertas, em andamento e encerrados.
- `GET /campeonatos/{id}`: dados do campeonato, botão de inscrição e tabela de classificação. `POST /campeonatos/{id}/inscrever` inscreve o jogador da sessão.
- Templates `campeonatos.html` e `campeonato.html`, estilo em `app.css`, a 390 px e sem HTMX. *Decisão provisória:* o link para os campeonatos fica nas páginas de ranking e de início, sem um quinto item na barra de navegação do celular.
- As rotas passam `date.today()` e `datetime.now()` para o domínio; os testes usam data e hora fixas (`HOJE` e `AGORA` do `tests/conftest.py`).

## Riscos

- O contrato `Repositorio` cresce de novo: as duas implementações precisam andar juntas, e a pasta `dados/` é da parte do parceiro (combinar antes).
- O relógio: o período e a ordem das partidas dependem de data e hora. As regras recebem o horário de fora, e os testes nunca usam o relógio real (como na correção do PR #39).
- O pagamento do prêmio precisa ser único, mesmo com dois cliques em "Encerrar": o encerramento é atômico e confere se já foi encerrado.
- No Render, criar e encerrar ficam desligados enquanto não houver login real (o painel `/admin` só é ligado com login real).

## Ordem de trabalho

1. Domínio, regra por regra, com o teste antes (T001 a T004).
2. Contrato e memória, depois SQL com a migração 0003 (T005 e T006).
3. Telas: admin, lista e inscrição, página do campeonato, teste a 390 px (T007 a T010).
4. Verificações completas e README (T011 e T012).
