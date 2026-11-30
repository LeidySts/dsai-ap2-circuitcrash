"""Jogadas para qualquer jogador, a vez e a rodada (spec 017, T002: CT-03).

Usa o tabuleiro da demonstração com os 4 jogadores participando: nele, Lia e Bruno
já estão ligados à fonte; "Você" e Kai ainda não.
"""

from collections.abc import Callable

import pytest

from circuitcrash.domain import tabuleiro as t

VOCE, LIA, BRUNO, KAI = 0, 1, 2, 3


def _quatro_jogando() -> t.EstadoPartida:
    estado = t.nova_partida()
    estado.participantes = (VOCE, LIA, BRUNO, KAI)
    for jogador in (LIA, BRUNO, KAI):
        estado.maos[jogador] = [t.PecaMao("reta", "EW"), t.PecaMao("curva", "NE")]
    return estado


# ---------- vez e rodada ----------


def test_a_vez_passa_na_ordem_e_a_rodada_so_avanca_quando_todos_jogaram() -> None:
    estado = _quatro_jogando()
    rodada = estado.rodada
    for jogador, proximo in ((VOCE, LIA), (LIA, BRUNO), (BRUNO, KAI)):
        t.passar(estado, jogador)
        assert (estado.vez, estado.rodada) == (proximo, rodada)
    t.passar(estado, KAI)
    assert (estado.vez, estado.rodada) == (VOCE, rodada + 1)


def test_na_demonstracao_cada_jogada_do_voce_fecha_a_rodada() -> None:
    estado = t.nova_partida()
    rodada = estado.rodada
    t.passar(estado)
    assert (estado.vez, estado.rodada) == (VOCE, rodada + 1)


def test_jogada_fora_da_vez_e_recusada_e_nada_muda() -> None:
    estado = _quatro_jogando()
    mao_da_lia = list(estado.maos[LIA])
    assert t.jogar_na_casa(estado, 0, 5, LIA) is False
    assert estado.erro and estado.mensagem == "Não é a vez de Lia."
    assert estado.casa(0, 5).tipo is t.TipoCasa.VAZIA
    assert estado.maos[LIA] == mao_da_lia
    assert (estado.vez, estado.rodada) == (VOCE, 6)


def test_passar_fora_da_vez_e_recusado() -> None:
    estado = _quatro_jogando()
    t.passar(estado, BRUNO)
    assert estado.erro and estado.mensagem == "Não é a vez de Bruno."
    assert estado.vez == VOCE


@pytest.mark.parametrize(
    ("carta", "usar"),
    [
        ("isolante", lambda e: t.usar_isolante(e, LIA, 0, 5)),
        ("curto", lambda e: t.usar_curto(e, LIA, 6, 5)),
        ("ponte", lambda e: t.usar_ponte(e, LIA, 2, 4, "W")),
    ],
)
def test_carta_fora_da_vez_e_recusada_e_nao_e_gasta(carta: str, usar: Callable[[t.EstadoPartida], None]) -> None:
    estado = _quatro_jogando()
    usar(estado)
    assert estado.erro and estado.mensagem == "Não é a vez de Lia."
    assert carta in estado.cartas[LIA]
    assert estado.vez == VOCE


# ---------- jogadas de outro jogador ----------


def test_lia_coloca_peca_ligada_ao_circuito_dela() -> None:
    # A base da Lia (0, 6) tem saída para oeste: uma reta EW em (0, 5) se liga a ela.
    estado = _quatro_jogando()
    t.passar(estado, VOCE)
    mao_do_voce = list(estado.maos[VOCE])
    assert t.colocar_peca(estado, LIA, 0, 0, 5) is True
    casa = estado.casa(0, 5)
    assert (casa.tipo, casa.dono, casa.saidas) == (t.TipoCasa.PECA, LIA, "EW")
    assert len(estado.maos[LIA]) == 2 and estado.maos[LIA][0] == t.PecaMao("curva", "NE")
    assert estado.maos[VOCE] == mao_do_voce
    assert estado.vez == BRUNO


