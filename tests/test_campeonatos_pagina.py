"""Página pública /campeonatos: lista e inscrição (spec 016, T008: CT-04 a CT-07), na memória e no SQL."""

from collections.abc import Iterator
from datetime import date, datetime
from pathlib import Path

import pytest
from starlette.testclient import TestClient

from circuitcrash.app import criar_app
from circuitcrash.dados.carga import carregar_exemplo
from circuitcrash.dados.memoria import RepositorioMemoria
from circuitcrash.dados.repositorio import Repositorio
from circuitcrash.domain.campeonato import Campeonato, criar_campeonato
from conftest import AGORA, HOJE, abrir_repo_sql, url_sqlite

COPA = criar_campeonato("Copa de Dezembro", date(2026, 12, 1), date(2026, 12, 7), vagas=4)
ANTES = date(2026, 11, 20)  # inscrições abertas


@pytest.fixture(params=["memoria", "sql"])
def repo(request: pytest.FixtureRequest, tmp_path: Path) -> Iterator[Repositorio]:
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
    return Calendario(ANTES)


@pytest.fixture
def cliente(repo: Repositorio, calendario: Calendario) -> TestClient:
    return TestClient(criar_app(repo, hoje=calendario))


def _criar(repo: Repositorio, campeonato: Campeonato = COPA) -> int:
    salvo = repo.criar_campeonato(campeonato)
    assert salvo.id is not None
    return salvo.id


def _aviso(html: str) -> str:
    inicio = html.index('class="aviso')
    return html[inicio : html.index("</div>", inicio)]


def _cartao(html: str, campeonato_id: int) -> str:
    inicio = html.index(f'id="campeonato-{campeonato_id}"')
    return html[inicio : html.index("</li>", inicio)]


# ---------- a lista ----------


def test_pagina_abre_sem_campeonatos(cliente: TestClient) -> None:
    resposta = cliente.get("/campeonatos")
    assert resposta.status_code == 200
    assert "<h1>Campeonatos</h1>" in resposta.text
    assert "Nenhum campeonato ainda." in resposta.text


def test_lista_o_campeonato_com_periodo_vagas_e_estado(cliente: TestClient, repo: Repositorio) -> None:
    copa = _criar(repo)
    cartao = _cartao(cliente.get("/campeonatos").text, copa)
    assert "Copa de Dezembro" in cartao
    assert "01/12/2026 a 07/12/2026" in cartao
    assert "0 de 4 inscritos" in cartao
    assert "Inscrições abertas" in cartao
    assert f'action="/campeonatos/{copa}/inscrever"' in cartao


@pytest.mark.parametrize(
    ("hoje", "texto"),
    [(date(2026, 12, 3), "Em andamento"), (date(2026, 12, 8), "Aguardando encerramento")],
)
def test_fora_das_inscricoes_mostra_o_estado_sem_botao(
    cliente: TestClient, repo: Repositorio, calendario: Calendario, hoje: date, texto: str
) -> None:
    copa = _criar(repo)
    calendario.dia = hoje
    cartao = _cartao(cliente.get("/campeonatos").text, copa)
    assert texto in cartao
    assert "/inscrever" not in cartao


def test_campeonato_encerrado(cliente: TestClient, repo: Repositorio) -> None:
    copa = _criar(repo)
    repo.encerrar_campeonato(copa, [])
    cartao = _cartao(cliente.get("/campeonatos").text, copa)
    assert "Encerrado" in cartao and "/inscrever" not in cartao


def test_a_pagina_e_publica(cliente: TestClient, repo: Repositorio, monkeypatch: pytest.MonkeyPatch) -> None:
    # Sem ADMIN_USUARIO e sem trocar de jogador: qualquer visitante vê a lista.
    monkeypatch.delenv("ADMIN_USUARIO", raising=False)
    _criar(repo)
    resposta = cliente.get("/campeonatos")
    assert resposta.status_code == 200 and "Copa de Dezembro" in resposta.text


# ---------- inscrição ----------


def test_inscricao_grava_e_volta_para_a_lista(cliente: TestClient, repo: Repositorio) -> None:
    # CT-04: o visitante padrão é o "veterano".
    copa = _criar(repo)
    resposta = cliente.post(f"/campeonatos/{copa}/inscrever", follow_redirects=False)
    assert resposta.status_code == 303 and resposta.headers["location"] == "/campeonatos"
    assert [i.jogador_id for i in repo.inscricoes(copa)] == ["veterano"]


def test_inscricao_mostra_aviso_e_troca_o_botao(cliente: TestClient, repo: Repositorio) -> None:
    copa = _criar(repo)
    resposta = cliente.post(f"/campeonatos/{copa}/inscrever")
    aviso = _aviso(resposta.text)
    assert "erro" not in aviso and "Você se inscreveu em Copa de Dezembro." in aviso
    cartao = _cartao(resposta.text, copa)
    assert "Você está inscrito" in cartao and "1 de 4 inscritos" in cartao
    assert "/inscrever" not in cartao


def test_inscricao_repetida_e_recusada(cliente: TestClient, repo: Repositorio) -> None:
    # CT-05
    copa = _criar(repo)
    cliente.post(f"/campeonatos/{copa}/inscrever")
    aviso = _aviso(cliente.post(f"/campeonatos/{copa}/inscrever").text)
    assert "erro" in aviso and "Você já está inscrito." in aviso
    assert len(repo.inscricoes(copa)) == 1


def test_inscricao_sem_vagas_e_recusada(cliente: TestClient, repo: Repositorio) -> None:
    # CT-06: 4 vagas e 4 inscritos.
    copa = _criar(repo)
    for jogador_id in ("lia", "kai", "nina", "bruno"):
        repo.inscrever(copa, jogador_id, datetime(2026, 11, 15, 10, 0))
    aviso = _aviso(cliente.post(f"/campeonatos/{copa}/inscrever").text)
    assert "erro" in aviso and "Inscrições esgotadas." in aviso
    assert "veterano" not in [i.jogador_id for i in repo.inscricoes(copa)]


def test_inscricao_depois_do_prazo_e_recusada(cliente: TestClient, repo: Repositorio, calendario: Calendario) -> None:
    # CT-07: no dia do início já não dá.
    copa = _criar(repo)
    calendario.dia = date(2026, 12, 1)
    aviso = _aviso(cliente.post(f"/campeonatos/{copa}/inscrever").text)
    assert "erro" in aviso and "Inscrições encerradas." in aviso
    assert repo.inscricoes(copa) == []


def test_inscricao_em_campeonato_inexistente(cliente: TestClient) -> None:
    aviso = _aviso(cliente.post("/campeonatos/999/inscrever").text)
    assert "erro" in aviso and "Campeonato não encontrado." in aviso


def test_outro_perfil_de_demonstracao_se_inscreve(cliente: TestClient, repo: Repositorio) -> None:
    copa = _criar(repo)
    cliente.post("/jogador", data={"jogador_id": "novato"})
    cliente.post(f"/campeonatos/{copa}/inscrever")
    assert [i.jogador_id for i in repo.inscricoes(copa)] == ["novato"]
