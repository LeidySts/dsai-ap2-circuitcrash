"""Campeonatos no repositório (spec 016, T005 e T006; CT-14 e CT-16), na memória e no SQL."""

from collections.abc import Iterator
from datetime import date, datetime
from pathlib import Path

import pytest
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from circuitcrash.dados.carga import carregar_exemplo
from circuitcrash.dados.memoria import RepositorioMemoria
from circuitcrash.dados.repositorio import Repositorio
from circuitcrash.dados.sql import RepositorioSQL
from circuitcrash.dados.tabelas import TabelaCampeonato, TabelaInscricaoCampeonato
from circuitcrash.domain.campeonato import Campeonato, Inscricao, PartidaDoCampeonato, Premio, criar_campeonato
from circuitcrash.domain.modelos import ResultadoPartida, TipoPartida
from conftest import HOJE, url_sqlite

INICIO = date(2026, 12, 1)
FIM = date(2026, 12, 7)
INSCREVEU = datetime(2026, 11, 20, 10, 0)
COPA = criar_campeonato("Copa de Dezembro", INICIO, FIM, partidas_que_contam=3, vagas=16)
JANEIRO = criar_campeonato("Copa de Janeiro", date(2027, 1, 5), date(2027, 1, 11))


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


@pytest.fixture(params=["memoria", "sql"])
def repo(request: pytest.FixtureRequest, tmp_path: Path, relogio: Relogio) -> Iterator[Repositorio]:
    """Como a fixture `repo` do conftest, mas com o relógio do teste nas duas versões."""
    if request.param == "memoria":
        yield RepositorioMemoria(agora=relogio)
        return
    url = url_sqlite(tmp_path)
    carregar_exemplo(url, hoje=HOJE)
    sql = RepositorioSQL(url, hoje=lambda: HOJE, agora=relogio)
    yield sql
    sql.fechar()


def _criar(repo: Repositorio, campeonato: Campeonato = COPA) -> int:
    salvo = repo.criar_campeonato(campeonato)
    assert salvo.id is not None
    return salvo.id


# ---------- criar, listar e obter ----------


def test_criar_da_um_id_e_guarda_o_campeonato(repo: Repositorio) -> None:
    salvo = repo.criar_campeonato(COPA)
    assert salvo.id is not None
    assert salvo.nome == "Copa de Dezembro" and salvo.encerrado is False
    assert repo.obter_campeonato(salvo.id) == salvo


def test_cada_campeonato_tem_um_id_diferente(repo: Repositorio) -> None:
    primeiro = repo.criar_campeonato(COPA)
    segundo = repo.criar_campeonato(JANEIRO)
    assert primeiro.id != segundo.id
    assert repo.listar_campeonatos() == [primeiro, segundo]


def test_sem_campeonatos_a_lista_fica_vazia(repo: Repositorio) -> None:
    assert repo.listar_campeonatos() == []


def test_campeonato_inexistente_e_none(repo: Repositorio) -> None:
    assert repo.obter_campeonato(999) is None


# ---------- inscrições ----------


def test_inscricoes_na_ordem_em_que_foram_feitas(repo: Repositorio) -> None:
    copa = _criar(repo)
    repo.inscrever(copa, "lia", datetime(2026, 11, 21, 9, 0))
    repo.inscrever(copa, "kai", INSCREVEU)
    assert repo.inscricoes(copa) == [Inscricao("kai", INSCREVEU), Inscricao("lia", datetime(2026, 11, 21, 9, 0))]


def test_inscricao_repetida_e_recusada(repo: Repositorio) -> None:
    copa = _criar(repo)
    repo.inscrever(copa, "kai", INSCREVEU)
    with pytest.raises(ValueError, match="Você já está inscrito."):
        repo.inscrever(copa, "kai", datetime(2026, 11, 22, 10, 0))
    assert len(repo.inscricoes(copa)) == 1


def test_inscricao_em_campeonato_ou_de_jogador_inexistente(repo: Repositorio) -> None:
    copa = _criar(repo)
    with pytest.raises(KeyError):
        repo.inscrever(999, "kai", INSCREVEU)
    with pytest.raises(KeyError):
        repo.inscrever(copa, "ninguem", INSCREVEU)
    assert repo.inscricoes(copa) == []


def test_inscricoes_sao_por_campeonato(repo: Repositorio) -> None:
    copa = _criar(repo)
    outra = _criar(repo, JANEIRO)
    repo.inscrever(copa, "kai", INSCREVEU)
    assert repo.inscricoes(outra) == []


# ---------- partidas no período ----------


