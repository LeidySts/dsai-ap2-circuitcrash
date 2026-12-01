"""Bot difícil (spec 017, T007: CT-08 e CT-09) e a escolha da estratégia pelo nível.

O difícil olha os adversários: a nota é a sua força menos a do adversário mais forte.
Vários casos comparam com o médio na mesma situação, para mostrar que os níveis são diferentes.
"""

import pytest

from circuitcrash.domain import bots
from circuitcrash.domain import tabuleiro as t

VOCE, LIA, BRUNO, KAI = 0, 1, 2, 3


def _com_pecas(pecas: dict[tuple[int, int], tuple[str, int]], mao: list[t.PecaMao]) -> t.EstadoPartida:
    """Partida contra a Lia com estas peças no tabuleiro e esta mão para o "Você"."""
    estado = t.nova_partida_contra_bots({LIA: "dificil"}, semente=5)
    for (linha, coluna), (saidas, dono) in pecas.items():
        estado.casas[linha][coluna] = t.Casa(t.TipoCasa.PECA, saidas, dono)
    estado.maos[VOCE] = mao
    t.recalcular(estado, pontuar=False)
    return estado


def _ligado(estado: t.EstadoPartida, jogador: int) -> bool:
    _, ligado, _ = t.circuito_do_jogador(estado, jogador)
    return ligado


# A Lia ligada à fonte: base (0,6) → (1,6) → (2,6) → (2,5) → (2,4) → (3,4) → fonte.
LIA_LIGADA = {
    (1, 6): ("NS", LIA),
    (2, 6): ("NW", LIA),
    (2, 5): ("EW", LIA),
    (2, 4): ("ES", LIA),
    (3, 4): ("NW", LIA),
}

# O "Você" ligado à fonte, com a bateria (2, 1) a uma curva de distância (como no teste do médio).
VOCE_LIGADO = {
    (1, 0): ("NE", VOCE),
    (1, 1): ("EW", VOCE),
    (1, 2): ("SW", VOCE),
    (2, 2): ("NS", VOCE),
    (3, 2): ("NEW", VOCE),
}


# ---------- olhar o adversário ----------


def test_corta_o_circuito_do_lider() -> None:
    # CT-08: a Lia está na frente (9 pontos) e ligada à fonte; o "Você" não tem peças na mão.
    estado = _com_pecas(LIA_LIGADA, [])
    estado.pontos[LIA] = 9
    assert _ligado(estado, LIA)
    assert bots.aplicar(estado, VOCE, bots.escolher_dificil(estado, VOCE))
    assert not _ligado(estado, LIA)


def test_o_medio_nao_corta_o_lider_na_mesma_situacao() -> None:
    estado = _com_pecas(LIA_LIGADA, [])
    estado.pontos[LIA] = 9
    assert bots.aplicar(estado, VOCE, bots.escolher_medio(estado, VOCE))
    assert _ligado(estado, LIA)


def _lia_com_uma_saida_so(nivel: str) -> t.EstadoPartida:
    """Começo da partida com a saída oeste da base da Lia (0, 5) já bloqueada.

    Sobra uma saída, (1, 6): é a casa de que a Lia mais precisa. O "Você" não tem peças
    na mão e não há peças no tabuleiro, então só restam as cartas e passar.
    """
    estado = t.nova_partida_contra_bots({LIA: nivel}, semente=5)
    estado.casas[0][5] = t.Casa(t.TipoCasa.BLOQUEIO)
    estado.maos[VOCE] = []
    return estado


def test_usa_o_isolante_na_casa_de_que_o_adversario_mais_precisa() -> None:
    estado = _lia_com_uma_saida_so("dificil")
    assert bots.distancia(estado, LIA) == 5
    jogada = bots.escolher_dificil(estado, VOCE)
    assert (jogada.tipo, jogada.carta, jogada.linha, jogada.coluna) == (bots.TipoJogada.CARTA, "isolante", 1, 6)
    assert bots.aplicar(estado, VOCE, jogada)
    assert bots.distancia(estado, LIA) == bots.SEM_CAMINHO


def test_o_medio_passa_na_mesma_situacao() -> None:
    estado = _lia_com_uma_saida_so("medio")
    assert bots.escolher_medio(estado, VOCE) == bots.Jogada(bots.TipoJogada.PASSAR)


# ---------- cuidar de si ----------


