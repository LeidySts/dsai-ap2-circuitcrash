"""Regras do tabuleiro do CircuitCrash usadas pela partida de demonstração.

Python puro: sem banco, sem rede, sem relógio. O sorteio de peças usa uma
semente, então a mesma partida sempre se repete igual.
"""

from __future__ import annotations

import random
from collections.abc import Mapping
from dataclasses import dataclass, field, replace
from enum import StrEnum

TAMANHO = 7
CENTRO = (3, 3)
MAX_RODADAS = 12
TAMANHO_MAO = 5
BONUS_ENERGIZADO = 3
CARTAS = ("isolante", "ponte", "curto")
# Níveis dos bots (spec 017); as estratégias ficam em domain/bots.py.
NIVEIS = ("facil", "medio", "dificil")
POSICOES_DOS_OBJETIVOS = {(1, 4): "bateria", (5, 1): "lampada", (5, 4): "nucleo", (3, 6): "lampada", (2, 1): "bateria"}
CASA_BLOQUEADA = (4, 4)

DIRECOES: dict[str, tuple[int, int]] = {"N": (-1, 0), "E": (0, 1), "S": (1, 0), "W": (0, -1)}
OPOSTA = {"N": "S", "S": "N", "E": "W", "W": "E"}
GIRO_HORARIO = {"N": "E", "E": "S", "S": "W", "W": "N"}

# Formatos de peça: as saídas de cada uma.
FORMATOS: dict[str, str] = {
    "reta": "NS",
    "curva": "NE",
    "t": "NES",
    "cruzamento": "NESW",
}
NOMES_FORMATO = {"reta": "Reta", "curva": "Curva", "t": "Peça em T", "cruzamento": "Cruzamento"}


class TipoCasa(StrEnum):
    VAZIA = "vazia"
    PECA = "peca"
    FONTE = "fonte"
    BASE = "base"
    OBJETIVO = "objetivo"
    BLOQUEIO = "bloqueio"


@dataclass(frozen=True)
class Objetivo:
    nome: str
    pontos: int


OBJETIVOS = {
    "bateria": Objetivo("Bateria", 3),
    "lampada": Objetivo("Lâmpada", 2),
    "nucleo": Objetivo("Núcleo", 5),
}


@dataclass(frozen=True)
class Jogador:
    indice: int
    nome: str
    inicial: str
    cor: str
    base: tuple[int, int]


JOGADORES_DEMO = (
    Jogador(0, "Você", "V", "#F5A524", (0, 0)),
    Jogador(1, "Lia", "L", "#38BDF8", (0, 6)),
    Jogador(2, "Bruno", "B", "#A3E635", (6, 0)),
    Jogador(3, "Kai", "K", "#F472B6", (6, 6)),
)


def girar(saidas: str, vezes: int = 1) -> str:
    """Gira as saídas de uma peça 90° no sentido horário, `vezes` vezes."""
    atual = saidas
    for _ in range(vezes % 4):
        atual = "".join(GIRO_HORARIO[d] for d in atual)
    return "".join(sorted(atual, key="NESW".index))


@dataclass
class Casa:
    tipo: TipoCasa = TipoCasa.VAZIA
    saidas: str = ""
    dono: int | None = None
    objetivo: str | None = None
    capturado_por: int | None = None


@dataclass
class PecaMao:
    formato: str
    saidas: str


@dataclass
class EstadoPartida:
    casas: list[list[Casa]]
    pontos: list[int]
    # Uma mão por base (índice do jogador). Quem não participa fica com a mão vazia.
    maos: list[list[PecaMao]] = field(default_factory=lambda: [[] for _ in JOGADORES_DEMO])
    rodada: int = 1
    selecionada: int = 0
    mensagem: str = "Escolha uma peça e toque numa casa vazia ao lado do seu circuito."
    erro: bool = False
    historico: list[str] = field(default_factory=list)
    energizados: set[tuple[int, int]] = field(default_factory=set)
    sorteio: random.Random = field(default_factory=lambda: random.Random(42))
    cartas: list[set[str]] = field(default_factory=list)
    pontes: list[tuple[int, tuple[int, int], tuple[int, int]]] = field(default_factory=list)
    # Quem joga a partida (índices das bases ocupadas), na ordem dos turnos, e de quem é a vez.
    participantes: tuple[int, ...] = (0,)
    vez: int = 0
    # Nível de cada bot, pelo lugar (vazio na demonstração).
    niveis: dict[int, str] = field(default_factory=dict)

    @property
    def mao(self) -> list[PecaMao]:
        """A mão do "Você" (índice 0), como antes de haver uma mão por jogador."""
        return self.maos[0]

    @mao.setter
    def mao(self, pecas: list[PecaMao]) -> None:
        self.maos[0] = pecas

    @property
    def terminou(self) -> bool:
        return self.rodada > MAX_RODADAS

    def casa(self, linha: int, coluna: int) -> Casa:
        return self.casas[linha][coluna]