def test_partida_gravada_guarda_a_hora_de_termino(repo: Repositorio) -> None:
    repo.registrar_partida("kai", resultado(colocacao=1, pontos=14))
    assert repo.partidas_no_periodo(["kai"], INICIO, FIM) == [
        PartidaDoCampeonato("kai", datetime(2026, 12, 2, 15, 0), colocacao=1, pontos=14)
    ]


def test_partidas_no_periodo_filtra_jogadores_e_datas(repo: Repositorio, relogio: Relogio) -> None:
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


def test_partidas_de_exemplo_nao_entram_no_campeonato(repo: Repositorio) -> None:
    # O veterano e o novato têm partidas de exemplo, todas de antes do campeonato.
    assert repo.partidas_no_periodo(["veterano", "novato"], INICIO, FIM) == []


def test_memoria_sem_relogio_usa_a_hora_atual() -> None:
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


def _saldo(repo: Repositorio, jogador_id: str) -> int:
    jogador = repo.obter_jogador(jogador_id)
    assert jogador is not None
    return jogador.fagulhas


def test_encerrar_paga_as_fagulhas_da_a_coroa_e_marca_encerrado(repo: Repositorio) -> None:
    copa = _criar(repo)
    antes = {j: _saldo(repo, j) for j in ("nina", "lia", "kai")}
    assert repo.encerrar_campeonato(copa, _premios()) is True
    assert {j: _saldo(repo, j) - antes[j] for j in antes} == {"nina": 300, "lia": 150, "kai": 75}
    assert "coroa" in repo.inventario("nina")
    assert "coroa" not in repo.inventario("lia")
    salvo = repo.obter_campeonato(copa)
    assert salvo is not None and salvo.encerrado is True


def test_coroa_para_quem_ainda_nao_tem(repo: Repositorio) -> None:
    copa = _criar(repo)
    assert "coroa" not in repo.inventario("kai")
    repo.encerrar_campeonato(copa, [Premio(1, "kai", 300, coroa=True)])
    assert "coroa" in repo.inventario("kai")


def test_encerrar_duas_vezes_nao_paga_de_novo(repo: Repositorio) -> None:
    # CT-14
    copa = _criar(repo)
    repo.encerrar_campeonato(copa, _premios())
    depois_do_primeiro = _saldo(repo, "nina")
    assert repo.encerrar_campeonato(copa, _premios()) is False
    assert _saldo(repo, "nina") == depois_do_primeiro


def test_premio_nao_conta_no_limite_diario(repo: Repositorio) -> None:
    # CT-16: as Fagulhas do prêmio não viram partida.
    copa = _criar(repo)
    antes = repo.fagulhas_ganhas_hoje("nina")
    repo.encerrar_campeonato(copa, _premios())
    assert repo.fagulhas_ganhas_hoje("nina") == antes


def test_coroa_de_quem_ja_tem_nao_duplica(repo: Repositorio) -> None:
    # A nina já tem a Coroa nos dados de exemplo.
    copa = _criar(repo)
    assert "coroa" in repo.inventario("nina")
    repo.encerrar_campeonato(copa, _premios())
    assert "coroa" in repo.inventario("nina")


def test_encerrar_campeonato_inexistente(repo: Repositorio) -> None:
    with pytest.raises(KeyError):
        repo.encerrar_campeonato(999, _premios())


def test_premio_de_jogador_inexistente_nao_paga_nada(repo: Repositorio) -> None:
    # Tudo ou nada: um prêmio inválido desfaz os outros e o campeonato continua aberto.
    copa = _criar(repo)
    antes = _saldo(repo, "nina")
    with pytest.raises(KeyError):
        repo.encerrar_campeonato(copa, [*_premios(), Premio(4, "ninguem", 10, coroa=False)])
    assert _saldo(repo, "nina") == antes
    salvo = repo.obter_campeonato(copa)
    assert salvo is not None and salvo.encerrado is False


# ---------- só no banco ----------


def test_recriar_apaga_os_campeonatos_e_as_inscricoes(tmp_path: Path) -> None:
    url = url_sqlite(tmp_path)
    carregar_exemplo(url, hoje=HOJE)
    sql = RepositorioSQL(url, hoje=lambda: HOJE)
    copa = _criar(sql)
    sql.inscrever(copa, "kai", INSCREVEU)
    carregar_exemplo(url, recriar=True, hoje=HOJE)
    with Session(sql.motor) as sessao:
        assert sessao.scalar(select(func.count()).select_from(TabelaCampeonato)) == 0
        assert sessao.scalar(select(func.count()).select_from(TabelaInscricaoCampeonato)) == 0
    sql.fechar()
