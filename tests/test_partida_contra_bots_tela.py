"""Tela da partida contra o computador (spec 017, T011), na memória e no SQL.

O nível de cada bot, quem está fora da partida, as jogadas dos bots, o aviso de partida
casual no resultado, "jogar de novo" contra os mesmos bots e os links para montar a partida.
"""

import pytest
from starlette.testclient import TestClient

from circuitcrash.app import criar_app
from circuitcrash.dados.repositorio import Repositorio
from conftest import HOJE

SEMENTE = 7


@pytest.fixture
def cliente(repo: Repositorio) -> TestClient:
    return TestClient(criar_app(repo, hoje=lambda: HOJE, sortear_semente=lambda: SEMENTE))


def _montar(cliente: TestClient, **lugares: str) -> None:
    dados = {"lugar_1": lugares.get("lia", ""), "lugar_2": lugares.get("bruno", ""), "lugar_3": lugares.get("kai", "")}
    cliente.post("/partida/contra-bots", data=dados)


def _trecho(html: str, inicio: str, fim: str) -> str:
    comeco = html.index(inicio)
    return html[comeco : html.index(fim, comeco)]


def _cartao(html: str, nome: str) -> str:
    """O cartão de um jogador na lista "Jogadores"."""
    placar = _trecho(html, 'class="placar"', "</section>")
    comeco = placar.index(f"<strong>{nome}</strong>")
    return placar[comeco : placar.index("</div>", comeco)]


def _terminar(cliente: TestClient) -> str:
    for _ in range(12):
        cliente.post("/partida/passar")
    return cliente.get("/partida").text


# ---------- cabeçalho e lista de jogadores ----------


def test_cabecalho_da_partida_contra_o_computador(cliente: TestClient) -> None:
    _montar(cliente, lia="facil")
    pagina = cliente.get("/partida").text
    assert "<h1>Partida contra o computador</h1>" in pagina
    assert "Partida de demonstração" not in pagina


def test_cada_bot_mostra_o_seu_nivel_e_a_base_vazia_fica_fora(cliente: TestClient) -> None:
    _montar(cliente, lia="facil", kai="dificil")
    pagina = cliente.get("/partida").text
    assert "Bot fácil" in _cartao(pagina, "Lia")
    assert "Bot difícil" in _cartao(pagina, "Kai")
    assert "Fora da partida" in _cartao(pagina, "Bruno")
    assert "Bot" not in _cartao(pagina, "Você") and "Fora da partida" not in _cartao(pagina, "Você")


def test_as_jogadas_dos_bots_aparecem_nas_ultimas_jogadas(cliente: TestClient) -> None:
    _montar(cliente, lia="facil", kai="dificil")
    pagina = cliente.post("/partida/passar").text
    jogadas = _trecho(pagina, "Últimas jogadas", "</ul>")
    assert "Você passou a vez" in jogadas
    assert "<li>Lia " in jogadas and "<li>Kai " in jogadas


# ---------- fim da partida ----------


def test_resultado_avisa_que_e_casual_e_mostra_metade_das_fagulhas(cliente: TestClient) -> None:
    _montar(cliente, kai="facil")
    pagina = _terminar(cliente)
    resultado = _trecho(pagina, "Fim de partida", "</ol>")
    assert "Partida casual contra o computador: metade das Fagulhas, e o rating não muda." in resultado
    # Dois jogadores: 1º ganha 40 / 2 = 20 e 2º ganha 25 / 2 = 12.
    assert "+20 Fagulhas" in resultado and "+12 Fagulhas" in resultado
    assert "+40 Fagulhas" not in resultado
    assert "Bruno" not in resultado and "Lia" not in resultado


def test_jogar_de_novo_repete_a_partida_contra_os_mesmos_bots(cliente: TestClient) -> None:
    _montar(cliente, lia="medio", kai="dificil")
    _terminar(cliente)
    pagina = cliente.post("/partida/nova").text
    assert "<h1>Partida contra o computador</h1>" in pagina
    assert "Rodada 1 de 12" in pagina
    assert "Bot médio" in _cartao(pagina, "Lia") and "Bot difícil" in _cartao(pagina, "Kai")


# ---------- a demonstração e os links ----------


def test_a_demonstracao_continua_igual(cliente: TestClient) -> None:
    pagina = cliente.get("/partida").text
    assert "<h1>Partida de demonstração</h1>" in pagina
    for nome in ("Você", "Lia", "Bruno", "Kai"):
        assert "Bot" not in _cartao(pagina, nome) and "Fora da partida" not in _cartao(pagina, nome)


def test_recomecar_na_demonstracao_continua_na_demonstracao(cliente: TestClient) -> None:
    assert "Rodada 6 de 12" in cliente.post("/partida/nova").text


@pytest.mark.parametrize("rota", ["/", "/partida"])
def test_inicio_e_partida_tem_link_para_jogar_contra_o_computador(cliente: TestClient, rota: str) -> None:
    assert 'href="/partida/contra-bots"' in cliente.get(rota).text
