"""Bots do CircuitCrash (spec 017): as jogadas possíveis e a vez dos bots.

Python puro, sem relógio: todo sorteio vem de `estado.sorteio`, que tem semente. As jogadas
são feitas pelas mesmas funções do tabuleiro que o "Você" usa, então um bot nunca faz o que
seria recusado para uma pessoa.
"""

from __future__ import annotations

import heapq
from collections.abc import Callable, Iterator
from dataclasses import dataclass
from enum import StrEnum

from circuitcrash.domain import tabuleiro as t

# Valor da distância quando o circuito não tem caminho por casas vazias até o alvo.
SEM_CAMINHO = t.TAMANHO * t.TAMANHO


class Nivel(StrEnum):
    FACIL = "facil"
    MEDIO = "medio"
    DIFICIL = "dificil"


class TipoJogada(StrEnum):
    COLOCAR = "colocar"
    GIRAR = "girar"
    CARTA = "carta"
    PASSAR = "passar"


@dataclass(frozen=True)
class Jogada:
    """Uma ação de um turno. Só os campos do tipo da jogada são usados."""

    tipo: TipoJogada
    indice: int = -1  # peça da mão (colocar)
    saidas: str = ""  # giro da peça (colocar)
    linha: int = -1
    coluna: int = -1
    carta: str = ""  # isolante, curto ou ponte
    direcao: str = ""  # ponte


# Como uma estratégia escolhe: recebe o estado e o jogador da vez e devolve a jogada.
Escolher = Callable[[t.EstadoPartida, int], Jogada]


def _todas_as_casas() -> Iterator[tuple[int, int]]:
    for linha in range(t.TAMANHO):
        for coluna in range(t.TAMANHO):
            yield linha, coluna


def _vizinhas(linha: int, coluna: int) -> Iterator[tuple[int, int]]:
    for dl, dc in t.DIRECOES.values():
        nl, nc = linha + dl, coluna + dc
        if 0 <= nl < t.TAMANHO and 0 <= nc < t.TAMANHO:
            yield nl, nc


def _colocacoes(estado: t.EstadoPartida, jogador: int) -> list[Jogada]:
    """Cada peça da mão, em cada giro, em cada casa vazia onde ela se liga ao circuito."""
    circuito, _, _ = t.circuito_do_jogador(estado, jogador)
    ao_lado = sorted({viz for pos in circuito for viz in _vizinhas(*pos) if estado.casa(*viz).tipo is t.TipoCasa.VAZIA})
    jogadas: list[Jogada] = []
    ja_vistas: set[tuple[str, str]] = set()  # duas peças iguais na mão dão as mesmas jogadas
    for indice, peca in enumerate(estado.maos[jogador]):
        for saidas in sorted({t.girar(t.FORMATOS[peca.formato], giro) for giro in range(4)}):
            if (peca.formato, saidas) in ja_vistas:
                continue
            ja_vistas.add((peca.formato, saidas))
            for linha, coluna in ao_lado:
                if t.encosta_no_circuito(estado, jogador, linha, coluna, saidas, circuito):
                    jogadas.append(Jogada(TipoJogada.COLOCAR, indice, saidas, linha, coluna))
    return jogadas


