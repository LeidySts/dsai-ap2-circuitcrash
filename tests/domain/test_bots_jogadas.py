"""Jogadas possíveis, aplicar, distância e a vez dos bots (spec 017, T004: CT-04 e CT-10).

As estratégias de cada nível vêm depois (T005 a T007); aqui todos escolhem ao acaso
entre as jogadas possíveis, o que basta para provar que nenhuma delas é inválida.
"""

import random

import pytest

from circuitcrash.domain import bots
from circuitcrash.domain import tabuleiro as t

VOCE, LIA, BRUNO, KAI = 0, 1, 2, 3
TODOS_OS_BOTS = {LIA: "facil", BRUNO: "medio", KAI: "dificil"}


def _ao_acaso(sorteio: random.Random) -> bots.Escolher:
    def escolher(estado: t.EstadoPartida, jogador: int) -> bots.Jogada:
        return sorteio.choice(bots.jogadas_possiveis(estado, jogador))

    return escolher


def _todas_as_tentativas(estado: t.EstadoPartida, jogador: int) -> list[bots.Jogada]:
    """Toda jogada imaginável, válida ou não: cada casa, peça, giro, carta e direção."""
    casas = [(lin, col) for lin in range(t.TAMANHO) for col in range(t.TAMANHO)]
    tentativas = [bots.Jogada(bots.TipoJogada.PASSAR)]
    for linha, coluna in casas:
        tentativas.append(bots.Jogada(bots.TipoJogada.GIRAR, linha=linha, coluna=coluna))
        for carta in ("isolante", "curto"):
            tentativas.append(bots.Jogada(bots.TipoJogada.CARTA, linha=linha, coluna=coluna, carta=carta))
        for direcao in "NESW":
            tentativas.append(
                bots.Jogada(bots.TipoJogada.CARTA, linha=linha, coluna=coluna, carta="ponte", direcao=direcao)
            )
        for indice, peca in enumerate(estado.maos[jogador]):
            for giro in range(4):
                saidas = t.girar(t.FORMATOS[peca.formato], giro)
                tentativas.append(
                    bots.Jogada(bots.TipoJogada.COLOCAR, indice=indice, saidas=saidas, linha=linha, coluna=coluna)
                )
    return tentativas


def _aceitas_pelas_regras(estado: t.EstadoPartida, jogador: int) -> set[tuple[object, ...]]:
    """As tentativas que as regras aceitam, testadas cada uma numa cópia leve."""
    aceitas = set()
    for jogada in _todas_as_tentativas(estado, jogador):
        if bots.aplicar(t.copiar(estado), jogador, jogada):
            aceitas.add(_chave(estado, jogador, jogada))
    return aceitas


def _chave(estado: t.EstadoPartida, jogador: int, jogada: bots.Jogada) -> tuple[object, ...]:
    """Duas peças iguais na mão dão a mesma jogada: compara pela peça, não pela posição na mão."""
    formato = estado.maos[jogador][jogada.indice].formato if jogada.tipo is bots.TipoJogada.COLOCAR else ""
    return (jogada.tipo, formato, jogada.saidas, jogada.linha, jogada.coluna, jogada.carta, jogada.direcao)


# ---------- jogadas possíveis ----------


def test_passar_esta_sempre_entre_as_jogadas() -> None:
    estado = t.nova_partida_contra_bots(TODOS_OS_BOTS, semente=1)
    assert bots.Jogada(bots.TipoJogada.PASSAR) in bots.jogadas_possiveis(estado, VOCE)


def test_fora_da_vez_nao_ha_jogadas() -> None:
    estado = t.nova_partida_contra_bots(TODOS_OS_BOTS, semente=1)
    assert bots.jogadas_possiveis(estado, LIA) == []


def test_depois_do_fim_nao_ha_jogadas() -> None:
    estado = t.nova_partida_contra_bots({LIA: "facil"}, semente=1)
    estado.rodada = t.MAX_RODADAS + 1
    assert bots.jogadas_possiveis(estado, VOCE) == []


def test_as_jogadas_nao_se_repetem() -> None:
    estado = t.nova_partida_contra_bots(TODOS_OS_BOTS, semente=1)
    jogadas = bots.jogadas_possiveis(estado, VOCE)
    chaves = [_chave(estado, VOCE, j) for j in jogadas]
    assert len(chaves) == len(set(chaves))


@pytest.mark.parametrize("passos", [0, 5, 13, 22, 31])
def test_as_jogadas_possiveis_sao_exatamente_as_que_as_regras_aceitam(passos: int) -> None:
    # Avança a partida alguns passos ao acaso e compara com a força bruta, em cada ponto.
    estado = t.nova_partida_contra_bots(TODOS_OS_BOTS, semente=passos)
    escolher = _ao_acaso(random.Random(passos))
    for _ in range(passos):
        assert bots.aplicar(estado, estado.vez, escolher(estado, estado.vez))
    jogador = estado.vez
    possiveis = {_chave(estado, jogador, j) for j in bots.jogadas_possiveis(estado, jogador)}
    assert possiveis == _aceitas_pelas_regras(estado, jogador)


