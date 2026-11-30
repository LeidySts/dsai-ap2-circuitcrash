"""Campeonatos no RepositorioMemoria (spec 016, T005; CT-14 e CT-16).

No T006 estes testes passam a rodar também no SQL (fixture `repo`).
"""

from datetime import date, datetime

import pytest

from circuitcrash.dados.memoria import RepositorioMemoria
from circuitcrash.domain.campeonato import Inscricao, PartidaDoCampeonato, Premio, criar_campeonato
from circuitcrash.domain.modelos import ResultadoPartida, TipoPartida

INICIO = date(2026, 12, 1)
FIM = date(2026, 12, 7)
INSCREVEU = datetime(2026, 11, 20, 10, 0)
COPA = criar_campeonato("Copa de Dezembro", INICIO, FIM, partidas_que_contam=3, vagas=16)


class Relogio:
    """Relógio que o teste adianta à mão."""

    def __init__(self, agora: datetime) -> None:
        self.agora = agora

    def __call__(self) -> datetime:
        return self.agora


def resultado(colocacao: int = 2, pontos: int = 11, fagulhas: int = 25) -> ResultadoPartida:
    return ResultadoPartida(TipoPartida.RANQUEADA, colocacao, pontos, 2, 1482, 5, fagulhas, False)


@pytest.fixture
def relogio() -> Relogio:
    return Relogio(datetime(2026, 12, 2, 15, 0))


@pytest.fixture
def repo(relogio: Relogio) -> RepositorioMemoria:
    return RepositorioMemoria(agora=relogio)


# ---------- criar, listar e obter ----------


def test_criar_da_um_id_e_guarda_o_campeonato(repo: RepositorioMemoria) -> None:
    salvo = repo.criar_campeonato(COPA)
    assert salvo.id is not None
    assert salvo.nome == "Copa de Dezembro" and salvo.encerrado is False
    assert repo.obter_campeonato(salvo.id) == salvo


def test_cada_campeonato_tem_um_id_diferente(repo: RepositorioMemoria) -> None:
    primeiro = repo.criar_campeonato(COPA)
    segundo = repo.criar_campeonato(criar_campeonato("Copa de Janeiro", date(2027, 1, 5), date(2027, 1, 11)))
    assert primeiro.id != segundo.id
    assert repo.listar_campeonatos() == [primeiro, segundo]


def test_sem_campeonatos_a_lista_fica_vazia(repo: RepositorioMemoria) -> None:
    assert repo.listar_campeonatos() == []


def test_campeonato_inexistente_e_none(repo: RepositorioMemoria) -> None:
    assert repo.obter_campeonato(999) is None


# ---------- inscrições ----------


def test_inscricoes_na_ordem_em_que_foram_feitas(repo: RepositorioMemoria) -> None:
    copa = repo.criar_campeonato(COPA)
    assert copa.id is not None
    repo.inscrever(copa.id, "lia", datetime(2026, 11, 21, 9, 0))
    repo.inscrever(copa.id, "kai", INSCREVEU)
    assert repo.inscricoes(copa.id) == [Inscricao("kai", INSCREVEU), Inscricao("lia", datetime(2026, 11, 21, 9, 0))]


def test_inscricao_repetida_e_recusada(repo: RepositorioMemoria) -> None:
    copa = repo.criar_campeonato(COPA)
    assert copa.id is not None
    repo.inscrever(copa.id, "kai", INSCREVEU)
    with pytest.raises(ValueError, match="Você já está inscrito."):
        repo.inscrever(copa.id, "kai", datetime(2026, 11, 22, 10, 0))
    assert len(repo.inscricoes(copa.id)) == 1


def test_inscricao_em_campeonato_ou_de_jogador_inexistente(repo: RepositorioMemoria) -> None:
    copa = repo.criar_campeonato(COPA)
    assert copa.id is not None
    with pytest.raises(KeyError):
        repo.inscrever(999, "kai", INSCREVEU)
    with pytest.raises(KeyError):
        repo.inscrever(copa.id, "ninguem", INSCREVEU)
    assert repo.inscricoes(copa.id) == []


def test_inscricoes_sao_por_campeonato(repo: RepositorioMemoria) -> None:
    copa = repo.criar_campeonato(COPA)
    outra = repo.criar_campeonato(criar_campeonato("Copa de Janeiro", date(2027, 1, 5), date(2027, 1, 11)))
    assert copa.id is not None and outra.id is not None
    repo.inscrever(copa.id, "kai", INSCREVEU)
    assert repo.inscricoes(outra.id) == []


# ---------- partidas no período ----------


def test_partida_gravada_guarda_a_hora_de_termino(repo: RepositorioMemoria, relogio: Relogio) -> None:
    repo.registrar_partida("kai", resultado(colocacao=1, pontos=14))
    assert repo.partidas_no_periodo(["kai"], INICIO, FIM) == [
        PartidaDoCampeonato("kai", datetime(2026, 12, 2, 15, 0), colocacao=1, pontos=14)
    ]