def _cartas(estado: t.EstadoPartida, jogador: int) -> list[Jogada]:
    """As cartas que o jogador ainda tem, em cada alvo que as regras aceitam."""
    jogadas: list[Jogada] = []
    cartas = estado.cartas[jogador]
    for linha, coluna in _todas_as_casas():
        casa = estado.casa(linha, coluna)
        if "isolante" in cartas and casa.tipo is t.TipoCasa.VAZIA:
            jogadas.append(Jogada(TipoJogada.CARTA, linha=linha, coluna=coluna, carta="isolante"))
        adversaria = casa.tipo is t.TipoCasa.PECA and casa.dono != jogador
        if "curto" in cartas and adversaria:
            protegida = any(estado.casa(*viz).tipo is t.TipoCasa.BASE for viz in _vizinhas(linha, coluna))
            if not protegida:
                jogadas.append(Jogada(TipoJogada.CARTA, linha=linha, coluna=coluna, carta="curto"))
        if "ponte" in cartas and casa.tipo is t.TipoCasa.PECA and casa.dono == jogador:
            for direcao, (dl, dc) in t.DIRECOES.items():
                meio, destino = (linha + dl, coluna + dc), (linha + 2 * dl, coluna + 2 * dc)
                if not all(0 <= x < t.TAMANHO for x in (*meio, *destino)):
                    continue
                casa_do_meio = estado.casa(*meio)
                if (
                    casa_do_meio.tipo is t.TipoCasa.PECA
                    and casa_do_meio.dono != jogador
                    and estado.casa(*destino).tipo is t.TipoCasa.VAZIA
                ):
                    jogadas.append(Jogada(TipoJogada.CARTA, linha=linha, coluna=coluna, carta="ponte", direcao=direcao))
    return jogadas


def jogadas_possiveis(estado: t.EstadoPartida, jogador: int) -> list[Jogada]:
    """Todas as jogadas que as regras aceitam agora, e só elas. Passar está sempre na lista.

    Fora da vez do jogador, ou depois do fim, a lista é vazia.
    """
    if estado.terminou or estado.vez != jogador:
        return []
    girar = [
        Jogada(TipoJogada.GIRAR, linha=linha, coluna=coluna)
        for linha, coluna in _todas_as_casas()
        if estado.casa(linha, coluna).tipo is t.TipoCasa.PECA
    ]
    return [Jogada(TipoJogada.PASSAR), *_colocacoes(estado, jogador), *girar, *_cartas(estado, jogador)]


def aplicar(estado: t.EstadoPartida, jogador: int, jogada: Jogada) -> bool:
    """Faz a jogada com as funções do tabuleiro. Devolve False, sem mudar a vez, se for recusada."""
    if estado.terminou:
        return False
    if jogada.tipo is TipoJogada.COLOCAR:
        saidas = jogada.saidas or None
        return t.colocar_peca(estado, jogador, jogada.indice, jogada.linha, jogada.coluna, saidas)
    if jogada.tipo is TipoJogada.GIRAR:
        dentro = 0 <= jogada.linha < t.TAMANHO and 0 <= jogada.coluna < t.TAMANHO
        if not dentro or estado.casa(jogada.linha, jogada.coluna).tipo is not t.TipoCasa.PECA:
            return False
        return t.jogar_na_casa(estado, jogada.linha, jogada.coluna, jogador)
    estado.erro = False
    if jogada.tipo is TipoJogada.PASSAR:
        t.passar(estado, jogador)
    elif jogada.carta == "isolante":
        t.usar_isolante(estado, jogador, jogada.linha, jogada.coluna)
    elif jogada.carta == "curto":
        t.usar_curto(estado, jogador, jogada.linha, jogada.coluna)
    elif jogada.carta == "ponte":
        t.usar_ponte(estado, jogador, jogada.linha, jogada.coluna, jogada.direcao)
    else:
        return False
    return not estado.erro


# Bot fácil: chance de cada tipo de jogada. Sem os pesos, o Isolante (que serve em qualquer
# casa vazia) seria sorteado quase sempre.
PESOS_DO_FACIL = {TipoJogada.COLOCAR: 6, TipoJogada.GIRAR: 2, TipoJogada.CARTA: 1, TipoJogada.PASSAR: 1}


def escolher_facil(estado: t.EstadoPartida, jogador: int) -> Jogada:
    """Sorteia o tipo de jogada pelos pesos (só entre os tipos possíveis) e depois uma jogada dele.

    Usa o sorteio da partida, que tem semente: a mesma semente repete as escolhas.
    """
    por_tipo: dict[TipoJogada, list[Jogada]] = {}
    for jogada in jogadas_possiveis(estado, jogador):
        por_tipo.setdefault(jogada.tipo, []).append(jogada)
    tipos = sorted(por_tipo)
    [tipo] = estado.sorteio.choices(tipos, weights=[PESOS_DO_FACIL[tipo] for tipo in tipos])
    return estado.sorteio.choice(por_tipo[tipo])


