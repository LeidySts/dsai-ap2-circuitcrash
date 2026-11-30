"""Classificação dos campeonatos (spec 016, T003: CT-08 a CT-11). Python puro."""

from datetime import date, datetime

from circuitcrash.domain.campeonato import (
    Inscricao,
    LinhaClassificacao,
    PartidaDoCampeonato,
    classificacao,
    criar_campeonato,
)

COPA = criar_campeonato("Copa de Dezembro", date(2026, 12, 1), date(2026, 12, 7), partidas_que_contam=3)


def inscricao(jogador_id: str, dia: int = 20, hora: int = 10) -> Inscricao:
    """Inscrição em novembro (antes do início)."""
    return Inscricao(jogador_id, datetime(2026, 11, dia, hora, 0))


def partida(jogador_id: str, dia: int, hora: int, pontos: int, colocacao: int = 2) -> PartidaDoCampeonato:
    """Partida terminada em dezembro."""
    return PartidaDoCampeonato(jogador_id, datetime(2026, 12, dia, hora, 0), colocacao, pontos)


def test_soma_os_pontos_e_ordena_do_maior_para_o_menor() -> None:
    inscricoes = [inscricao("lia"), inscricao("kai")]
    partidas = [partida("lia", 2, 10, pontos=8), partida("kai", 2, 11, pontos=10), partida("kai", 3, 9, pontos=4)]
    assert classificacao(COPA, inscricoes, partidas) == [
        LinhaClassificacao(posicao=1, jogador_id="kai", partidas=2, pontos=14, vitorias=0),
        LinhaClassificacao(posicao=2, jogador_id="lia", partidas=1, pontos=8, vitorias=0),
    ]


def test_contam_so_as_primeiras_partidas_pela_hora_de_termino() -> None:
    # CT-08: 4 partidas e 3 contam. Chegam fora de ordem; a de 50 pontos é a 4ª e fica de fora.
    partidas = [
        partida("kai", 4, 9, pontos=50),
        partida("kai", 2, 15, pontos=7),
        partida("kai", 2, 9, pontos=5),
        partida("kai", 3, 9, pontos=6),
    ]
    [linha] = classificacao(COPA, [inscricao("kai")], partidas)
    assert (linha.partidas, linha.pontos) == (3, 5 + 7 + 6)


def test_partidas_fora_do_periodo_nao_contam() -> None:
    # CT-09: antes do início e depois do fim ficam de fora.
    partidas = [
        PartidaDoCampeonato("kai", datetime(2026, 11, 30, 23, 59), 1, 100),
        PartidaDoCampeonato("kai", datetime(2026, 12, 8, 0, 0), 1, 100),
        partida("kai", 5, 12, pontos=9),
    ]
    [linha] = classificacao(COPA, [inscricao("kai")], partidas)
    assert (linha.partidas, linha.pontos, linha.vitorias) == (1, 9, 0)


def test_primeiro_e_ultimo_dia_contam_inteiros() -> None:
    partidas = [
        PartidaDoCampeonato("kai", datetime(2026, 12, 1, 0, 0), 2, 4),
        PartidaDoCampeonato("kai", datetime(2026, 12, 7, 23, 59), 2, 6),
    ]
    [linha] = classificacao(COPA, [inscricao("kai")], partidas)
    assert (linha.partidas, linha.pontos) == (2, 10)


def test_quem_nao_esta_inscrito_nao_aparece() -> None:
    # CT-10
    partidas = [partida("nina", 2, 10, pontos=30), partida("kai", 2, 11, pontos=5)]
    tabela = classificacao(COPA, [inscricao("kai")], partidas)
    assert [linha.jogador_id for linha in tabela] == ["kai"]


def test_inscrito_sem_partidas_aparece_com_zero() -> None:
    tabela = classificacao(COPA, [inscricao("kai"), inscricao("lia")], [partida("kai", 2, 10, pontos=5)])
    assert tabela[1] == LinhaClassificacao(posicao=2, jogador_id="lia", partidas=0, pontos=0, vitorias=0)


def test_vitorias_contam_so_nas_partidas_que_valem() -> None:
    partidas = [
        partida("kai", 2, 9, pontos=10, colocacao=1),
        partida("kai", 2, 10, pontos=4, colocacao=3),
        partida("kai", 2, 11, pontos=12, colocacao=1),
        partida("kai", 2, 12, pontos=12, colocacao=1),  # 4ª partida: não conta
    ]
    [linha] = classificacao(COPA, [inscricao("kai")], partidas)
    assert (linha.vitorias, linha.pontos) == (2, 26)


def test_empate_em_pontos_desempata_por_mais_vitorias() -> None:
    # CT-11: os dois com 12 pontos; a lia tem um 1º lugar, o kai nenhum.
    inscricoes = [inscricao("kai", dia=18), inscricao("lia", dia=25)]
    partidas = [partida("kai", 2, 10, pontos=12, colocacao=2), partida("lia", 2, 10, pontos=12, colocacao=1)]
    tabela = classificacao(COPA, inscricoes, partidas)
    assert [(linha.posicao, linha.jogador_id) for linha in tabela] == [(1, "lia"), (2, "kai")]


def test_empate_em_pontos_e_vitorias_desempata_por_quem_se_inscreveu_antes() -> None:
    # CT-11: mesmos pontos e mesmas vitórias; o bruno se inscreveu antes.
    inscricoes = [inscricao("kai", dia=25), inscricao("bruno", dia=21, hora=9)]
    partidas = [partida("kai", 2, 10, pontos=12, colocacao=1), partida("bruno", 3, 10, pontos=12, colocacao=1)]
    tabela = classificacao(COPA, inscricoes, partidas)
    assert [(linha.posicao, linha.jogador_id) for linha in tabela] == [(1, "bruno"), (2, "kai")]


def test_sem_inscritos_a_tabela_fica_vazia() -> None:
    assert classificacao(COPA, [], [partida("kai", 2, 10, pontos=5)]) == []
