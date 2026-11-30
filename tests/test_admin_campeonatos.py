"""Campeonatos no painel /admin (spec 016, T007: CT-03, CT-12 a CT-14), na memória e no SQL."""

from collections.abc import Iterator
from datetime import date, datetime
from pathlib import Path

import pytest
from starlette.testclient import TestClient

from circuitcrash.app import criar_app
from circuitcrash.dados.carga import carregar_exemplo
from circuitcrash.dados.memoria import RepositorioMemoria
from circuitcrash.dados.repositorio import Repositorio
from circuitcrash.domain.campeonato import criar_campeonato
from circuitcrash.domain.modelos import ResultadoPartida, TipoPartida
from conftest import AGORA, HOJE, abrir_repo_sql, url_sqlite

ADMIN = "luma_dev"  # apelido do "novato", um dos dois perfis de demonstração
# O campeonato de teste vai de 01/10 a HOJE (04/10/2026); as partidas são gravadas em AGORA (04/10, 12:00).
COPA = criar_campeonato("Copa de Outubro", date(2026, 10, 1), HOJE)
DEPOIS_DO_FIM = date(2026, 10, 5)


@pytest.fixture(params=["memoria", "sql"])
def repo(request: pytest.FixtureRequest, tmp_path: Path) -> Iterator[Repositorio]:
    """Memória e SQL com a mesma hora fixa (AGORA) para as partidas gravadas."""
    if request.param == "memoria":
        yield RepositorioMemoria(agora=lambda: AGORA)
        return
    url = url_sqlite(tmp_path)
    carregar_exemplo(url, hoje=HOJE)
    sql = abrir_repo_sql(url)
    yield sql
    sql.fechar()


class Calendario:
    """O dia de "hoje" do app, que o teste muda à mão."""

    def __init__(self, dia: date) -> None:
        self.dia = dia

    def __call__(self) -> date:
        return self.dia


@pytest.fixture
def calendario() -> Calendario:
    return Calendario(DEPOIS_DO_FIM)


@pytest.fixture
def cliente(repo: Repositorio, calendario: Calendario, monkeypatch: pytest.MonkeyPatch) -> TestClient:
    monkeypatch.setenv("ADMIN_USUARIO", ADMIN)
    return TestClient(criar_app(repo, hoje=calendario))


def _entrar_como_admin(cliente: TestClient) -> None:
    cliente.post("/jogador", data={"jogador_id": "novato"})


def _aviso(html: str) -> str:
    inicio = html.index('class="aviso')
    return html[inicio : html.index("</div>", inicio)]


def _secao(html: str) -> str:
    inicio = html.index('id="admin-campeonatos"')
    return html[inicio : html.index("</section>", inicio)]


def _saldo(repo: Repositorio, jogador_id: str) -> int:
    jogador = repo.obter_jogador(jogador_id)
    assert jogador is not None
    return jogador.fagulhas


def _criar_com_partidas(repo: Repositorio) -> int:
    """Copa com kai (14 pontos, 1º), lia (11) e nina (8) inscritos e uma partida cada."""
    copa = repo.criar_campeonato(COPA)
    assert copa.id is not None
    for jogador_id, pontos, colocacao in (("kai", 14, 1), ("lia", 11, 2), ("nina", 8, 3)):
        repo.inscrever(copa.id, jogador_id, datetime(2026, 9, 20, 10, 0))
        repo.registrar_partida(
            jogador_id, ResultadoPartida(TipoPartida.RANQUEADA, colocacao, pontos, 1, 1400, 0, 10, False)
        )
    return copa.id


FORMULARIO = {"nome": "Copa de Dezembro", "inicio": "2026-12-01", "fim": "2026-12-07", "partidas": "3", "vagas": "8"}


# ---------- a seção no painel ----------