# No empate de nota: colocar (aumenta o próprio circuito), depois passar. Girar sem ganho
# mexeria à toa nas peças dos outros, e carta sem ganho seria desperdício.
PREFERENCIA_NO_EMPATE = {TipoJogada.COLOCAR: 3, TipoJogada.PASSAR: 2, TipoJogada.GIRAR: 1, TipoJogada.CARTA: 0}


def _melhores(estado: t.EstadoPartida, jogador: int, nota: Callable[[Jogada], tuple[int, ...]]) -> Jogada:
    """A jogada de maior nota; no empate, o sorteio da partida (com semente) decide."""
    notas = [(nota(jogada), jogada) for jogada in jogadas_possiveis(estado, jogador)]
    maior = max(n for n, _ in notas)
    return estado.sorteio.choice([jogada for n, jogada in notas if n == maior])


def _depois_de(estado: t.EstadoPartida, jogador: int, jogada: Jogada) -> t.EstadoPartida:
    """Como a partida fica depois da jogada, numa cópia leve (a original não muda)."""
    copia = t.copiar(estado)
    aplicar(copia, jogador, jogada)
    return copia


def escolher_medio(estado: t.EstadoPartida, jogador: int) -> Jogada:
    """Testa cada jogada numa cópia e fica com a de maior nota, nesta ordem:

    pontos ganhos agora; circuito ligado à fonte; menor distância (até a fonte ou ao
    objetivo livre mais perto); e, no empate, a preferência por tipo de jogada.
    """

    def nota(jogada: Jogada) -> tuple[int, ...]:
        depois = _depois_de(estado, jogador, jogada)
        _, ligado, _ = t.circuito_do_jogador(depois, jogador)
        return (
            depois.pontos[jogador] - estado.pontos[jogador],
            int(ligado),
            -distancia(depois, jogador),
            PREFERENCIA_NO_EMPATE[jogada.tipo],
        )

    return _melhores(estado, jogador, nota)


# Bot difícil: força de um jogador. Um ponto vale mais que tudo; estar ligado à fonte vem
# depois; cada casa que falta até o alvo tira 1 (no máximo DISTANCIA_MAXIMA, para um
# circuito sem caminho não valer mais que pontos de verdade).
PESO_DO_PONTO = 10
PESO_DE_ESTAR_LIGADO = 4
DISTANCIA_MAXIMA = 2 * t.TAMANHO
# Na nota do difícil, o próprio progresso vale o dobro do prejuízo ao adversário. Com peso
# igual, ele gastava turnos demais atrapalhando e não chegava à fonte nas 12 rodadas (T008).
PESO_DO_PROPRIO_PROGRESSO = 2


def forca(estado: t.EstadoPartida, jogador: int) -> int:
    """Quão bem o jogador está: pontos, ligação com a fonte e caminho até o próximo alvo."""
    _, ligado, _ = t.circuito_do_jogador(estado, jogador)
    return (
        PESO_DO_PONTO * estado.pontos[jogador]
        + PESO_DE_ESTAR_LIGADO * int(ligado)
        - min(distancia(estado, jogador), DISTANCIA_MAXIMA)
    )


def escolher_dificil(estado: t.EstadoPartida, jogador: int) -> Jogada:
    """Testa cada jogada numa cópia e fica com a que deixa a maior vantagem sobre o adversário mais forte.

    A nota é a força do bot (com peso PESO_DO_PROPRIO_PROGRESSO) menos a maior força entre os
    adversários: por isso ele também corta o circuito de quem está na frente e bloqueia o
    caminho dele com o Isolante. No empate, vale a mesma preferência por tipo do médio.
    """
    adversarios = [j for j in estado.participantes if j != jogador]

    def nota(jogada: Jogada) -> tuple[int, ...]:
        depois = _depois_de(estado, jogador, jogada)
        maior_adversario = max((forca(depois, a) for a in adversarios), default=0)
        propria = PESO_DO_PROPRIO_PROGRESSO * forca(depois, jogador)
        return (propria - maior_adversario, PREFERENCIA_NO_EMPATE[jogada.tipo])

    return _melhores(estado, jogador, nota)


