"""Regras da partida para vários jogadores (spec 017, T001): participantes, vez e uma mão por jogador.

A demonstração não muda: só o "Você" (índice 0) joga, com a mesma mão de antes.
"""

from circuitcrash.domain import tabuleiro as t


def test_demonstracao_so_o_voce_participa_e_a_vez_e_dele() -> None:
    estado = t.nova_partida()
    assert estado.participantes == (0,)
    assert estado.vez == 0


def test_cada_jogador_tem_a_sua_mao() -> None:
    estado = t.nova_partida()
    assert len(estado.maos) == len(t.JOGADORES_DEMO)
    assert len(estado.maos[0]) == t.TAMANHO_MAO
    # Na demonstração, Lia, Bruno e Kai não jogam e ficam sem peças.
    assert estado.maos[1:] == [[], [], []]


def test_mao_continua_sendo_a_do_voce() -> None:
    estado = t.nova_partida()
    assert estado.mao is estado.maos[0]


def test_trocar_a_mao_troca_a_do_voce() -> None:
    estado = t.nova_partida()
    nova = [t.PecaMao("reta", "NS")]
    estado.mao = nova
    assert estado.maos[0] is nova
    assert estado.maos[1] == []


def test_mudar_uma_peca_da_mao_muda_a_do_voce() -> None:
    estado = t.nova_partida()
    estado.mao[0] = t.PecaMao("cruzamento", "NESW")
    assert estado.maos[0][0] == t.PecaMao("cruzamento", "NESW")


def test_colocar_uma_peca_tira_da_mao_do_voce_e_sorteia_outra() -> None:
    estado = t.nova_partida()
    antes = list(estado.maos[0])
    # A curva "SW" da mão, à direita da sua peça em T (2, 2): liga você à fonte.
    assert t.jogar_na_casa(estado, 2, 3)
    assert len(estado.maos[0]) == t.TAMANHO_MAO
    assert estado.maos[0][:4] == antes[1:]
    assert estado.maos[1:] == [[], [], []]


def test_a_vez_continua_do_voce_depois_de_jogar_na_demonstracao() -> None:
    estado = t.nova_partida()
    t.passar(estado)
    assert estado.vez == 0