def test_painel_tem_a_secao_de_campeonatos_com_o_formulario(cliente: TestClient) -> None:
    _entrar_como_admin(cliente)
    secao = _secao(cliente.get("/admin").text)
    assert 'action="/admin/campeonatos"' in secao and 'method="post"' in secao
    for campo in ("nome", "inicio", "fim", "partidas", "vagas"):
        assert f'name="{campo}"' in secao
    assert "Nenhum campeonato ainda" in secao


# ---------- criar ----------


def test_admin_cria_um_campeonato(cliente: TestClient, repo: Repositorio) -> None:
    _entrar_como_admin(cliente)
    resposta = cliente.post("/admin/campeonatos", data=FORMULARIO, follow_redirects=False)
    assert resposta.status_code == 303 and resposta.headers["location"] == "/admin"
    [copa] = repo.listar_campeonatos()
    assert (copa.nome, copa.inicio, copa.fim, copa.vagas) == (
        "Copa de Dezembro",
        date(2026, 12, 1),
        date(2026, 12, 7),
        8,
    )


def test_campeonato_criado_aparece_com_aviso(cliente: TestClient) -> None:
    _entrar_como_admin(cliente)
    resposta = cliente.post("/admin/campeonatos", data=FORMULARIO)
    aviso = _aviso(resposta.text)
    assert "erro" not in aviso and "Copa de Dezembro" in aviso
    secao = _secao(resposta.text)
    assert "Copa de Dezembro" in secao and "01/12/2026" in secao and "07/12/2026" in secao


@pytest.mark.parametrize(
    ("campo", "valor", "mensagem"),
    [
        ("nome", "  ", "Informe o nome do campeonato."),
        ("fim", "2026-11-30", "A data de fim não pode ser antes da data de início."),
        ("vagas", "17", "O campeonato precisa ter de 2 a 16 vagas."),
        ("inicio", "", "Informe as datas de início e de fim."),
        ("partidas", "abc", "Informe números inteiros nas partidas e nas vagas."),
    ],
)
def test_dados_invalidos_sao_recusados_e_nada_e_criado(
    cliente: TestClient, repo: Repositorio, campo: str, valor: str, mensagem: str
) -> None:
    # CT-02
    _entrar_como_admin(cliente)
    resposta = cliente.post("/admin/campeonatos", data={**FORMULARIO, campo: valor})
    aviso = _aviso(resposta.text)
    assert "erro" in aviso and mensagem in aviso
    assert repo.listar_campeonatos() == []


def test_jogador_comum_nao_cria(cliente: TestClient, repo: Repositorio) -> None:
    # CT-03
    resposta = cliente.post("/admin/campeonatos", data=FORMULARIO, follow_redirects=False)
    assert resposta.status_code == 403 and "Acesso restrito" in resposta.text
    assert repo.listar_campeonatos() == []


# ---------- encerrar e premiar ----------


def test_admin_encerra_e_os_premios_sao_pagos(cliente: TestClient, repo: Repositorio) -> None:
    # CT-12: kai 1º (Coroa + 300), lia 2º (150), nina 3º (75).
    copa = _criar_com_partidas(repo)
    antes = {j: _saldo(repo, j) for j in ("kai", "lia", "nina")}
    _entrar_como_admin(cliente)
    resposta = cliente.post(f"/admin/campeonatos/{copa}/encerrar", follow_redirects=False)
    assert resposta.status_code == 303 and resposta.headers["location"] == "/admin"
    assert {j: _saldo(repo, j) - antes[j] for j in antes} == {"kai": 300, "lia": 150, "nina": 75}
    assert "coroa" in repo.inventario("kai")
    salvo = repo.obter_campeonato(copa)
    assert salvo is not None and salvo.encerrado is True


def test_encerramento_mostra_os_premiados_e_o_estado(cliente: TestClient, repo: Repositorio) -> None:
    copa = _criar_com_partidas(repo)
    _entrar_como_admin(cliente)
    resposta = cliente.post(f"/admin/campeonatos/{copa}/encerrar")
    aviso = _aviso(resposta.text)
    assert "erro" not in aviso
    assert "kai_k" in aviso and "lia.ohm" in aviso and "ninacircuit" in aviso and "Coroa" in aviso
    secao = _secao(resposta.text)
    assert "Encerrado" in secao and f'action="/admin/campeonatos/{copa}/encerrar"' not in secao