def _dentro(linha: int, coluna: int) -> bool:
    return 0 <= linha < TAMANHO and 0 <= coluna < TAMANHO


def _saidas_da_casa(casa: Casa) -> str:
    if casa.tipo in (TipoCasa.FONTE, TipoCasa.OBJETIVO):
        return "NESW"
    return casa.saidas


def _sortear_peca(sorteio: random.Random) -> PecaMao:
    formato = sorteio.choice(["reta", "reta", "curva", "curva", "curva", "t", "cruzamento"])
    return PecaMao(formato, girar(FORMATOS[formato], sorteio.randrange(4)))


def _colocar(estado: EstadoPartida, linha: int, coluna: int, saidas: str, dono: int) -> None:
    estado.casas[linha][coluna] = Casa(TipoCasa.PECA, saidas, dono)


def _tabuleiro_vazio(bases: tuple[int, ...]) -> list[list[Casa]]:
    """Fonte no centro, as bases de quem joga, os objetivos e a casa bloqueada; o resto vazio."""
    casas = [[Casa() for _ in range(TAMANHO)] for _ in range(TAMANHO)]
    casas[CENTRO[0]][CENTRO[1]] = Casa(TipoCasa.FONTE)
    for indice in bases:
        linha, coluna = JOGADORES_DEMO[indice].base
        saidas = ("S" if linha == 0 else "N") + ("E" if coluna == 0 else "W")
        casas[linha][coluna] = Casa(TipoCasa.BASE, girar(saidas, 0), indice)
    for (linha, coluna), nome in POSICOES_DOS_OBJETIVOS.items():
        casas[linha][coluna] = Casa(TipoCasa.OBJETIVO, objetivo=nome)
    casas[CASA_BLOQUEADA[0]][CASA_BLOQUEADA[1]] = Casa(TipoCasa.BLOQUEIO)
    return casas


def _cartas_novas() -> list[set[str]]:
    return [set(CARTAS) for _ in JOGADORES_DEMO]


def nova_partida() -> EstadoPartida:
    """Monta o tabuleiro de demonstração já no meio da partida (rodada 6)."""
    casas = _tabuleiro_vazio(tuple(j.indice for j in JOGADORES_DEMO))
    estado = EstadoPartida(casas=casas, pontos=[0, 0, 0, 0], rodada=6, cartas=_cartas_novas())

    # Você: base (0,0) -> fonte, quase lá.
    _colocar(estado, 0, 1, "EW", 0)
    _colocar(estado, 0, 2, "SW", 0)
    _colocar(estado, 1, 2, "NS", 0)
    _colocar(estado, 2, 2, "NEW", 0)
    # Lia: chega à fonte e à bateria (1,4).
    _colocar(estado, 1, 6, "NS", 1)
    _colocar(estado, 2, 6, "NW", 1)
    _colocar(estado, 2, 5, "EW", 1)
    _colocar(estado, 2, 4, "NSE", 1)
    _colocar(estado, 3, 4, "NW", 1)
    # Bruno: chega à fonte e encosta na lâmpada (5,1).
    _colocar(estado, 5, 0, "NES", 2)
    _colocar(estado, 4, 0, "ES", 2)
    _colocar(estado, 4, 1, "EW", 2)
    _colocar(estado, 4, 2, "EW", 2)
    _colocar(estado, 4, 3, "NW", 2)
    # Kai: travado pelo isolante.
    _colocar(estado, 6, 5, "EW", 3)
    _colocar(estado, 6, 4, "NE", 3)

    estado.pontos = [4, 9, 6, 3]
    estado.mao = [_sortear_peca(estado.sorteio) for _ in range(TAMANHO_MAO)]
    estado.mao[0] = PecaMao("curva", "SW")
    recalcular(estado, pontuar=False)
    estado.historico = [
        "Kai usou Isolante na casa do meio-baixo",
        "Bruno energizou a Lâmpada (+2)",
        "Lia girou uma curva",
    ]
    return estado