def test_partidas_no_periodo_filtra_jogadores_e_datas(repo: RepositorioMemoria, relogio: Relogio) -> None:
    relogio.agora = datetime(2026, 11, 30, 23, 59)
    repo.registrar_partida("kai", resultado(pontos=1))  # antes do início
    relogio.agora = datetime(2026, 12, 1, 0, 0)
    repo.registrar_partida("kai", resultado(pontos=2))  # primeiro minuto
    relogio.agora = datetime(2026, 12, 7, 23, 59)
    repo.registrar_partida("kai", resultado(pontos=3))  # último minuto
    repo.registrar_partida("lia", resultado(pontos=4))  # outro jogador
    relogio.agora = datetime(2026, 12, 8, 0, 0)
    repo.registrar_partida("kai", resultado(pontos=5))  # depois do fim
    assert [p.pontos for p in repo.partidas_no_periodo(["kai"], INICIO, FIM)] == [2, 3]


def test_partidas_de_exemplo_nao_entram_em_campeonato(repo: RepositorioMemoria) -> None:
    # Os dados de exemplo não têm hora de término; o veterano tem 5 partidas de exemplo.
    assert repo.partidas_no_periodo(["veterano", "novato"], date(2000, 1, 1), date(2100, 1, 1)) == []


def test_sem_relogio_usa_a_hora_atual() -> None:
    repo = RepositorioMemoria()
    antes = datetime.now()
    repo.registrar_partida("kai", resultado())
    [gravada] = repo.partidas_no_periodo(["kai"], antes.date(), datetime.now().date())
    assert antes <= gravada.terminada_em <= datetime.now()


# ---------- encerrar e premiar ----------


def _premios() -> list[Premio]:
    return [
        Premio(1, "nina", 300, coroa=True),
        Premio(2, "lia", 150, coroa=False),
        Premio(3, "kai", 75, coroa=False),
    ]


def _saldo(repo: RepositorioMemoria, jogador_id: str) -> int:
    jogador = repo.obter_jogador(jogador_id)
    assert jogador is not None
    return jogador.fagulhas


def test_encerrar_paga_as_fagulhas_da_a_coroa_e_marca_encerrado(repo: RepositorioMemoria) -> None:
    copa = repo.criar_campeonato(COPA)
    assert copa.id is not None
    antes = {j: _saldo(repo, j) for j in ("nina", "lia", "kai")}
    assert repo.encerrar_campeonato(copa.id, _premios()) is True
    assert {j: _saldo(repo, j) - antes[j] for j in antes} == {"nina": 300, "lia": 150, "kai": 75}
    assert "coroa" in repo.inventario("nina")
    assert "coroa" not in repo.inventario("lia")
    salvo = repo.obter_campeonato(copa.id)
    assert salvo is not None and salvo.encerrado is True


def test_encerrar_duas_vezes_nao_paga_de_novo(repo: RepositorioMemoria) -> None:
    # CT-14
    copa = repo.criar_campeonato(COPA)
    assert copa.id is not None
    repo.encerrar_campeonato(copa.id, _premios())
    depois_do_primeiro = _saldo(repo, "nina")
    assert repo.encerrar_campeonato(copa.id, _premios()) is False
    assert _saldo(repo, "nina") == depois_do_primeiro


def test_premio_nao_conta_no_limite_diario(repo: RepositorioMemoria) -> None:
    # CT-16: as Fagulhas do prêmio não viram partida.
    copa = repo.criar_campeonato(COPA)
    assert copa.id is not None
    antes = repo.fagulhas_ganhas_hoje("nina")
    repo.encerrar_campeonato(copa.id, _premios())
    assert repo.fagulhas_ganhas_hoje("nina") == antes


def test_coroa_de_quem_ja_tem_nao_duplica(repo: RepositorioMemoria) -> None:
    # A nina já tem a Coroa nos dados de exemplo.
    copa = repo.criar_campeonato(COPA)
    assert copa.id is not None
    assert "coroa" in repo.inventario("nina")
    repo.encerrar_campeonato(copa.id, _premios())
    assert "coroa" in repo.inventario("nina")


def test_encerrar_campeonato_inexistente(repo: RepositorioMemoria) -> None:
    with pytest.raises(KeyError):
        repo.encerrar_campeonato(999, _premios())


def test_premio_de_jogador_inexistente_nao_paga_nada(repo: RepositorioMemoria) -> None:
    # Tudo ou nada: um prêmio inválido desfaz os outros e o campeonato continua aberto.
    copa = repo.criar_campeonato(COPA)
    assert copa.id is not None
    antes = _saldo(repo, "nina")
    with pytest.raises(KeyError):
        repo.encerrar_campeonato(copa.id, [*_premios(), Premio(4, "ninguem", 10, coroa=False)])
    assert _saldo(repo, "nina") == antes
    salvo = repo.obter_campeonato(copa.id)
    assert salvo is not None and salvo.encerrado is False