def test_campeonato_aguardando_encerramento_tem_o_botao(cliente: TestClient, repo: Repositorio) -> None:
    # Hoje (05/10) já passou do fim (04/10).
    copa = _criar_com_partidas(repo)
    _entrar_como_admin(cliente)
    secao = _secao(cliente.get("/admin").text)
    assert f'action="/admin/campeonatos/{copa}/encerrar"' in secao


@pytest.mark.parametrize(
    ("hoje", "estado"),
    [(date(2026, 9, 25), "Inscrições abertas"), (date(2026, 10, 2), "Em andamento"), (HOJE, "Em andamento")],
)
def test_antes_do_fim_mostra_o_estado_em_vez_do_botao(
    cliente: TestClient, repo: Repositorio, calendario: Calendario, hoje: date, estado: str
) -> None:
    calendario.dia = hoje
    copa = _criar_com_partidas(repo)
    _entrar_como_admin(cliente)
    secao = _secao(cliente.get("/admin").text)
    assert f'action="/admin/campeonatos/{copa}/encerrar"' not in secao
    assert estado in secao


def test_nao_encerra_antes_do_dia_seguinte_ao_fim(
    cliente: TestClient, repo: Repositorio, calendario: Calendario
) -> None:
    # CT-13: hoje é o dia do fim.
    calendario.dia = HOJE
    copa = _criar_com_partidas(repo)
    _entrar_como_admin(cliente)
    aviso = _aviso(cliente.post(f"/admin/campeonatos/{copa}/encerrar").text)
    assert "erro" in aviso and "só pode ser encerrado depois do dia do fim" in aviso
    salvo = repo.obter_campeonato(copa)
    assert salvo is not None and salvo.encerrado is False
    assert "coroa" not in repo.inventario("kai")


def test_encerrar_duas_vezes_nao_paga_de_novo(cliente: TestClient, repo: Repositorio) -> None:
    # CT-14
    copa = _criar_com_partidas(repo)
    _entrar_como_admin(cliente)
    cliente.post(f"/admin/campeonatos/{copa}/encerrar")
    depois_do_primeiro = _saldo(repo, "kai")
    aviso = _aviso(cliente.post(f"/admin/campeonatos/{copa}/encerrar").text)
    assert "erro" in aviso and "Este campeonato já foi encerrado." in aviso
    assert _saldo(repo, "kai") == depois_do_primeiro


def test_encerrar_campeonato_inexistente(cliente: TestClient) -> None:
    _entrar_como_admin(cliente)
    aviso = _aviso(cliente.post("/admin/campeonatos/999/encerrar").text)
    assert "erro" in aviso and "Campeonato não encontrado." in aviso


def test_encerrar_sem_ninguem_que_jogou(cliente: TestClient, repo: Repositorio) -> None:
    copa = repo.criar_campeonato(COPA)
    assert copa.id is not None
    repo.inscrever(copa.id, "kai", datetime(2026, 9, 20, 10, 0))
    _entrar_como_admin(cliente)
    aviso = _aviso(cliente.post(f"/admin/campeonatos/{copa.id}/encerrar").text)
    assert "erro" not in aviso and "ninguém jogou" in aviso
    salvo = repo.obter_campeonato(copa.id)
    assert salvo is not None and salvo.encerrado is True


def test_jogador_comum_nao_encerra(cliente: TestClient, repo: Repositorio) -> None:
    # CT-03
    copa = _criar_com_partidas(repo)
    antes = _saldo(repo, "kai")
    resposta = cliente.post(f"/admin/campeonatos/{copa}/encerrar", follow_redirects=False)
    assert resposta.status_code == 403 and "Acesso restrito" in resposta.text
    assert _saldo(repo, "kai") == antes
    salvo = repo.obter_campeonato(copa)
    assert salvo is not None and salvo.encerrado is False
