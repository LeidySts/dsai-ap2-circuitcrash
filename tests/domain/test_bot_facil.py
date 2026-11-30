"""Bot fácil (spec 017, T005: CT-05): sorteia uma jogada permitida, com a semente da partida."""

from collections import Counter

import pytest

from circuitcrash.domain import bots
from circuitcrash.domain import tabuleiro as t

VOCE, LIA, BRUNO, KAI = 0, 1, 2, 3
TRES_FACEIS = {LIA: "facil", BRUNO: "facil", KAI: "facil"}


def _partida_inteira(semente: int) -> t.EstadoPartida:
    """Partida com 3 bots fáceis; o "Você" também joga com a estratégia fácil."""
    estado = t.nova_partida_contra_bots(TRES_FACEIS, semente=semente)
    while not estado.terminou:
        assert bots.aplicar(estado, VOCE, bots.escolher_facil(estado, VOCE)), estado.mensagem
        bots.jogar_vez_dos_bots(estado, bots.escolher_facil)
    return estado


def _tipos_escolhidos(sementes: range) -> tuple[Counter[str], Counter[str]]:
    """Quantas vezes cada tipo foi escolhido: em todos os turnos e só quando dava para colocar."""
    todos: Counter[str] = Counter()
    podendo_colocar: Counter[str] = Counter()
    for semente in sementes:
        estado = t.nova_partida_contra_bots(TRES_FACEIS, semente=semente)
        while not estado.terminou:
            jogador = estado.vez
            da_para_colocar = any(j.tipo is bots.TipoJogada.COLOCAR for j in bots.jogadas_possiveis(estado, jogador))
            jogada = bots.escolher_facil(estado, jogador)
            todos[jogada.tipo] += 1
            if da_para_colocar:
                podendo_colocar[jogada.tipo] += 1
            assert bots.aplicar(estado, jogador, jogada), estado.mensagem
    return todos, podendo_colocar


def test_a_escolha_esta_sempre_entre_as_jogadas_possiveis() -> None:
    for semente in range(8):
        estado = t.nova_partida_contra_bots(TRES_FACEIS, semente=semente)
        while not estado.terminou:
            jogador = estado.vez
            jogada = bots.escolher_facil(estado, jogador)
            assert jogada in bots.jogadas_possiveis(estado, jogador)
            assert bots.aplicar(estado, jogador, jogada)


@pytest.mark.parametrize("semente", [0, 7, 42])
def test_mesma_semente_mesma_partida(semente: int) -> None:
    # CT-05: o histórico inteiro e o placar se repetem.
    uma, outra = _partida_inteira(semente), _partida_inteira(semente)
    assert uma.historico == outra.historico
    assert uma.pontos == outra.pontos
    assert uma.casas == outra.casas


def test_sementes_diferentes_dao_partidas_diferentes() -> None:
    # Um tabuleiro final por semente; com 5 sementes, eles não podem ser todos iguais.
    finais = {
        tuple(tuple((c.tipo, c.saidas, c.dono) for c in linha) for linha in _partida_inteira(s).casas) for s in range(5)
    }
    assert len(finais) > 1


def test_escolher_nao_muda_nada_alem_do_sorteio() -> None:
    estado = t.nova_partida_contra_bots(TRES_FACEIS, semente=3)
    antes = t.copiar(estado)
    bots.escolher_facil(estado, VOCE)
    assert (estado.casas, estado.maos, estado.pontos, estado.vez) == (antes.casas, antes.maos, antes.pontos, antes.vez)


def test_colocar_e_o_mais_escolhido_e_as_cartas_aparecem_de_vez_em_quando() -> None:
    # Em cerca de 1/3 dos turnos não há colocação possível (circuito cortado ou cercado):
    # aí só sobram girar, carta e passar. Por isso colocar não passa da metade no total.
    todos, _ = _tipos_escolhidos(range(10))
    total = sum(todos.values())
    assert todos[bots.TipoJogada.COLOCAR] > todos[bots.TipoJogada.GIRAR] > todos[bots.TipoJogada.CARTA]
    assert todos[bots.TipoJogada.PASSAR] < todos[bots.TipoJogada.COLOCAR]
    assert 0 < todos[bots.TipoJogada.CARTA] < total / 5


def test_quando_da_para_colocar_o_facil_coloca_na_maioria_das_vezes() -> None:
    # Com os 4 tipos disponíveis, colocar tem peso 6 em 10.
    _, podendo_colocar = _tipos_escolhidos(range(10))
    assert podendo_colocar[bots.TipoJogada.COLOCAR] > sum(podendo_colocar.values()) / 2


def test_sem_nada_para_fazer_passa_a_vez() -> None:
    # Sem peças na mão, sem cartas e sem peças no tabuleiro, só resta passar.
    estado = t.nova_partida_contra_bots({LIA: "facil"}, semente=1)
    estado.maos[VOCE] = []
    estado.cartas[VOCE] = set()
    assert bots.jogadas_possiveis(estado, VOCE) == [bots.Jogada(bots.TipoJogada.PASSAR)]
    assert bots.escolher_facil(estado, VOCE) == bots.Jogada(bots.TipoJogada.PASSAR)


def test_os_pesos_de_cada_tipo() -> None:
    assert bots.PESOS_DO_FACIL == {
        bots.TipoJogada.COLOCAR: 6,
        bots.TipoJogada.GIRAR: 2,
        bots.TipoJogada.CARTA: 1,
        bots.TipoJogada.PASSAR: 1,
    }
