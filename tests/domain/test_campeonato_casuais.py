"""Partidas casuais fora da classificação do campeonato (spec 017, T009: CT-12). Python puro.

As partidas contra o computador são casuais; só as ranqueadas contam no campeonato.
"""

from datetime import date, datetime

from circuitcrash.domain.campeonato import Inscricao, PartidaDoCampeonato, classificacao, criar_campeonato

COPA = criar_campeonato("Copa de Dezembro", date(2026, 12, 1), date(2026, 12, 7), partidas_que_contam=3)
INSCRICAO = Inscricao("kai", datetime(2026, 11, 20, 10, 0))


def _partida(hora: int, pontos: int, ranqueada: bool = True) -> PartidaDoCampeonato:
    return PartidaDoCampeonato("kai", datetime(2026, 12, 2, hora, 0), 2, pontos, ranqueada=ranqueada)


def test_uma_partida_e_ranqueada_se_nada_for_dito() -> None:
    assert PartidaDoCampeonato("kai", datetime(2026, 12, 2, 10, 0), 2, 8).ranqueada is True


def test_partida_casual_nao_conta_na_classificacao() -> None:
    [linha] = classificacao(COPA, [INSCRICAO], [_partida(10, 30, ranqueada=False), _partida(11, 5)])
    assert (linha.partidas, linha.pontos) == (1, 5)


def test_partida_casual_nao_ocupa_o_lugar_das_que_contam() -> None:
    # Três casuais antes de três ranqueadas: contam as três ranqueadas.
    casuais = [_partida(hora, 50, ranqueada=False) for hora in (8, 9, 10)]
    ranqueadas = [_partida(hora, 4) for hora in (11, 12, 13)]
    [linha] = classificacao(COPA, [INSCRICAO], casuais + ranqueadas)
    assert (linha.partidas, linha.pontos) == (3, 12)


def test_so_com_casuais_o_inscrito_fica_com_zero() -> None:
    [linha] = classificacao(COPA, [INSCRICAO], [_partida(10, 30, ranqueada=False)])
    assert (linha.partidas, linha.pontos, linha.vitorias) == (0, 0, 0)
