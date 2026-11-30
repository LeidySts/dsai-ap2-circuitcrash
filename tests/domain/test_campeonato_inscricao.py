"""Inscrição nos campeonatos (spec 016, T002: CT-04 a CT-07). Python puro."""

from dataclasses import replace
from datetime import date

import pytest

from circuitcrash.domain.campeonato import criar_campeonato, validar_inscricao

INICIO = date(2026, 12, 1)
FIM = date(2026, 12, 7)
ANTES = date(2026, 11, 30)  # último dia para se inscrever
COPA = criar_campeonato("Copa de Dezembro", INICIO, FIM, vagas=4)


def test_inscricao_antes_do_inicio_e_aceita() -> None:
    validar_inscricao(COPA, ["lia", "bruno"], "kai", ANTES)


def test_primeira_inscricao_e_aceita() -> None:
    validar_inscricao(COPA, [], "kai", ANTES)


def test_inscricao_repetida_e_recusada() -> None:
    with pytest.raises(ValueError, match="Você já está inscrito."):
        validar_inscricao(COPA, ["lia", "kai"], "kai", ANTES)


def test_ultima_vaga_e_aceita() -> None:
    validar_inscricao(COPA, ["lia", "bruno", "nina"], "kai", ANTES)


def test_inscricao_com_as_vagas_esgotadas_e_recusada() -> None:
    with pytest.raises(ValueError, match="Inscrições esgotadas."):
        validar_inscricao(COPA, ["lia", "bruno", "nina", "veterano"], "kai", ANTES)


@pytest.mark.parametrize("hoje", [INICIO, date(2026, 12, 3), FIM, date(2026, 12, 20)])
def test_inscricao_no_dia_do_inicio_ou_depois_e_recusada(hoje: date) -> None:
    with pytest.raises(ValueError, match="Inscrições encerradas."):
        validar_inscricao(COPA, [], "kai", hoje)


def test_campeonato_encerrado_nao_aceita_inscricao() -> None:
    encerrado = replace(COPA, encerrado=True)
    with pytest.raises(ValueError, match="Inscrições encerradas."):
        validar_inscricao(encerrado, [], "kai", ANTES)


# Quem já está inscrito fica sabendo disso, mesmo fora do prazo ou com as vagas cheias.


def test_ja_inscrito_depois_do_prazo_fica_sabendo_que_esta_inscrito() -> None:
    with pytest.raises(ValueError, match="Você já está inscrito."):
        validar_inscricao(COPA, ["kai"], "kai", INICIO)


def test_ja_inscrito_com_as_vagas_cheias_fica_sabendo_que_esta_inscrito() -> None:
    with pytest.raises(ValueError, match="Você já está inscrito."):
        validar_inscricao(COPA, ["lia", "bruno", "nina", "kai"], "kai", ANTES)


def test_fora_do_prazo_vale_mais_que_vagas_esgotadas() -> None:
    with pytest.raises(ValueError, match="Inscrições encerradas."):
        validar_inscricao(COPA, ["lia", "bruno", "nina", "veterano"], "kai", INICIO)