def nova_partida_contra_bots(niveis: Mapping[int, str], semente: int) -> EstadoPartida:
    """Partida do zero, da rodada 1 à 12, entre o "Você" e de 1 a 3 bots.

    `niveis` diz o nível de cada bot pelo lugar (1 = Lia, 2 = Bruno, 3 = Kai). Com a mesma
    semente, as mãos e todos os sorteios da partida se repetem.
    """
    if not niveis:
        raise ValueError("Escolha pelo menos um bot.")
    for lugar, nivel in niveis.items():
        if lugar not in range(1, len(JOGADORES_DEMO)):
            raise ValueError("Lugar inválido para bot.")
        if nivel not in NIVEIS:
            raise ValueError(f"Nível inválido: {nivel!r}.")
    participantes = (0, *sorted(niveis))
    estado = EstadoPartida(
        casas=_tabuleiro_vazio(participantes),
        pontos=[0 for _ in JOGADORES_DEMO],
        rodada=1,
        cartas=_cartas_novas(),
        participantes=participantes,
        niveis={lugar: niveis[lugar] for lugar in sorted(niveis)},
        sorteio=random.Random(semente),
        mensagem="Partida contra o computador: você começa. Ligue a sua base à fonte.",
    )
    for jogador in participantes:
        estado.maos[jogador] = [_sortear_peca(estado.sorteio) for _ in range(TAMANHO_MAO)]
    return estado


def copiar(estado: EstadoPartida) -> EstadoPartida:
    """Cópia independente, bem mais rápida que copy.deepcopy, para os bots testarem jogadas."""
    sorteio = random.Random()
    sorteio.setstate(estado.sorteio.getstate())
    return replace(
        estado,
        casas=[[replace(casa) for casa in linha] for linha in estado.casas],
        maos=[[PecaMao(p.formato, p.saidas) for p in mao] for mao in estado.maos],
        pontos=list(estado.pontos),
        historico=list(estado.historico),
        energizados=set(estado.energizados),
        sorteio=sorteio,
        cartas=[set(c) for c in estado.cartas],
        pontes=list(estado.pontes),
        niveis=dict(estado.niveis),
    )


def _vizinhos_conectados(estado: EstadoPartida, linha: int, coluna: int) -> list[tuple[int, int]]:
    """Casas ligadas a esta por saídas que se encontram dos dois lados."""
    resultado = []
    for d in _saidas_da_casa(estado.casa(linha, coluna)):
        dl, dc = DIRECOES[d]
        nl, nc = linha + dl, coluna + dc
        if not _dentro(nl, nc):
            continue
        vizinha = estado.casa(nl, nc)
        if OPOSTA[d] in _saidas_da_casa(vizinha):
            resultado.append((nl, nc))
    return resultado


def _saltos(estado: EstadoPartida, jogador: int, pos: tuple[int, int]) -> list[tuple[int, int]]:
    """Casas alcançadas por Pontes do jogador a partir de uma casa."""
    return [destino for dono, origem, destino in estado.pontes if dono == jogador and origem == pos]


def circuito_do_jogador(estado: EstadoPartida, jogador: int) -> tuple[set[tuple[int, int]], bool, set[tuple[int, int]]]:
    """Percorre o circuito a partir da base.

    Retorna (casas do circuito, se alcança a fonte, objetivos tocados).
    A energia só passa por peças do próprio jogador; fonte e objetivos são pontas.
    """
    base = JOGADORES_DEMO[jogador].base
    visitadas = {base}
    fila = [base]
    alcanca_fonte = False
    objetivos: set[tuple[int, int]] = set()
    while fila:
        atual = fila.pop()
        for vizinha in [*_vizinhos_conectados(estado, *atual), *_saltos(estado, jogador, atual)]:
            casa = estado.casa(*vizinha)
            if casa.tipo is TipoCasa.FONTE:
                alcanca_fonte = True
            elif casa.tipo is TipoCasa.OBJETIVO:
                objetivos.add(vizinha)
            elif casa.tipo is TipoCasa.PECA and casa.dono == jogador and vizinha not in visitadas:
                visitadas.add(vizinha)
                fila.append(vizinha)
    return visitadas, alcanca_fonte, objetivos


