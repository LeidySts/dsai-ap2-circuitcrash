"""Leitura do formulário de criar campeonato (spec 016, T007). Python puro."""

from datetime import date

import pytest

from circuitcrash.domain.campeonato import Campeonato, ler_campeonato


def test_le_o_formulario_e_cria_o_campeonato() -> None:
    campeonato = ler_campeonato("Copa de Dezembro", "2026-12-01", "2026-12-07", "3", "8")
    assert campeonato == Campeonato("Copa de Dezembro", date(2026, 12, 1), date(2026, 12, 7), 3, 8)


def test_partidas_e_vagas_em_branco_usam_o_padrao() -> None:
    campeonato = ler_campeonato("Copa", "2026-12-01", "2026-12-07", "", "  ")
    assert (campeonato.partidas_que_contam, campeonato.vagas) == (3, 16)


@pytest.mark.parametrize(("inicio", "fim"), [("", "2026-12-07"), ("2026-12-01", ""), ("31/12/2026", "2026-12-07")])
def test_recusa_data_vazia_ou_em_outro_formato(inicio: str, fim: str) -> None:
    with pytest.raises(ValueError, match="Informe as datas de início e de fim."):
        ler_campeonato("Copa", inicio, fim, "3", "16")


def test_recusa_data_que_nao_existe() -> None:
    with pytest.raises(ValueError, match="Informe as datas de início e de fim."):
        ler_campeonato("Copa", "2026-02-30", "2026-03-07", "3", "16")


@pytest.mark.parametrize(("partidas", "vagas"), [("abc", "16"), ("3", "1.5"), ("3", "dez")])
def test_recusa_partidas_ou_vagas_que_nao_sao_inteiros(partidas: str, vagas: str) -> None:
    with pytest.raises(ValueError, match="Informe números inteiros nas partidas e nas vagas."):
        ler_campeonato("Copa", "2026-12-01", "2026-12-07", partidas, vagas)


def test_as_regras_do_t001_continuam_valendo() -> None:
    with pytest.raises(ValueError, match="O campeonato precisa ter de 2 a 16 vagas."):
        ler_campeonato("Copa", "2026-12-01", "2026-12-07", "3", "17")
    with pytest.raises(ValueError, match="Informe o nome do campeonato."):
        ler_campeonato("   ", "2026-12-01", "2026-12-07", "3", "16")
