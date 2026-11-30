# Plano técnico: Jogar contra o computador

*Spec:* SPEC/2026-11-30-bots.md
*Data:* 2026-11-30

## Ponto de partida

Hoje as regras da partida (`domain/tabuleiro.py`) só conhecem um jogador ativo, o "Você" (índice 0):

- existe uma única mão (`estado.mao`);
- `jogar_na_casa` coloca peças sempre com o dono 0 e confere a ligação com o circuito do 0;
- cada jogada do "Você" já avança uma rodada inteira;
- o bônus de +3 no fim só olha o circuito do 0.

As cartas (`usar_isolante`, `usar_curto`, `usar_ponte`) já recebem o jogador e servem como estão. A tela (`app.py`, `_jogo.html`, `web/visao.py`) e o servidor MCP (`mcps/partida.py`) usam `estado.mao`, `jogar_na_casa`, `passar`, `selecionar` e `girar_selecionada`, sempre para o "Você".

## Abordagem

1. Ensinar as regras a lidar com vários jogadores **sem mudar o comportamento da demonstração**. Os nomes de hoje continuam funcionando, com o "Você" como padrão, e os testes atuais da demonstração e do MCP precisam passar sem mudança.
2. Pôr os bots num módulo novo de domínio, em Python puro e com semente.
3. Ligar tudo na tela, com uma página para montar a partida.

## Domínio: vários jogadores (`domain/tabuleiro.py`)

- **Participantes:** o estado ganha a lista de quem joga (os índices das bases ocupadas) e de quem é a vez (`vez`). Na demonstração, só o 0 joga, então cada jogada dele continua fechando a rodada.
- **Uma mão por jogador:** `estado.maos[j]`. `estado.mao` continua existindo e devolve a mão do 0, para a tela e o MCP não mudarem.
- **Jogadas para qualquer jogador:** `jogar_na_casa`, `passar` e as cartas recebem o jogador (padrão 0). Colocar confere a ligação com o circuito **daquele** jogador e grava a peça com ele como dono.
- **Turno e rodada:** depois de cada ação, a vez passa ao próximo participante; a rodada avança quando a vez volta ao primeiro. Uma ação fora da vez é recusada com mensagem clara.
- **Bônus:** +3 para todo participante energizado no fim. Na demonstração, o único participante é o 0, então nada muda.
- **Partida do zero:** `nova_partida_contra_bots(niveis, semente)` monta o tabuleiro só com a fonte, as bases, os objetivos e a casa bloqueada, na rodada 1, com as mãos sorteadas pela semente. O estado guarda o nível de cada bot.
- **Cópia leve:** `copiar(estado)` copia só o que muda numa jogada (casas, pontos, mãos, cartas, pontes e o estado do sorteio), para os bots testarem jogadas sem o custo do `deepcopy` (perto de 0,85 ms por cópia).

## Domínio: os bots (`domain/bots.py`, Python puro)

- `Nivel`: fácil, médio e difícil.
- `Jogada`: o tipo (colocar, girar, carta ou passar) e os dados dela (peça da mão, giro, casa, direção da Ponte).
- `jogadas_possiveis(estado, jogador)`: todas as jogadas permitidas naquele momento, e só elas. Passar está sempre na lista.
- `aplicar(estado, jogador, jogada)`: faz a jogada com as funções do tabuleiro, as mesmas que o "Você" usa.
- `distancia(estado, jogador)`: quantas casas vazias faltam, no melhor caminho, para o circuito do jogador chegar à fonte e ao objetivo livre mais perto (busca em largura no tabuleiro).
- **Estratégias**, cada uma uma função que recebe o estado, o jogador e o sorteio e devolve uma `Jogada`:
  - **fácil:** sorteia uma jogada de `jogadas_possiveis`, preferindo colocar e girar; as cartas entram no sorteio com chance menor;
  - **médio:** testa cada jogada numa cópia leve e fica com a que dá mais pontos ao bot; no empate, com a menor `distancia`;
  - **difícil:** testa cada jogada e dá nota a `meus pontos − pontos do adversário mais bem colocado`, somando um peso pela `distancia` dele e um peso contra a energia do líder; assim prefere cortar o circuito de quem está na frente e usar o Isolante na casa que mais encurta o caminho dele.