def recalcular(estado: EstadoPartida, pontuar: bool = True) -> list[str]:
    """Atualiza energia e capturas. Retorna as mensagens de captura."""
    eventos = []
    estado.energizados = set()
    capturas: dict[tuple[int, int], int] = {}
    for jogador in range(len(JOGADORES_DEMO)):
        circuito, energizado, objetivos = circuito_do_jogador(estado, jogador)
        if energizado:
            estado.energizados |= circuito
            for pos in objetivos:
                capturas.setdefault(pos, jogador)
    for linha in range(TAMANHO):
        for coluna in range(TAMANHO):
            casa = estado.casa(linha, coluna)
            if casa.tipo is not TipoCasa.OBJETIVO:
                continue
            novo_dono = capturas.get((linha, coluna))
            if novo_dono is not None and novo_dono != casa.capturado_por and casa.objetivo:
                objetivo = OBJETIVOS[casa.objetivo]
                if pontuar:
                    estado.pontos[novo_dono] += objetivo.pontos
                    eventos.append(f"{JOGADORES_DEMO[novo_dono].nome} capturou {objetivo.nome} (+{objetivo.pontos})")
            casa.capturado_por = novo_dono
    return eventos


def selecionar(estado: EstadoPartida, indice: int) -> None:
    if 0 <= indice < len(estado.mao):
        estado.selecionada = indice
        estado.erro = False
        estado.mensagem = f"{NOMES_FORMATO[estado.mao[indice].formato]} selecionada. Toque numa casa vazia."


def girar_selecionada(estado: EstadoPartida) -> None:
    if estado.mao:
        peca = estado.mao[estado.selecionada]
        peca.saidas = girar(peca.saidas)
        estado.erro = False
        estado.mensagem = "Peça girada. Agora escolha onde colocar."


def _nome(jogador: int) -> str:
    return JOGADORES_DEMO[jogador].nome


def _fora_da_vez(estado: EstadoPartida, jogador: int) -> bool:
    """Recusa (e devolve True) quando não é a vez deste jogador."""
    if jogador == estado.vez:
        return False
    _recusar(estado, f"Não é a vez de {_nome(jogador)}.")
    return True


def _fim_do_turno(estado: EstadoPartida, texto: str) -> None:
    """Passa a vez ao próximo participante; a rodada avança quando a vez volta ao primeiro."""
    estado.historico.insert(0, texto)
    estado.historico = estado.historico[:6]
    seguinte = (estado.participantes.index(estado.vez) + 1) % len(estado.participantes)
    estado.vez = estado.participantes[seguinte]
    if seguinte == 0:
        estado.rodada += 1
    if estado.terminou:
        for jogador in estado.participantes:
            _, energizado, _ = circuito_do_jogador(estado, jogador)
            if energizado:
                estado.pontos[jogador] += BONUS_ENERGIZADO
        estado.mensagem = "Fim de partida!"
    estado.erro = False


def _girar_do_tabuleiro(estado: EstadoPartida, jogador: int, linha: int, coluna: int) -> bool:
    casa = estado.casa(linha, coluna)
    casa.saidas = girar(casa.saidas)
    eventos = recalcular(estado)
    if casa.dono == jogador:
        texto = "Você girou a sua peça" if jogador == 0 else f"{_nome(jogador)} girou a própria peça"
    else:
        dono = _nome(casa.dono) if casa.dono is not None else "?"
        texto = f"{_nome(jogador)} girou uma peça de {dono}"
    estado.mensagem = "; ".join(eventos) if eventos else texto + "."
    _fim_do_turno(estado, texto)
    return True