def test_lia_coloca_peca_girada() -> None:
    # A curva NE girada uma vez fica ES: em (0, 5), a saída E se liga à base da Lia (0, 6).
    estado = _quatro_jogando()
    t.passar(estado, VOCE)
    assert t.colocar_peca(estado, LIA, 1, 0, 5, saidas="ES") is True
    assert estado.casa(0, 5).saidas == "ES"


def test_peca_com_saidas_que_nao_sao_um_giro_dela_e_recusada() -> None:
    estado = _quatro_jogando()
    t.passar(estado, VOCE)
    assert t.colocar_peca(estado, LIA, 0, 0, 5, saidas="NESW") is False
    assert estado.erro and estado.mensagem == "Essa peça não tem essas saídas."
    assert estado.casa(0, 5).tipo is t.TipoCasa.VAZIA


def test_lia_nao_pode_ligar_peca_ao_circuito_do_voce() -> None:
    # Em (2, 3), uma reta EW encosta na peça em T do "Você" (2, 2), não no circuito da Lia.
    estado = _quatro_jogando()
    t.passar(estado, VOCE)
    assert t.colocar_peca(estado, LIA, 0, 2, 3) is False
    assert estado.erro and "ligar ao seu circuito" in estado.mensagem
    assert estado.vez == LIA


def test_lia_gira_uma_peca_do_kai() -> None:
    estado = _quatro_jogando()
    t.passar(estado, VOCE)
    assert t.jogar_na_casa(estado, 6, 5, LIA) is True
    assert estado.casa(6, 5).saidas == "NS"
    assert estado.historico[0] == "Lia girou uma peça de Kai"
    assert estado.vez == BRUNO


def test_lia_coloca_peca_pela_jogada_comum() -> None:
    # jogar_na_casa de outro jogador usa a primeira peça da mão dele.
    estado = _quatro_jogando()
    t.passar(estado, VOCE)
    assert t.jogar_na_casa(estado, 0, 5, LIA) is True
    assert estado.casa(0, 5).dono == LIA
    assert estado.historico[0] == "Lia colocou uma reta"


def test_lia_usa_uma_carta_na_vez_dela() -> None:
    estado = _quatro_jogando()
    t.passar(estado, VOCE)
    t.usar_isolante(estado, LIA, 0, 5)
    assert not estado.erro
    assert estado.casa(0, 5).tipo is t.TipoCasa.BLOQUEIO
    assert "isolante" not in estado.cartas[LIA]
    assert estado.vez == BRUNO


def test_lia_passa_a_vez() -> None:
    estado = _quatro_jogando()
    t.passar(estado, VOCE)
    t.passar(estado, LIA)
    assert estado.historico[0] == "Lia passou a vez"


# ---------- fim da partida ----------


def test_no_fim_todo_participante_energizado_ganha_3() -> None:
    # Lia e Bruno estão ligados à fonte; "Você" e Kai, não.
    estado = _quatro_jogando()
    estado.rodada = t.MAX_RODADAS
    antes = list(estado.pontos)
    for jogador in (VOCE, LIA, BRUNO, KAI):
        t.passar(estado, jogador)
    assert estado.terminou
    assert [d - a for d, a in zip(estado.pontos, antes, strict=True)] == [0, 3, 3, 0]


def test_na_demonstracao_so_o_voce_pode_ganhar_o_bonus() -> None:
    # Lia e Bruno estão energizados, mas não participam da demonstração.
    estado = t.nova_partida()
    estado.rodada = t.MAX_RODADAS
    antes = list(estado.pontos)
    t.passar(estado)
    assert estado.terminou
    assert estado.pontos == antes


def test_depois_do_fim_ninguem_joga() -> None:
    estado = _quatro_jogando()
    estado.rodada = t.MAX_RODADAS
    for jogador in (VOCE, LIA, BRUNO, KAI):
        t.passar(estado, jogador)
    assert t.colocar_peca(estado, VOCE, 0, 2, 3) is False