- **Empates entre jogadas** são resolvidos pelo sorteio da partida, então a mesma semente dá sempre a mesma escolha.
- `jogar_vez_dos_bots(estado)`: enquanto a vez for de um bot e a partida não tiver terminado, escolhe e aplica a jogada dele e registra no histórico ("Lia (difícil) usou Curto").

## Dados

- As partidas contra bots são gravadas como **casuais**, pelo `registrar_partida` que já existe. Com o tipo casual, `economia.resultado_da_partida` já paga metade das Fagulhas e não mexe no rating.
- **Campeonatos:** `partidas_no_periodo` passa a devolver só as partidas ranqueadas, na memória e no SQL. No SQL, a tabela `partidas` já guarda o tipo, então não precisa de migração. Na memória, o tipo passa a ser guardado junto com a hora de término.

## Telas (`app.py` e `web/`)

- `GET /partida/contra-bots`: página para montar a partida. Para cada base (Lia, Bruno e Kai), uma lista com "Ninguém", "Fácil", "Médio" e "Difícil". Pelo menos um bot. Funciona sem HTMX, com um formulário comum.
- `POST /partida/contra-bots`: valida a escolha, cria a partida com uma semente nova e manda para `/partida`.
- Depois de cada jogada do "Você" nas rotas que já existem, chama `jogar_vez_dos_bots`; a resposta mostra o tabuleiro já com as jogadas dos bots.
- `_jogo.html`: na lista de jogadores, mostra o nível de cada bot e quem está fora da partida; "Últimas jogadas" mostra as jogadas dos bots.
- No fim, o resultado é gravado com o tipo casual, e a tela de resultado diz que a partida contra o computador não muda o rating.
- Links para a página nova: na tela da partida e no início.

## Testes

- Domínio: mãos e vez por jogador, rodada, bônus, partida do zero e cópia leve, além dos testes atuais da demonstração e do MCP sem mudança.
- Bots: uma bateria de partidas sorteadas, só com bots, em que toda jogada escolhida está em `jogadas_possiveis` e o tabuleiro continua válido; um arquivo de teste por nível, com situações montadas à mão para os CT da spec; mesma semente, mesma partida.
- **Força (CT-13):** um torneio curto, com sementes fixas, de difícil × médio e médio × fácil. O nível mais alto precisa vencer a maioria.
- **Tempo:** um turno de bot difícil em menos de 0,2 s, para a tela continuar rápida.
- Telas: montar a partida, jogar uma rodada, fim e gravação casual, na memória e no SQL; teste no Chrome a 360 px com botões de pelo menos 44 px (CT-14).

## Riscos

- Mexer no tabuleiro é mexer no coração do jogo. Por isso a primeira tarefa só reorganiza as regras para vários jogadores, e os testes que já existem são a prova de que a demonstração e o MCP não mudaram.
- Tempo do bot difícil: se a cópia leve não bastar, a nota passa a olhar menos jogadas, por exemplo só as casas perto dos circuitos.
- Força dos níveis: o torneio do CT-13 pode mostrar que um nível não é melhor que o outro. Nesse caso, os pesos da nota mudam antes de seguir, e o ajuste fica registrado no `tasks.md`.
- Campeonatos: tirar as partidas casuais da classificação muda o `partidas_no_periodo`, que é da parte de dados do parceiro; combinar antes.

## Ordem de trabalho

1. Regras para vários jogadores, sem mudar a demonstração (T001 a T003).
2. Bots: jogadas possíveis, os três níveis, força e tempo (T004 a T008).
3. Dados: partidas casuais fora dos campeonatos (T009).
4. Telas, teste a 360 px, verificações e README com a contagem de linhas (T010 a T014).