def jogar_na_casa(estado: EstadoPartida, linha: int, coluna: int, jogador: int = 0) -> bool:
    """Ação de um jogador numa casa: gira uma peça do tabuleiro ou coloca uma peça da mão.

    O "Você" coloca a peça selecionada; os outros, a primeira da mão. Retorna True quando a
    jogada foi aceita.
    """
    if estado.terminou or _fora_da_vez(estado, jogador):
        return False
    if not _dentro(linha, coluna):
        return _recusar(estado, "Casa fora do tabuleiro.")
    if estado.casa(linha, coluna).tipo is TipoCasa.PECA:
        return _girar_do_tabuleiro(estado, jogador, linha, coluna)
    return colocar_peca(estado, jogador, estado.selecionada if jogador == 0 else 0, linha, coluna)


def _giros(formato: str) -> set[str]:
    return {girar(FORMATOS[formato], vezes) for vezes in range(4)}


def colocar_peca(
    estado: EstadoPartida, jogador: int, indice: int, linha: int, coluna: int, saidas: str | None = None
) -> bool:
    """Coloca a peça `indice` da mão do jogador numa casa vazia, ligada ao circuito dele.

    `saidas` escolhe a posição da peça (um dos giros dela); sem ela, vale a posição da mão.
    Retorna True quando a jogada foi aceita.
    """
    if estado.terminou or _fora_da_vez(estado, jogador):
        return False
    if not _dentro(linha, coluna):
        return _recusar(estado, "Casa fora do tabuleiro.")
    if estado.casa(linha, coluna).tipo is not TipoCasa.VAZIA:
        return _recusar(estado, "Essa casa não aceita peças.")
    mao = estado.maos[jogador]
    if not mao:
        return _recusar(estado, "Sua mão está vazia.")
    if not 0 <= indice < len(mao):
        return _recusar(estado, "Essa peça não está na mão.")
    peca = mao[indice]
    if saidas is None:
        saidas = peca.saidas
    elif saidas not in _giros(peca.formato):
        return _recusar(estado, "Essa peça não tem essas saídas.")
    if not encosta_no_circuito(estado, jogador, linha, coluna, saidas):
        return _recusar(estado, "A peça precisa se ligar ao seu circuito. Gire-a ou escolha outra casa.")

    _colocar(estado, linha, coluna, saidas, jogador)
    mao.pop(indice)
    mao.append(_sortear_peca(estado.sorteio))
    if jogador == 0:
        estado.selecionada = min(estado.selecionada, len(mao) - 1)
    eventos = recalcular(estado)
    estado.mensagem = "; ".join(eventos) if eventos else "Peça colocada."
    _fim_do_turno(estado, f"{_nome(jogador)} colocou uma {NOMES_FORMATO[peca.formato].lower()}")
    return True


def passar(estado: EstadoPartida, jogador: int = 0) -> None:
    if estado.terminou or _fora_da_vez(estado, jogador):
        return
    estado.mensagem = f"{_nome(jogador)} passou a vez."
    _fim_do_turno(estado, f"{_nome(jogador)} passou a vez")


def encosta_no_circuito(
    estado: EstadoPartida,
    jogador: int,
    linha: int,
    coluna: int,
    saidas: str,
    circuito: set[tuple[int, int]] | None = None,
) -> bool:
    """Uma peça com essas saídas, nessa casa, se liga ao circuito do jogador?

    `circuito` evita recalcular o circuito quando quem chama testa muitas casas (os bots).
    """
    if circuito is None:
        circuito, _, _ = circuito_do_jogador(estado, jogador)
    for d in saidas:
        dl, dc = DIRECOES[d]
        nl, nc = linha + dl, coluna + dc
        if (nl, nc) in circuito and OPOSTA[d] in estado.casa(nl, nc).saidas:
            return True
    return False


def _recusar(estado: EstadoPartida, mensagem: str) -> bool:
    estado.mensagem = mensagem
    estado.erro = True
    return False


def classificacao(estado: EstadoPartida) -> list[tuple[int, Jogador, int]]:
    """Lista (colocação, jogador, pontos), do 1º ao último.

    Na demonstração entram os 4 jogadores (Lia, Bruno e Kai têm pontos, mesmo sem jogar);
    contra o computador, só quem participa da partida.
    """
    em_jogo = [JOGADORES_DEMO[j] for j in estado.participantes] if estado.niveis else list(JOGADORES_DEMO)
    ordem = sorted(em_jogo, key=lambda j: (-estado.pontos[j.indice], j.indice))
    return [(i + 1, j, estado.pontos[j.indice]) for i, j in enumerate(ordem)]