def test_na_demonstracao_tambem_bate_com_as_regras() -> None:
    estado = t.nova_partida()
    possiveis = {_chave(estado, VOCE, j) for j in bots.jogadas_possiveis(estado, VOCE)}
    assert possiveis == _aceitas_pelas_regras(estado, VOCE)
    tipos = {j.tipo for j in bots.jogadas_possiveis(estado, VOCE)}
    assert tipos == {bots.TipoJogada.PASSAR, bots.TipoJogada.GIRAR, bots.TipoJogada.COLOCAR, bots.TipoJogada.CARTA}


def test_carta_usada_nao_aparece_de_novo() -> None:
    # CT-10
    estado = t.nova_partida_contra_bots({LIA: "facil"}, semente=1)
    isolante = next(j for j in bots.jogadas_possiveis(estado, VOCE) if j.carta == "isolante")
    assert bots.aplicar(estado, VOCE, isolante)
    t.passar(estado, LIA)
    assert all(j.carta != "isolante" for j in bots.jogadas_possiveis(estado, VOCE))


# ---------- aplicar ----------


def test_aplicar_jogada_invalida_devolve_false_e_nao_passa_a_vez() -> None:
    estado = t.nova_partida_contra_bots({LIA: "facil"}, semente=1)
    invalida = bots.Jogada(bots.TipoJogada.COLOCAR, indice=0, saidas="NS", linha=6, coluna=6)
    assert bots.aplicar(estado, VOCE, invalida) is False
    assert estado.vez == VOCE


def test_aplicar_cada_tipo_de_jogada() -> None:
    estado = t.nova_partida_contra_bots({LIA: "facil"}, semente=1)
    colocar = next(j for j in bots.jogadas_possiveis(estado, VOCE) if j.tipo is bots.TipoJogada.COLOCAR)
    assert bots.aplicar(estado, VOCE, colocar)
    assert estado.casa(colocar.linha, colocar.coluna).dono == VOCE
    assert bots.aplicar(estado, LIA, bots.Jogada(bots.TipoJogada.GIRAR, linha=colocar.linha, coluna=colocar.coluna))
    assert bots.aplicar(estado, VOCE, bots.Jogada(bots.TipoJogada.PASSAR))
    assert estado.vez == LIA


# ---------- partidas inteiras (CT-04) ----------


@pytest.mark.parametrize("semente", range(12))
def test_partida_inteira_sem_nenhuma_jogada_invalida(semente: int) -> None:
    estado = t.nova_partida_contra_bots(TODOS_OS_BOTS, semente=semente)
    escolher = _ao_acaso(random.Random(semente))
    jogadas = 0
    while not estado.terminou:
        jogador = estado.vez
        pontos_antes = list(estado.pontos)
        assert bots.aplicar(estado, jogador, escolher(estado, jogador)), estado.mensagem
        jogadas += 1
        # Pontos nunca diminuem; toda peça é de quem joga; cada participante segue com 5 peças.
        assert all(d >= a for d, a in zip(estado.pontos, pontos_antes, strict=True))
        donos = {casa.dono for linha in estado.casas for casa in linha if casa.tipo is t.TipoCasa.PECA}
        assert donos <= set(estado.participantes)
        assert all(len(estado.maos[j]) == t.TAMANHO_MAO for j in estado.participantes)
    assert jogadas == t.MAX_RODADAS * len(estado.participantes)
    assert bots.jogadas_possiveis(estado, estado.vez) == []


# ---------- a vez dos bots ----------


def test_os_bots_jogam_ate_a_vez_voltar_para_o_voce() -> None:
    estado = t.nova_partida_contra_bots(TODOS_OS_BOTS, semente=3)
    t.passar(estado)
    feitas = bots.jogar_vez_dos_bots(estado, _ao_acaso(random.Random(3)))
    assert len(feitas) == 3
    assert (estado.vez, estado.rodada) == (VOCE, 2)
    assert [texto.split(" ")[0] for texto in feitas] == ["Lia", "Bruno", "Kai"]


def test_na_vez_do_voce_os_bots_nao_jogam() -> None:
    estado = t.nova_partida_contra_bots(TODOS_OS_BOTS, semente=3)
    assert bots.jogar_vez_dos_bots(estado, _ao_acaso(random.Random(3))) == []
    assert estado.vez == VOCE


