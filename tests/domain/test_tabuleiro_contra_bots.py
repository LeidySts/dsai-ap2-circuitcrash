"""Partida contra o computador do zero e cópia leve do estado (spec 017, T003: CT-01 e CT-02 no domínio)."""

import copy
from collections.abc import Callable

import pytest

from circuitcrash.domain import tabuleiro as t

VOCE, LIA, BRUNO, KAI = 0, 1, 2, 3


def _pecas(estado: t.EstadoPartida, jogador: int) -> list[tuple[str, str]]:
    return [(p.formato, p.saidas) for p in estado.maos[jogador]]


# ---------- partida nova (CT-01) ----------


def test_um_bot_comeca_na_rodada_1_com_voce_e_ele() -> None:
    estado = t.nova_partida_contra_bots({LIA: "facil"}, semente=7)
    assert estado.participantes == (VOCE, LIA)
    assert (estado.rodada, estado.vez) == (1, VOCE)
    assert estado.pontos == [0, 0, 0, 0]
    assert estado.niveis == {LIA: "facil"}
    assert not estado.terminou


def test_tres_bots_de_niveis_variados() -> None:
    estado = t.nova_partida_contra_bots({KAI: "dificil", LIA: "facil", BRUNO: "medio"}, semente=7)
    assert estado.participantes == (VOCE, LIA, BRUNO, KAI)
    assert estado.niveis == {LIA: "facil", BRUNO: "medio", KAI: "dificil"}


def test_cada_participante_comeca_com_5_pecas_e_3_cartas() -> None:
    estado = t.nova_partida_contra_bots({BRUNO: "medio"}, semente=7)
    for jogador in (VOCE, BRUNO):
        assert len(estado.maos[jogador]) == t.TAMANHO_MAO
        assert estado.cartas[jogador] == {"isolante", "ponte", "curto"}
    assert estado.maos[LIA] == [] and estado.maos[KAI] == []


def test_o_tabuleiro_comeca_so_com_fonte_bases_objetivos_e_a_casa_bloqueada() -> None:
    estado = t.nova_partida_contra_bots({BRUNO: "medio"}, semente=7)
    tipos = {(lin, col): estado.casa(lin, col).tipo for lin in range(t.TAMANHO) for col in range(t.TAMANHO)}
    assert tipos[t.CENTRO] is t.TipoCasa.FONTE
    assert tipos[(4, 4)] is t.TipoCasa.BLOQUEIO
    objetivos = [pos for pos, tipo in tipos.items() if tipo is t.TipoCasa.OBJETIVO]
    assert sorted(objetivos) == [(1, 4), (2, 1), (3, 6), (5, 1), (5, 4)]
    assert all(estado.casa(*pos).capturado_por is None for pos in objetivos)
    assert t.TipoCasa.PECA not in tipos.values()
    # Só as bases de quem joga: a do "Você" (0, 0) e a do Bruno (6, 0).
    bases = {pos: estado.casa(*pos).dono for pos, tipo in tipos.items() if tipo is t.TipoCasa.BASE}
    assert bases == {(0, 0): VOCE, (6, 0): BRUNO}
    assert tipos[(0, 6)] is t.TipoCasa.VAZIA and tipos[(6, 6)] is t.TipoCasa.VAZIA


def test_ninguem_comeca_energizado() -> None:
    estado = t.nova_partida_contra_bots({LIA: "facil", BRUNO: "medio", KAI: "dificil"}, semente=7)
    assert estado.energizados == set()


def test_depois_do_voce_a_vez_e_do_primeiro_bot() -> None:
    estado = t.nova_partida_contra_bots({BRUNO: "medio", LIA: "facil"}, semente=7)
    t.passar(estado)
    assert (estado.vez, estado.rodada) == (LIA, 1)


def test_mesma_semente_mesmas_maos() -> None:
    um = t.nova_partida_contra_bots({LIA: "facil", KAI: "dificil"}, semente=123)
    outro = t.nova_partida_contra_bots({LIA: "facil", KAI: "dificil"}, semente=123)
    for jogador in (VOCE, LIA, KAI):
        assert _pecas(um, jogador) == _pecas(outro, jogador)


def test_sementes_diferentes_mudam_as_maos() -> None:
    maos = {
        semente: tuple(_pecas(t.nova_partida_contra_bots({LIA: "facil"}, semente=semente), VOCE))
        for semente in range(5)
    }
    assert len(set(maos.values())) > 1


def test_a_demonstracao_nao_tem_bots() -> None:
    assert t.nova_partida().niveis == {}


# ---------- escolhas inválidas (CT-02) ----------


def test_sem_bots_e_recusado() -> None:
    with pytest.raises(ValueError, match="Escolha pelo menos um bot."):
        t.nova_partida_contra_bots({}, semente=7)


@pytest.mark.parametrize("lugar", [VOCE, 4, -1])
def test_lugar_que_nao_e_de_bot_e_recusado(lugar: int) -> None:
    with pytest.raises(ValueError, match="Lugar inválido para bot."):
        t.nova_partida_contra_bots({lugar: "facil"}, semente=7)


@pytest.mark.parametrize("nivel", ["impossivel", "", "Facil"])
def test_nivel_que_nao_existe_e_recusado(nivel: str) -> None:
    with pytest.raises(ValueError, match="Nível inválido"):
        t.nova_partida_contra_bots({LIA: nivel}, semente=7)


def test_os_tres_niveis() -> None:
    assert t.NIVEIS == ("facil", "medio", "dificil")


# ---------- cópia leve ----------


def _resumo(estado: t.EstadoPartida) -> tuple[object, ...]:
    """Tudo o que importa no estado, menos o objeto do sorteio (que não se compara por igualdade)."""
    return (
        estado.casas,
        estado.maos,
        estado.pontos,
        estado.rodada,
        estado.selecionada,
        estado.mensagem,
        estado.erro,
        estado.historico,
        estado.energizados,
        estado.cartas,
        estado.pontes,
        estado.participantes,
        estado.vez,
        estado.niveis,
    )


@pytest.mark.parametrize(
    "fazer", [t.nova_partida, lambda: t.nova_partida_contra_bots({LIA: "facil", KAI: "dificil"}, semente=7)]
)
def test_copiar_da_o_mesmo_resultado_da_copia_completa(fazer: Callable[[], t.EstadoPartida]) -> None:
    estado = fazer()
    assert _resumo(t.copiar(estado)) == _resumo(copy.deepcopy(estado))


def test_mexer_na_copia_nao_muda_a_original() -> None:
    estado = t.nova_partida_contra_bots({LIA: "facil"}, semente=7)
    antes = _resumo(copy.deepcopy(estado))
    copia = t.copiar(estado)
    t.passar(copia)  # muda a vez, a mensagem e o histórico da cópia
    copia.casas[2][2].saidas = "NESW"
    copia.maos[LIA].clear()
    copia.cartas[VOCE].discard("curto")
    copia.pontos[VOCE] = 99
    copia.historico.append("outra jogada")
    copia.pontes.append((VOCE, (0, 0), (0, 2)))
    copia.energizados.add((1, 1))
    copia.niveis[KAI] = "dificil"
    assert _resumo(estado) == antes


def test_a_copia_sorteia_as_mesmas_pecas_sem_mudar_o_sorteio_da_original() -> None:
    estado = t.nova_partida_contra_bots({LIA: "facil"}, semente=7)
    copia = t.copiar(estado)
    da_copia = [copia.sorteio.random() for _ in range(3)]
    da_original = [estado.sorteio.random() for _ in range(3)]
    assert da_copia == da_original
