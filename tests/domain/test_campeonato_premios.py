"""Prêmios e encerramento dos campeonatos (spec 016, T004: CT-12, CT-13, CT-15 e CT-17). Python puro."""

from dataclasses import replace
from datetime import date

import pytest

from circuitcrash.domain.campeonato import (
    AVATAR_CAMPEAO,
    PREMIOS_FAGULHAS,
    LinhaClassificacao,
    Premio,
    criar_campeonato,
    premios,
    validar_encerramento,
)

COPA = criar_campeonato("Copa de Dezembro", date(2026, 12, 1), date(2026, 12, 7))


def linha(posicao: int, jogador_id: str, partidas: int = 3, pontos: int = 10) -> LinhaClassificacao:
    return LinhaClassificacao(posicao, jogador_id, partidas, pontos, vitorias=0)


TABELA = [linha(1, "nina", pontos=30), linha(2, "lia", pontos=25), linha(3, "kai", pontos=20), linha(4, "bruno")]


# ---------- prêmios ----------


def test_valores_do_podio_e_avatar_do_campeao() -> None:
    assert PREMIOS_FAGULHAS == {1: 300, 2: 150, 3: 75}
    assert AVATAR_CAMPEAO == "coroa"


def test_podio_ganha_coroa_e_fagulhas() -> None:
    # CT-12
    assert premios(TABELA, ja_tem_coroa=[]) == [
        Premio(posicao=1, jogador_id="nina", fagulhas=300, coroa=True),
        Premio(posicao=2, jogador_id="lia", fagulhas=150, coroa=False),
        Premio(posicao=3, jogador_id="kai", fagulhas=75, coroa=False),
    ]


def test_campeao_que_ja_tem_a_coroa_recebe_so_as_fagulhas() -> None:
    # CT-15
    campeao = premios(TABELA, ja_tem_coroa=["nina"])[0]
    assert campeao == Premio(posicao=1, jogador_id="nina", fagulhas=300, coroa=False)


def test_ter_a_coroa_nao_muda_o_premio_de_quem_nao_e_campeao() -> None:
    assert [p.fagulhas for p in premios(TABELA, ja_tem_coroa=["lia", "kai"])] == [300, 150, 75]


def test_com_menos_de_3_que_jogaram_so_eles_recebem() -> None:
    # CT-17: o terceiro inscrito não jogou nenhuma partida.
    tabela = [linha(1, "nina", pontos=30), linha(2, "lia", pontos=25), linha(3, "kai", partidas=0, pontos=0)]
    assert [(p.posicao, p.jogador_id) for p in premios(tabela, ja_tem_coroa=[])] == [(1, "nina"), (2, "lia")]


def test_quem_nao_jogou_sai_do_podio_e_o_premio_passa_ao_proximo() -> None:
    # O bruno não jogou, mas se inscreveu antes e ficou à frente do kai, que jogou e fez 0 pontos.
    tabela = [
        linha(1, "nina", pontos=30),
        linha(2, "lia", pontos=25),
        linha(3, "bruno", partidas=0, pontos=0),
        linha(4, "kai", partidas=2, pontos=0),
    ]
    assert premios(tabela, ja_tem_coroa=[])[2] == Premio(posicao=3, jogador_id="kai", fagulhas=75, coroa=False)


def test_ninguem_jogou_ninguem_recebe() -> None:
    tabela = [linha(1, "nina", partidas=0, pontos=0), linha(2, "lia", partidas=0, pontos=0)]
    assert premios(tabela, ja_tem_coroa=[]) == []


def test_tabela_vazia_nao_tem_premio() -> None:
    assert premios([], ja_tem_coroa=[]) == []


# ---------- encerramento ----------


def test_pode_encerrar_no_dia_seguinte_ao_fim() -> None:
    validar_encerramento(COPA, date(2026, 12, 8))


def test_pode_encerrar_bem_depois_do_fim() -> None:
    validar_encerramento(COPA, date(2027, 1, 15))


@pytest.mark.parametrize("hoje", [date(2026, 11, 20), date(2026, 12, 1), date(2026, 12, 7)])
def test_nao_encerra_antes_do_fim_acabar(hoje: date) -> None:
    # CT-13: no próprio dia do fim ainda dá para jogar.
    with pytest.raises(ValueError, match="O campeonato só pode ser encerrado depois do dia do fim."):
        validar_encerramento(COPA, hoje)


def test_nao_encerra_duas_vezes() -> None:
    with pytest.raises(ValueError, match="Este campeonato já foi encerrado."):
        validar_encerramento(replace(COPA, encerrado=True), date(2026, 12, 8))