def test_os_bots_param_no_fim_da_partida() -> None:
    estado = t.nova_partida_contra_bots({LIA: "facil"}, semente=3)
    estado.rodada = t.MAX_RODADAS
    t.passar(estado)
    bots.jogar_vez_dos_bots(estado, _ao_acaso(random.Random(3)))
    assert estado.terminou
    assert bots.jogar_vez_dos_bots(estado, _ao_acaso(random.Random(3))) == []


def test_bot_que_escolhe_jogada_invalida_passa_a_vez() -> None:
    # Proteção: se uma estratégia errar, o bot passa e a partida segue.
    estado = t.nova_partida_contra_bots({LIA: "facil"}, semente=3)
    t.passar(estado)
    invalida = bots.Jogada(bots.TipoJogada.COLOCAR, indice=0, saidas="NS", linha=0, coluna=0)
    feitas = bots.jogar_vez_dos_bots(estado, lambda _estado, _jogador: invalida)
    assert feitas == ["Lia passou a vez"]
    assert estado.vez == VOCE


# ---------- distância ----------


def test_distancia_no_comeco_e_o_caminho_vazio_ate_a_fonte() -> None:
    # Da base (0, 0) até a fonte (3, 3): (0,1), (0,2), (0,3), (1,3), (2,3) = 5 casas vazias.
    estado = t.nova_partida_contra_bots(TODOS_OS_BOTS, semente=1)
    assert [bots.distancia(estado, j) for j in (VOCE, LIA, BRUNO, KAI)] == [5, 5, 5, 5]


def test_distancia_diminui_quando_a_peca_aproxima_da_fonte() -> None:
    # Uma reta EW em (0, 1) se liga à base (0, 0), que tem saída para leste.
    estado = t.nova_partida_contra_bots({LIA: "facil"}, semente=1)
    estado.maos[VOCE][0] = t.PecaMao("reta", "EW")
    assert t.colocar_peca(estado, VOCE, 0, 0, 1)
    assert bots.distancia(estado, VOCE) == 4


def test_ligado_a_fonte_a_distancia_e_ate_o_objetivo_livre_mais_perto() -> None:
    # Na demonstração, a Lia está ligada à fonte e já capturou a bateria (1, 4). A lâmpada (3, 6)
    # encosta na peça dela (2, 6), que não tem saída para o sul: falta 1 giro.
    estado = t.nova_partida()
    assert bots.distancia(estado, LIA) == 1
    # O Bruno, ligado à fonte e com a lâmpada (5, 1) capturada: o núcleo (5, 4) fica atrás de (5, 3),
    # que está abaixo da peça (4, 3); ela não aponta para o sul: 1 giro + 1 casa.
    assert bots.distancia(estado, BRUNO) == 2


def test_a_distancia_conta_o_giro_quando_a_ponta_nao_aponta_para_o_caminho() -> None:
    # Uma reta NS em (1, 0) aponta para (2, 0); para seguir para a direita, em (1, 1), precisa girar.
    estado = t.nova_partida_contra_bots({LIA: "facil"}, semente=1)
    estado.casas[1][0] = t.Casa(t.TipoCasa.PECA, "NS", VOCE)
    estado.casas[2][0] = t.Casa(t.TipoCasa.BLOQUEIO)
    estado.casas[0][1] = t.Casa(t.TipoCasa.BLOQUEIO)
    # Caminho: girar (1, 0) e preencher (1, 1), (1, 2), (1, 3), (2, 3) = 1 giro + 4 casas.
    assert bots.distancia(estado, VOCE) == 5
    estado.casas[1][0] = t.Casa(t.TipoCasa.PECA, "NE", VOCE)
    assert bots.distancia(estado, VOCE) == 4


def test_a_base_nao_gira() -> None:
    # A base (0, 0) só tem saídas para leste e sul; com as duas bloqueadas, não há caminho.
    estado = t.nova_partida_contra_bots({LIA: "facil"}, semente=1)
    estado.casas[0][1] = t.Casa(t.TipoCasa.BLOQUEIO)
    estado.casas[1][0] = t.Casa(t.TipoCasa.BLOQUEIO)
    assert bots.distancia(estado, VOCE) == bots.SEM_CAMINHO


def test_sem_caminho_a_distancia_e_o_maximo() -> None:
    estado = t.nova_partida_contra_bots({LIA: "facil"}, semente=1)
    for linha, coluna in ((0, 1), (1, 0)):
        estado.casas[linha][coluna] = t.Casa(t.TipoCasa.BLOQUEIO)
    assert bots.distancia(estado, VOCE) == bots.SEM_CAMINHO


def test_os_niveis_dos_bots_sao_os_mesmos_do_tabuleiro() -> None:
    assert tuple(bots.Nivel) == t.NIVEIS
