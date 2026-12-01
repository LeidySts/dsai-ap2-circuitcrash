"""Força e tempo dos bots (spec 017, T008: CT-13).

Torneio de partidas de 2 jogadores, um nível contra o outro, em cantos opostos do tabuleiro.
Cada semente é jogada duas vezes, trocando os lugares, porque começar a partida e o canto
ocupado podem dar vantagem. Com 2 jogadores, 12 rodadas e o tabuleiro vazio, muitas
partidas acabam empatadas (em geral 0 a 0); por isso o CT-13 conta só as partidas decididas:
nelas, o nível mais alto precisa vencer a maioria (decisão da autora em 30/11/2026).
"""

import time

import pytest

from circuitcrash.domain import bots
from circuitcrash.domain import tabuleiro as t

VOCE, KAI = 0, 3  # cantos opostos: (0, 0) e (6, 6)
SEMENTES = range(8)


def _partida(nivel_do_voce: str, nivel_do_kai: str, semente: int) -> tuple[int, int]:
    """Uma partida inteira; o lugar do "Você" também é jogado por uma estratégia. Devolve os pontos."""
    estado = t.nova_partida_contra_bots({KAI: nivel_do_kai}, semente=semente)
    estrategia_do_voce = bots.ESTRATEGIAS[bots.Nivel(nivel_do_voce)]
    while not estado.terminou:
        assert bots.aplicar(estado, VOCE, estrategia_do_voce(estado, VOCE)), estado.mensagem
        bots.jogar_vez_dos_bots(estado)
    return estado.pontos[VOCE], estado.pontos[KAI]


def _vitorias(forte: str, fraco: str) -> tuple[int, int, int]:
    """Vitórias do forte, do fraco e empates, com os dois em cada lugar para cada semente."""
    forte_vence = fraco_vence = empates = 0
    for semente in SEMENTES:
        for forte_no_voce in (True, False):
            if forte_no_voce:
                pontos_forte, pontos_fraco = _partida(forte, fraco, semente)
            else:
                pontos_fraco, pontos_forte = _partida(fraco, forte, semente)
            if pontos_forte > pontos_fraco:
                forte_vence += 1
            elif pontos_fraco > pontos_forte:
                fraco_vence += 1
            else:
                empates += 1
    return forte_vence, fraco_vence, empates


@pytest.mark.parametrize(("forte", "fraco"), [("medio", "facil"), ("dificil", "medio"), ("dificil", "facil")])
def test_o_nivel_mais_alto_vence_a_maioria_das_partidas_decididas(forte: str, fraco: str) -> None:
    # CT-13
    forte_vence, fraco_vence, empates = _vitorias(forte, fraco)
    assert forte_vence + fraco_vence + empates == 2 * len(SEMENTES)
    decididas = forte_vence + fraco_vence
    # Pelo menos metade das partidas tem vencedor, e o mais forte vence a maioria delas.
    assert decididas >= len(SEMENTES), (forte_vence, fraco_vence, empates)
    assert forte_vence > decididas / 2, (forte_vence, fraco_vence, empates)


def test_o_torneio_se_repete_com_as_mesmas_sementes() -> None:
    assert _partida("dificil", "medio", 3) == _partida("dificil", "medio", 3)


def test_turno_do_dificil_rapido_numa_partida_com_4_jogadores() -> None:
    # Meta do plano: menos de 0,2 s por turno. A média tem de ficar abaixo disso; o pior turno
    # pode passar um pouco (máquina da CI mais lenta), mas não do dobro.
    estado = t.nova_partida_contra_bots({1: "dificil", 2: "dificil", 3: "dificil"}, semente=1)
    tempos = []
    while not estado.terminou:
        inicio = time.perf_counter()
        jogada = bots.escolher_dificil(estado, estado.vez)
        tempos.append(time.perf_counter() - inicio)
        assert bots.aplicar(estado, estado.vez, jogada)
    assert sum(tempos) / len(tempos) < 0.2
    assert max(tempos) < 0.4
