"""Regras dos campeonatos (spec 016). Python puro: datas entram como parâmetro."""

from datetime import date

import pytest

from circuitcrash.domain.campeonato import Campeonato, criar_campeonato

INICIO = date(2026, 12, 1)
FIM = date(2026, 12, 7)


# ---------- T001: criar e validar (CT-01 e CT-02) ----------


def test_cria_campeonato_com_os_dados_informados() -> None:
    campeonato = criar_campeonato("Copa de Dezembro", INICIO, FIM, partidas_que_contam=3, vagas=16)
    assert campeonato == Campeonato(
        nome="Copa de Dezembro",
        inicio=INICIO,
        fim=FIM,
        partidas_que_contam=3,
        vagas=16,
        encerrado=False,
    )


def test_campeonato_comeca_com_inscricoes_abertas() -> None:
    assert criar_campeonato("Copa", INICIO, FIM).encerrado is False


def test_padrao_e_3_partidas_e_16_vagas() -> None:
    campeonato = criar_campeonato("Copa", INICIO, FIM)
    assert (campeonato.partidas_que_contam, campeonato.vagas) == (3, 16)


def test_tira_os_espacos_em_volta_do_nome() -> None:
    assert criar_campeonato("  Copa de Dezembro  ", INICIO, FIM).nome == "Copa de Dezembro"


def test_campeonato_de_um_dia_so() -> None:
    assert criar_campeonato("Copa relâmpago", INICIO, INICIO).fim == INICIO


@pytest.mark.parametrize(("partidas", "vagas"), [(1, 2), (10, 16)])
def test_aceita_os_limites(partidas: int, vagas: int) -> None:
    campeonato = criar_campeonato("Copa", INICIO, FIM, partidas_que_contam=partidas, vagas=vagas)
    assert (campeonato.partidas_que_contam, campeonato.vagas) == (partidas, vagas)


@pytest.mark.parametrize("nome", ["", "   "])
def test_recusa_nome_vazio(nome: str) -> None:
    with pytest.raises(ValueError, match="Informe o nome do campeonato."):
        criar_campeonato(nome, INICIO, FIM)


def test_recusa_fim_antes_do_inicio() -> None:
    with pytest.raises(ValueError, match="A data de fim não pode ser antes da data de início."):
        criar_campeonato("Copa", FIM, INICIO)


@pytest.mark.parametrize("vagas", [0, 1, 17])
def test_recusa_vagas_fora_de_2_a_16(vagas: int) -> None:
    with pytest.raises(ValueError, match="O campeonato precisa ter de 2 a 16 vagas."):
        criar_campeonato("Copa", INICIO, FIM, vagas=vagas)


@pytest.mark.parametrize("partidas", [0, 11])
def test_recusa_partidas_fora_de_1_a_10(partidas: int) -> None:
    with pytest.raises(ValueError, match="Contam de 1 a 10 partidas por jogador."):
        criar_campeonato("Copa", INICIO, FIM, partidas_que_contam=partidas)
