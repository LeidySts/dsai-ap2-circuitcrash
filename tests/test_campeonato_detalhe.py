"""Página de cada campeonato com a classificação, e os links (spec 016, T009), na memória e no SQL."""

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
from circuitcrash.domain.modelos import ResultadoPartida, TipoPartida
from conftest import AGORA, HOJE, abrir_repo_sql, url_sqlite

# Período de 01/10 a HOJE (04/10/2026); as partidas são gravadas em AGORA (04/10, 12:00).
COPA = criar_campeonato("Copa de Outubro", date(2026, 10, 1), HOJE)
FUTURA = criar_campeonato("Copa de Dezembro", date(2026, 12, 1), date(2026, 12, 7), vagas=4)
INSCREVEU = datetime(2026, 9, 20, 10, 0)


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


@pytest.fixture
def cliente(repo: Repositorio) -> TestClient:
    return TestClient(criar_app(repo, hoje=lambda: HOJE))


def _criar(repo: Repositorio, campeonato: Campeonato = COPA) -> int:
    salvo = repo.criar_campeonato(campeonato)
    assert salvo.id is not None
    return salvo.id


def _jogar(repo: Repositorio, jogador_id: str, pontos: int, colocacao: int) -> None:
    repo.registrar_partida(
        jogador_id, ResultadoPartida(TipoPartida.RANQUEADA, colocacao, pontos, 1, 1400, 0, 10, False)
    )


def _copa_com_tabela(repo: Repositorio) -> int:
    """Inscritos: kai (14 pontos, 1º), lia (11), nina (8) e bruno, que não jogou.

    O veterano joga no período sem estar inscrito, e por isso não aparece na tabela.
    """
    copa = _criar(repo)
    for jogador_id in ("bruno", "nina", "lia", "kai"):
        repo.inscrever(copa, jogador_id, INSCREVEU)
    _jogar(repo, "kai", 14, 1)
    _jogar(repo, "lia", 11, 2)
    _jogar(repo, "nina", 8, 3)
    _jogar(repo, "veterano", 30, 1)
    return copa


def _tabela(html: str) -> str:
    inicio = html.index('id="classificacao"')
    return html[inicio : html.index("</section>", inicio)]


def _aviso(html: str) -> str:
    inicio = html.index('class="aviso')
    return html[inicio : html.index("</div>", inicio)]


# ---------- a página ----------


def test_pagina_mostra_os_dados_do_campeonato(cliente: TestClient, repo: Repositorio) -> None:
    copa = _copa_com_tabela(repo)
    resposta = cliente.get(f"/campeonatos/{copa}")
    assert resposta.status_code == 200
    assert "<h1>Copa de Outubro</h1>" in resposta.text
    assert "01/10/2026 a 04/10/2026" in resposta.text
    assert "Em andamento" in resposta.text
    assert "4 de 16 inscritos" in resposta.text


def test_classificacao_na_ordem_com_apelidos_partidas_e_pontos(cliente: TestClient, repo: Repositorio) -> None:
    copa = _copa_com_tabela(repo)
    tabela = _tabela(cliente.get(f"/campeonatos/{copa}").text)
    ordem = ["kai_k", "lia.ohm", "ninacircuit", "brunovolt"]
    posicoes = [tabela.index(apelido) for apelido in ordem]
    assert posicoes == sorted(posicoes)
    linha_kai = tabela[posicoes[0] : posicoes[1]]
    assert ">14<" in linha_kai and ">1 de 3<" in linha_kai
    linha_bruno = tabela[posicoes[3] :]
    assert ">0<" in linha_bruno and ">0 de 3<" in linha_bruno


def test_quem_nao_esta_inscrito_nao_aparece_na_tabela(cliente: TestClient, repo: Repositorio) -> None:
    # CT-10: o veterano jogou no período, mas não se inscreveu.
    copa = _copa_com_tabela(repo)
    assert "voltz_br" not in _tabela(cliente.get(f"/campeonatos/{copa}").text)


def test_marca_a_linha_de_quem_esta_vendo(cliente: TestClient, repo: Repositorio) -> None:
    copa = _criar(repo)
    repo.inscrever(copa, "veterano", INSCREVEU)
    repo.inscrever(copa, "kai", INSCREVEU)
    tabela = _tabela(cliente.get(f"/campeonatos/{copa}").text)
    assert 'voltz_br <span class="suave">(você)</span>' in tabela
    assert "kai_k <span" not in tabela


def test_sem_inscritos(cliente: TestClient, repo: Repositorio) -> None:
    copa = _criar(repo)
    assert "Ninguém se inscreveu ainda." in _tabela(cliente.get(f"/campeonatos/{copa}").text)


def test_campeonato_inexistente_responde_404(cliente: TestClient) -> None:
    resposta = cliente.get("/campeonatos/999")
    assert resposta.status_code == 404
    assert "Campeonato não encontrado." in resposta.text


# ---------- inscrição pela página do campeonato ----------


def test_pagina_tem_o_botao_de_inscricao_que_volta_para_ela(cliente: TestClient, repo: Repositorio) -> None:
    futura = _criar(repo, FUTURA)
    html = cliente.get(f"/campeonatos/{futura}").text
    assert f'action="/campeonatos/{futura}/inscrever"' in html
    assert f'name="voltar" value="/campeonatos/{futura}"' in html


def test_inscricao_pela_pagina_volta_para_ela_com_aviso(cliente: TestClient, repo: Repositorio) -> None:
    futura = _criar(repo, FUTURA)
    resposta = cliente.post(
        f"/campeonatos/{futura}/inscrever", data={"voltar": f"/campeonatos/{futura}"}, follow_redirects=False
    )
    assert resposta.status_code == 303 and resposta.headers["location"] == f"/campeonatos/{futura}"
    pagina = cliente.get(f"/campeonatos/{futura}").text
    assert "Você se inscreveu em Copa de Dezembro." in _aviso(pagina)
    assert "Você está inscrito" in pagina


@pytest.mark.parametrize("voltar", ["https://outro-site.example", "/loja", "/campeonatos/999"])
def test_voltar_desconhecido_vai_para_a_lista(cliente: TestClient, repo: Repositorio, voltar: str) -> None:
    futura = _criar(repo, FUTURA)
    resposta = cliente.post(f"/campeonatos/{futura}/inscrever", data={"voltar": voltar}, follow_redirects=False)
    assert resposta.headers["location"] == "/campeonatos"


# ---------- links ----------


def test_cada_cartao_da_lista_leva_a_pagina_do_campeonato(cliente: TestClient, repo: Repositorio) -> None:
    copa = _criar(repo)
    assert f'href="/campeonatos/{copa}"' in cliente.get("/campeonatos").text


@pytest.mark.parametrize("rota", ["/", "/ranking"])
def test_inicio_e_ranking_tem_link_para_os_campeonatos(cliente: TestClient, rota: str) -> None:
    assert 'href="/campeonatos"' in cliente.get(rota).text
