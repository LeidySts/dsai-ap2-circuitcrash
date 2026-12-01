"""Classificação e resultado da partida contra o computador (spec 017, T010: CT-11). Python puro."""

from datetime import date

from circuitcrash.domain import economia
from circuitcrash.domain import tabuleiro as t
from circuitcrash.domain.modelos import Jogador, TipoPartida

VOCE, LIA, BRUNO, KAI = 0, 1, 2, 3


def _veterano() -> Jogador:
    return Jogador(
        "veterano", "voltz_br", "voltz@exemplo.com", date(2026, 9, 1), fagulhas=320, rating=1482, partidas=48
    )


def test_contra_bots_so_quem_joga_entra_na_classificacao() -> None:
    estado = t.nova_partida_contra_bots({KAI: "facil"}, semente=1)
    estado.pontos[KAI] = 5
    assert [(colocacao, j.indice, pontos) for colocacao, j, pontos in t.classificacao(estado)] == [
        (1, KAI, 5),
        (2, VOCE, 0),
    ]


def test_na_demonstracao_os_quatro_continuam_na_classificacao() -> None:
    assert [j.indice for _, j, _ in t.classificacao(t.nova_partida())] == [LIA, BRUNO, VOCE, KAI]


def test_partida_casual_contra_um_bot_paga_metade_e_nao_muda_o_rating() -> None:
    estado = t.nova_partida_contra_bots({KAI: "facil"}, semente=1)
    estado.pontos[KAI] = 5
    estado.rodada = t.MAX_RODADAS + 1
    resultado = economia.resultado_da_demo(_veterano(), estado, ja_ganhas_hoje=0, tipo=TipoPartida.CASUAL)
    # Dois jogadores: o "Você" fica em 2º (25 Fagulhas, metade = 12) e o rating não muda.
    assert (resultado.colocacao, resultado.fagulhas, resultado.variacao_rating) == (2, 12, 0)
    assert resultado.tipo is TipoPartida.CASUAL
