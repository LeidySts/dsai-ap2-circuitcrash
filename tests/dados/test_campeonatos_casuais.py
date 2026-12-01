"""Partidas casuais nos repositórios e no campeonato (spec 017, T009: CT-12), na memória e no SQL.

O repositório informa se cada partida gravada é ranqueada; a classificação ignora as casuais.
"""

from datetime import date, datetime

from circuitcrash.dados.repositorio import Repositorio
from circuitcrash.domain.campeonato import classificacao, criar_campeonato
from circuitcrash.domain.modelos import ResultadoPartida, TipoPartida
from conftest import HOJE

# As partidas dos testes são gravadas em AGORA (04/10/2026, 12:00), dentro deste período.
COPA = criar_campeonato("Copa de Outubro", date(2026, 10, 1), HOJE)


def _resultado(tipo: TipoPartida, pontos: int) -> ResultadoPartida:
    return ResultadoPartida(tipo, 1, pontos, 2, 1400, 0, 10, False)


def test_o_repositorio_diz_se_a_partida_e_ranqueada(repo: Repositorio) -> None:
    repo.registrar_partida("kai", _resultado(TipoPartida.RANQUEADA, 9))
    repo.registrar_partida("kai", _resultado(TipoPartida.CASUAL, 30))
    partidas = repo.partidas_no_periodo(["kai"], COPA.inicio, COPA.fim)
    assert sorted((p.pontos, p.ranqueada) for p in partidas) == [(9, True), (30, False)]


def test_partida_contra_o_computador_nao_entra_no_campeonato(repo: Repositorio) -> None:
    # CT-12: no período, o kai jogou uma ranqueada (9 pontos) e uma casual (30 pontos).
    copa = repo.criar_campeonato(COPA)
    assert copa.id is not None
    repo.inscrever(copa.id, "kai", datetime(2026, 9, 20, 10, 0))
    repo.registrar_partida("kai", _resultado(TipoPartida.RANQUEADA, 9))
    repo.registrar_partida("kai", _resultado(TipoPartida.CASUAL, 30))
    inscricoes = repo.inscricoes(copa.id)
    partidas = repo.partidas_no_periodo(["kai"], copa.inicio, copa.fim)
    [linha] = classificacao(copa, inscricoes, partidas)
    assert (linha.partidas, linha.pontos) == (1, 9)
