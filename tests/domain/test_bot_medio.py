"""Bot médio (spec 017, T006: CT-06, CT-07 e CT-09): mais pontos agora, depois ligar e encurtar o caminho."""

import pytest

from circuitcrash.domain import bots
from circuitcrash.domain import tabuleiro as t

VOCE, LIA, BRUNO, KAI = 0, 1, 2, 3


def _com_pecas(pecas: dict[tuple[int, int], tuple[str, int]], mao: list[t.PecaMao]) -> t.EstadoPartida:
    """Partida contra a Lia com estas peças já no tabuleiro e esta mão para o "Você"."""
    estado = t.nova_partida_contra_bots({LIA: "medio"}, semente=5)
    for (linha, coluna), (saidas, dono) in pecas.items():
        estado.casas[linha][coluna] = t.Casa(t.TipoCasa.PECA, saidas, dono)
    estado.maos[VOCE] = mao
    t.recalcular(estado, pontuar=False)
    return estado


# Circuito do "Você" já ligado à fonte: base (0,0) → (1,0) → (1,1) → (1,2) → (2,2) → (3,2) → fonte.
# A peça em T (3,2) tem saída para oeste, (3,1); a bateria (2,1) fica logo acima de (3,1).
LIGADO = {
    (1, 0): ("NE", VOCE),
    (1, 1): ("EW", VOCE),
    (1, 2): ("SW", VOCE),
    (2, 2): ("NS", VOCE),
    (3, 2): ("NEW", VOCE),
}


def test_escolhe_a_jogada_que_captura_um_objetivo() -> None:
    # CT-06: a curva NE em (3, 1) se liga à peça em T e chega à bateria (2, 1): +3.
    estado = _com_pecas(LIGADO, [t.PecaMao("curva", "NE")])
    assert estado.casa(*t.CENTRO).tipo is t.TipoCasa.FONTE and (2, 2) in estado.energizados
    jogada = bots.escolher_medio(estado, VOCE)
    assert bots.aplicar(estado, VOCE, jogada)
    assert estado.pontos[VOCE] == 3
    assert estado.casa(2, 1).capturado_por == VOCE


def test_na_demonstracao_liga_a_fonte_e_captura() -> None:
    # A dica do README: a curva da mão à direita da sua peça em T liga você à fonte e pontua.
    estado = t.nova_partida()
    antes = estado.pontos[VOCE]
    assert bots.aplicar(estado, VOCE, bots.escolher_medio(estado, VOCE))
    assert estado.pontos[VOCE] > antes


def test_sem_jogada_que_pontue_encurta_o_caminho_ate_a_fonte() -> None:
    # CT-07: no começo, ninguém pontua; o médio coloca uma peça que deixa o caminho com 4 casas.
    estado = t.nova_partida_contra_bots({LIA: "medio"}, semente=5)
    assert bots.distancia(estado, VOCE) == 5
    jogada = bots.escolher_medio(estado, VOCE)
    assert jogada.tipo is bots.TipoJogada.COLOCAR
    assert bots.aplicar(estado, VOCE, jogada)
    assert bots.distancia(estado, VOCE) == 4


def test_usa_a_ponte_quando_ela_liga_a_fonte() -> None:
    # CT-09: o circuito desce até (3, 0); a peça da Lia em (3, 1) está no caminho e (3, 2),
    # ao lado da fonte, está vazia. Só a Ponte de (3, 0) para leste liga o "Você" à fonte.
    pecas = {(1, 0): ("NS", VOCE), (2, 0): ("NS", VOCE), (3, 0): ("NE", VOCE), (3, 1): ("EW", LIA)}
    estado = _com_pecas(pecas, [t.PecaMao("reta", "NS")])
    jogada = bots.escolher_medio(estado, VOCE)
    assert (jogada.tipo, jogada.carta, jogada.linha, jogada.coluna, jogada.direcao) == (
        bots.TipoJogada.CARTA,
        "ponte",
        3,
        0,
        "E",
    )
    assert bots.aplicar(estado, VOCE, jogada)
    _, ligado, _ = t.circuito_do_jogador(estado, VOCE)
    assert ligado


def test_sem_nenhuma_vantagem_nao_gasta_carta() -> None:
    # Sem peças na mão e sem peças no tabuleiro: as cartas não ajudam em nada, então passa.
    estado = t.nova_partida_contra_bots({LIA: "medio"}, semente=5)
    estado.maos[VOCE] = []
    assert any(j.tipo is bots.TipoJogada.CARTA for j in bots.jogadas_possiveis(estado, VOCE))
    assert bots.escolher_medio(estado, VOCE) == bots.Jogada(bots.TipoJogada.PASSAR)


def test_nao_desliga_o_proprio_circuito() -> None:
    # Ligado à fonte e sem nada melhor a fazer, o médio não gira uma peça sua que corta a energia.
    estado = _com_pecas(LIGADO, [])
    estado.cartas[VOCE] = set()
    jogada = bots.escolher_medio(estado, VOCE)
    assert bots.aplicar(estado, VOCE, jogada)
    _, ligado, _ = t.circuito_do_jogador(estado, VOCE)
    assert ligado


def test_mesma_semente_mesma_escolha() -> None:
    um = t.nova_partida_contra_bots({LIA: "medio", KAI: "medio"}, semente=9)
    outro = t.nova_partida_contra_bots({LIA: "medio", KAI: "medio"}, semente=9)
    assert bots.escolher_medio(um, VOCE) == bots.escolher_medio(outro, VOCE)


@pytest.mark.parametrize("semente", range(3))
def test_partida_inteira_so_com_jogadas_validas(semente: int) -> None:
    # Todos jogam com o médio, um turno de cada vez, para nenhum erro ficar escondido pela
    # proteção de jogar_vez_dos_bots (que faz o bot passar quando a jogada é recusada).
    estado = t.nova_partida_contra_bots({LIA: "medio", BRUNO: "medio", KAI: "medio"}, semente=semente)
    while not estado.terminou:
        jogador = estado.vez
        jogada = bots.escolher_medio(estado, jogador)
        assert jogada in bots.jogadas_possiveis(estado, jogador)
        assert bots.aplicar(estado, jogador, jogada), estado.mensagem