def test_captura_quando_pode() -> None:
    estado = _com_pecas(VOCE_LIGADO, [t.PecaMao("curva", "NE")])
    assert bots.aplicar(estado, VOCE, bots.escolher_dificil(estado, VOCE))
    assert estado.pontos[VOCE] == 3


def test_usa_a_ponte_quando_ela_liga_a_fonte() -> None:
    # CT-09, igual ao médio: só a Ponte de (3, 0) por cima da peça da Lia liga o "Você".
    pecas = {(1, 0): ("NS", VOCE), (2, 0): ("NS", VOCE), (3, 0): ("NE", VOCE), (3, 1): ("EW", LIA)}
    estado = _com_pecas(pecas, [t.PecaMao("reta", "NS")])
    jogada = bots.escolher_dificil(estado, VOCE)
    assert (jogada.carta, jogada.direcao) == ("ponte", "E")
    assert bots.aplicar(estado, VOCE, jogada)
    assert _ligado(estado, VOCE)


def test_nao_desliga_o_proprio_circuito() -> None:
    estado = _com_pecas(VOCE_LIGADO, [])
    estado.cartas[VOCE] = set()
    assert bots.aplicar(estado, VOCE, bots.escolher_dificil(estado, VOCE))
    assert _ligado(estado, VOCE)


def test_forca_soma_pontos_ligacao_e_distancia() -> None:
    estado = _com_pecas(VOCE_LIGADO, [])
    estado.pontos[VOCE] = 2
    # 2 pontos x 10, ligado 4, distância até o objetivo livre mais perto descontada.
    assert bots.forca(estado, VOCE) == 2 * bots.PESO_DO_PONTO + bots.PESO_DE_ESTAR_LIGADO - bots.distancia(estado, VOCE)


def test_sem_caminho_a_distancia_conta_no_maximo_o_limite() -> None:
    estado = t.nova_partida_contra_bots({LIA: "dificil"}, semente=5)
    for linha, coluna in ((0, 1), (1, 0)):
        estado.casas[linha][coluna] = t.Casa(t.TipoCasa.BLOQUEIO)
    assert bots.distancia(estado, VOCE) == bots.SEM_CAMINHO
    assert bots.forca(estado, VOCE) == -bots.DISTANCIA_MAXIMA


# ---------- regras e repetição ----------


def test_mesma_semente_mesma_escolha() -> None:
    um = t.nova_partida_contra_bots({LIA: "dificil", KAI: "dificil"}, semente=9)
    outro = t.nova_partida_contra_bots({LIA: "dificil", KAI: "dificil"}, semente=9)
    assert bots.escolher_dificil(um, VOCE) == bots.escolher_dificil(outro, VOCE)


@pytest.mark.parametrize("semente", range(2))
def test_partida_inteira_so_com_jogadas_validas(semente: int) -> None:
    estado = t.nova_partida_contra_bots({LIA: "dificil", BRUNO: "dificil", KAI: "dificil"}, semente=semente)
    while not estado.terminou:
        jogador = estado.vez
        jogada = bots.escolher_dificil(estado, jogador)
        assert jogada in bots.jogadas_possiveis(estado, jogador)
        assert bots.aplicar(estado, jogador, jogada), estado.mensagem


# ---------- estratégia pelo nível ----------


@pytest.mark.parametrize(
    ("nivel", "escolher"),
    [("facil", bots.escolher_facil), ("medio", bots.escolher_medio), ("dificil", bots.escolher_dificil)],
)
def test_cada_bot_joga_com_a_estrategia_do_seu_nivel(nivel: str, escolher: bots.Escolher) -> None:
    estado = t.nova_partida_contra_bots({LIA: nivel}, semente=11)
    t.passar(estado)
    # Mesma situação e mesmo sorteio: a escolha pelo nível é igual à da estratégia daquele nível.
    assert bots.escolher_pelo_nivel(t.copiar(estado), LIA) == escolher(t.copiar(estado), LIA)


def test_os_bots_jogam_sem_dizer_a_estrategia() -> None:
    estado = t.nova_partida_contra_bots({LIA: "facil", BRUNO: "medio", KAI: "dificil"}, semente=11)
    t.passar(estado)
    feitas = bots.jogar_vez_dos_bots(estado)
    assert len(feitas) == 3
    assert (estado.vez, estado.rodada) == (VOCE, 2)


def test_as_estrategias_cobrem_todos_os_niveis() -> None:
    assert set(bots.ESTRATEGIAS) == set(bots.Nivel)