ESTRATEGIAS: dict[Nivel, Escolher] = {
    Nivel.FACIL: escolher_facil,
    Nivel.MEDIO: escolher_medio,
    Nivel.DIFICIL: escolher_dificil,
}


def escolher_pelo_nivel(estado: t.EstadoPartida, jogador: int) -> Jogada:
    """A estratégia do nível do bot, guardado na partida."""
    return ESTRATEGIAS[Nivel(estado.niveis[jogador])](estado, jogador)


def jogar_vez_dos_bots(estado: t.EstadoPartida, escolher: Escolher = escolher_pelo_nivel) -> list[str]:
    """Enquanto a vez for de um bot, ele escolhe e joga. Devolve o que cada um fez.

    Por padrão, cada bot usa a estratégia do seu nível. Se uma estratégia escolher uma
    jogada que as regras recusam, o bot passa a vez: a partida nunca trava por causa de um bot.
    """
    feitas: list[str] = []
    while not estado.terminou and estado.vez in estado.niveis:
        jogador = estado.vez
        if not aplicar(estado, jogador, escolher(estado, jogador)):
            t.passar(estado, jogador)
        feitas.append(estado.historico[0])
    return feitas


def distancia(estado: t.EstadoPartida, jogador: int) -> int:
    """Quantas jogadas faltam, no melhor caminho, para o circuito chegar ao alvo.

    Conta 1 por casa vazia a preencher e 1 pelo giro de uma peça da ponta do circuito que
    não aponta para o caminho (a base não gira: dela só se sai pelas próprias saídas). O
    alvo é a fonte; depois de ligado à fonte, é o objetivo mais perto que ainda não é do
    jogador (0 se não houver nenhum). Sem caminho por casas vazias, devolve SEM_CAMINHO.
    """
    circuito, energizado, _ = t.circuito_do_jogador(estado, jogador)
    if energizado:
        alvos = {
            pos
            for pos in _todas_as_casas()
            if estado.casa(*pos).tipo is t.TipoCasa.OBJETIVO and estado.casa(*pos).capturado_por != jogador
        }
        if not alvos:
            return 0
    else:
        alvos = {t.CENTRO}

    # Busca pelo menor custo (Dijkstra): (custo, casa, se a casa é um alvo).
    fila: list[tuple[int, tuple[int, int], bool]] = []
    for linha, coluna in sorted(circuito):
        casa = estado.casa(linha, coluna)
        for direcao, (dl, dc) in t.DIRECOES.items():
            viz = (linha + dl, coluna + dc)
            if not (0 <= viz[0] < t.TAMANHO and 0 <= viz[1] < t.TAMANHO):
                continue
            aponta = direcao in casa.saidas
            if not aponta and casa.tipo is not t.TipoCasa.PECA:
                continue  # a base não gira
            giro = 0 if aponta else 1
            if viz in alvos:
                heapq.heappush(fila, (giro, viz, True))
            elif estado.casa(*viz).tipo is t.TipoCasa.VAZIA:
                heapq.heappush(fila, (giro + 1, viz, False))
    custos: dict[tuple[int, int], int] = {}
    while fila:
        custo, pos, e_alvo = heapq.heappop(fila)
        if e_alvo:
            return custo
        if pos in custos:
            continue
        custos[pos] = custo
        for viz in _vizinhas(*pos):
            if viz in alvos:
                heapq.heappush(fila, (custo, viz, True))
            elif estado.casa(*viz).tipo is t.TipoCasa.VAZIA and viz not in custos:
                heapq.heappush(fila, (custo + 1, viz, False))
    return SEM_CAMINHO
