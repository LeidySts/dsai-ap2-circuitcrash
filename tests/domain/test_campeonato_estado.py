"""Estado de um campeonato num dia (spec 016, T008). Python puro."""

from dataclasses import replace
from datetime import date

import pytest

from circuitcrash.domain.campeonato import EstadoCampeonato, criar_campeonato, estado

COPA = criar_campeonato("Copa de Dezembro", date(2026, 12, 1), date(2026, 12, 7))


@pytest.mark.parametrize(
    ("hoje", "esperado"),
    [
        (date(2026, 11, 20), EstadoCampeonato.INSCRICOES_ABERTAS),
        (date(2026, 11, 30), EstadoCampeonato.INSCRICOES_ABERTAS),
        (date(2026, 12, 1), EstadoCampeonato.EM_ANDAMENTO),
        (date(2026, 12, 7), EstadoCampeonato.EM_ANDAMENTO),
        (date(2026, 12, 8), EstadoCampeonato.AGUARDANDO_ENCERRAMENTO),
    ],
)
def test_estado_pelo_dia(hoje: date, esperado: EstadoCampeonato) -> None:
    assert estado(COPA, hoje) is esperado


@pytest.mark.parametrize("hoje", [date(2026, 11, 20), date(2026, 12, 3), date(2026, 12, 20)])
def test_encerrado_vale_em_qualquer_dia(hoje: date) -> None:
    assert estado(replace(COPA, encerrado=True), hoje) is EstadoCampeonato.ENCERRADO


def test_cada_estado_tem_um_texto_para_a_tela() -> None:
    assert [e.texto for e in EstadoCampeonato] == [
        "Inscrições abertas",
        "Em andamento",
        "Aguardando encerramento",
        "Encerrado",
    ]