def usar_isolante(estado: EstadoPartida, jogador: int, linha: int, coluna: int) -> None:
    """Carta Isolante: bloqueia uma casa vazia até o fim da partida."""
    if _fora_da_vez(estado, jogador):
        return
    if "isolante" not in estado.cartas[jogador]:
        estado.mensagem = "Você já usou a carta Isolante."
        estado.erro = True
        return
    if not _dentro(linha, coluna) or estado.casa(linha, coluna).tipo != TipoCasa.VAZIA:
        estado.mensagem = "O Isolante só pode ser usado numa casa vazia."
        estado.erro = True
        return
    estado.casas[linha][coluna] = Casa(TipoCasa.BLOQUEIO)
    estado.cartas[jogador].discard("isolante")
    estado.mensagem = "Isolante usado: a casa foi bloqueada."
    _fim_do_turno(estado, f"{_nome(jogador)} usou Isolante")


def usar_curto(estado: EstadoPartida, jogador: int, linha: int, coluna: int) -> None:
    """Carta Curto: remove uma peça de adversário que não encosta numa base."""
    if _fora_da_vez(estado, jogador):
        return
    estado.erro = True
    if "curto" not in estado.cartas[jogador]:
        estado.mensagem = "Você já usou a carta Curto."
        return
    if not _dentro(linha, coluna) or estado.casa(linha, coluna).tipo != TipoCasa.PECA:
        estado.mensagem = "O Curto só pode remover uma peça."
        return
    if estado.casa(linha, coluna).dono == jogador:
        estado.mensagem = "O Curto não pode remover a sua própria peça."
        return
    for dl, dc in ((-1, 0), (1, 0), (0, -1), (0, 1)):
        vl, vc = linha + dl, coluna + dc
        if _dentro(vl, vc) and estado.casa(vl, vc).tipo == TipoCasa.BASE:
            estado.mensagem = "Essa peça está protegida: encosta numa base."
            return
    estado.casas[linha][coluna] = Casa()
    estado.cartas[jogador].discard("curto")
    eventos = recalcular(estado)
    estado.mensagem = " ".join(["Curto usado: a peça foi removida.", *eventos])
    _fim_do_turno(estado, f"{_nome(jogador)} usou Curto")


def usar_ponte(estado: EstadoPartida, jogador: int, linha: int, coluna: int, direcao: str) -> None:
    """Carta Ponte: liga uma peça sua, por cima de uma peça adversária, a uma casa vazia."""
    if _fora_da_vez(estado, jogador):
        return
    estado.erro = True
    if "ponte" not in estado.cartas[jogador]:
        estado.mensagem = "Você já usou a carta Ponte."
        return
    if direcao not in DIRECOES:
        estado.mensagem = "Direção inválida para a Ponte."
        return
    if not _dentro(linha, coluna):
        estado.mensagem = "Casa de origem inválida."
        return
    origem = estado.casa(linha, coluna)
    if origem.tipo != TipoCasa.PECA or origem.dono != jogador:
        estado.mensagem = "A Ponte precisa sair de uma peça sua."
        return
    dl, dc = DIRECOES[direcao]
    meio = (linha + dl, coluna + dc)
    destino = (linha + 2 * dl, coluna + 2 * dc)
    if not _dentro(*meio) or estado.casa(*meio).tipo != TipoCasa.PECA or estado.casa(*meio).dono == jogador:
        estado.mensagem = "A Ponte precisa passar por cima de uma peça adversária."
        return
    if not _dentro(*destino) or estado.casa(*destino).tipo != TipoCasa.VAZIA:
        estado.mensagem = "O destino da Ponte precisa ser uma casa vazia."
        return
    _colocar(estado, destino[0], destino[1], "NESW", jogador)
    estado.pontes.append((jogador, (linha, coluna), destino))
    estado.cartas[jogador].discard("ponte")
    eventos = recalcular(estado)
    estado.mensagem = " ".join(["Ponte usada: o circuito passou por cima da peça adversária.", *eventos])
    _fim_do_turno(estado, f"{_nome(jogador)} usou Ponte")
