"""Montar e jogar a partida contra o computador no site (spec 017, T010: CT-01, CT-02, CT-03 e CT-11).

Roda na memória e no SQL (fixture `repo`). A semente é fixa, para a partida se repetir.
"""

from typing import Any

import pytest
from starlette.testclient import TestClient

from circuitcrash.app import criar_app
from circuitcrash.dados.repositorio import Repositorio
from circuitcrash.domain.economia import RECOMPENSA_COLOCACAO
from conftest import AGORA, HOJE, texto_do_aviso

SEMENTE = 7


@pytest.fixture
def cliente(repo: Repositorio) -> TestClient:
    return TestClient(criar_app(repo, hoje=lambda: HOJE, sortear_semente=lambda: SEMENTE))


def _montar(cliente: TestClient, lia: str = "", bruno: str = "", kai: str = "", **extra: Any) -> Any:
    return cliente.post("/partida/contra-bots", data={"lugar_1": lia, "lugar_2": bruno, "lugar_3": kai}, **extra)


def _saldo_e_rating(repo: Repositorio) -> tuple[int, int, int]:
    jogador = repo.obter_jogador("veterano")
    assert jogador is not None
    return jogador.fagulhas, jogador.rating, jogador.partidas


# ---------- a página de montar ----------


def test_pagina_de_montar_tem_um_lugar_por_bot() -> None:
    cliente = TestClient(criar_app())
    resposta = cliente.get("/partida/contra-bots")
    assert resposta.status_code == 200
    assert "<h1>Jogar contra o computador</h1>" in resposta.text
    assert 'action="/partida/contra-bots"' in resposta.text and 'method="post"' in resposta.text
    for lugar in (1, 2, 3):
        assert f'name="lugar_{lugar}"' in resposta.text
    for valor in ('value=""', 'value="facil"', 'value="medio"', 'value="dificil"'):
        assert valor in resposta.text


# ---------- montar (CT-01 e CT-02) ----------


@pytest.mark.parametrize(
    "escolha",
    [{"lia": "facil"}, {"bruno": "dificil", "kai": "facil"}, {"lia": "medio", "bruno": "medio", "kai": "dificil"}],
)
def test_montar_comeca_a_partida_na_rodada_1(cliente: TestClient, escolha: dict[str, str]) -> None:
    resposta = _montar(cliente, follow_redirects=False, **escolha)
    assert resposta.status_code == 303 and resposta.headers["location"] == "/partida"
    pagina = cliente.get("/partida").text
    assert "Rodada 1 de 12" in pagina
    assert "Partida contra o computador: você começa." in pagina


def test_sem_bots_e_recusado(cliente: TestClient) -> None:
    resposta = _montar(cliente, follow_redirects=False)
    assert resposta.status_code == 303 and resposta.headers["location"] == "/partida/contra-bots"
    aviso = texto_do_aviso(cliente.get("/partida/contra-bots").text)
    assert "erro" in aviso and "Escolha pelo menos um bot." in aviso


def test_nivel_que_nao_existe_e_recusado(cliente: TestClient) -> None:
    pagina = _montar(cliente, lia="impossivel").text
    aviso = texto_do_aviso(pagina)
    assert "erro" in aviso and "Nível inválido" in aviso


def test_a_demonstracao_continua_sendo_a_partida_padrao(cliente: TestClient) -> None:
    assert "Rodada 6 de 12" in cliente.get("/partida").text


# ---------- jogar (CT-03) ----------


def test_depois_do_voce_os_bots_jogam_e_a_rodada_avanca(cliente: TestClient) -> None:
    _montar(cliente, lia="facil", bruno="medio", kai="dificil")
    pagina = cliente.post("/partida/passar").text
    assert "Rodada 2 de 12" in pagina
    for nome in ("Lia", "Bruno", "Kai"):
        assert f"{nome} " in pagina  # cada bot aparece nas últimas jogadas


def test_jogada_recusada_nao_faz_os_bots_jogarem(cliente: TestClient) -> None:
    _montar(cliente, lia="facil")
    pagina = cliente.post("/partida/jogar", data={"linha": "6", "coluna": "6"}).text
    assert "Rodada 1 de 12" in pagina


def test_via_htmx_os_bots_tambem_jogam(cliente: TestClient) -> None:
    _montar(cliente, lia="facil")
    resposta = cliente.post("/partida/passar", headers={"HX-Request": "true"})
    assert "<html" not in resposta.text
    assert "Rodada 2 de 12" in resposta.text


# ---------- fim e resultado (CT-11) ----------


def test_fim_da_partida_grava_casual_sem_mudar_o_rating(cliente: TestClient, repo: Repositorio) -> None:
    fagulhas, rating, partidas = _saldo_e_rating(repo)
    _montar(cliente, kai="facil")
    for _ in range(12):
        cliente.post("/partida/passar")
    pagina = cliente.get("/partida").text
    assert "Seu resultado" in pagina
    fagulhas_depois, rating_depois, partidas_depois = _saldo_e_rating(repo)
    assert rating_depois == rating
    assert partidas_depois == partidas + 1
    # Dois jogadores: 1º ou 2º, e a partida casual paga metade.
    assert fagulhas_depois - fagulhas in {RECOMPENSA_COLOCACAO[1] // 2, RECOMPENSA_COLOCACAO[2] // 2}


def test_a_partida_contra_o_computador_nao_entra_no_campeonato(cliente: TestClient, repo: Repositorio) -> None:
    _montar(cliente, kai="facil")
    for _ in range(12):
        cliente.post("/partida/passar")
    cliente.get("/partida")
    # No SQL, os dados de exemplo já têm partidas do veterano "hoje" (às 00:30); a nova é a de AGORA.
    [gravada] = [p for p in repo.partidas_no_periodo(["veterano"], HOJE, HOJE) if p.terminada_em == AGORA]
    assert gravada.ranqueada is False


def test_a_demonstracao_continua_ranqueada(cliente: TestClient, repo: Repositorio) -> None:
    for _ in range(7):
        cliente.post("/partida/passar")
    cliente.get("/partida")
    # No SQL, os dados de exemplo já têm partidas do veterano "hoje" (às 00:30); a nova é a de AGORA.
    [gravada] = [p for p in repo.partidas_no_periodo(["veterano"], HOJE, HOJE) if p.terminada_em == AGORA]
    assert gravada.ranqueada is True
