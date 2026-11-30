"""Telas dos campeonatos num navegador de verdade, a 390 px e sem HTMX (spec 016, T010: CT-18).

Como tests/test_tela_admin.py: Chrome pelo Playwright, toda a rede externa bloqueada
(sem HTMX e sem fontes) e os testes pulados se não houver Chrome.
"""

import socket
import threading
import time
from collections.abc import Iterator
from dataclasses import dataclass
from datetime import date, datetime

import pytest
import uvicorn
from playwright.sync_api import Browser, Page, Route, sync_playwright
from playwright.sync_api import Error as ErroPlaywright

from circuitcrash.app import criar_app
from circuitcrash.dados.memoria import RepositorioMemoria
from circuitcrash.domain.campeonato import criar_campeonato
from circuitcrash.domain.modelos import ResultadoPartida, TipoPartida

LARGURA = 390
ADMIN = "luma_dev"  # apelido do "novato"
HOJE = date(2026, 10, 4)
AGORA = datetime(2026, 10, 4, 12, 0)
NOME_COMPRIDO = "Grande Copa Relâmpago de Dezembro dos Circuitos Cruzados"


@dataclass
class Site:
    endereco: str
    andamento: int  # em andamento, com tabela cheia
    futura: int  # inscrições abertas, nome comprido
    terminada: int  # já passou do fim, pronta para encerrar


def _preparar() -> tuple[RepositorioMemoria, Site]:
    repo = RepositorioMemoria(agora=lambda: AGORA)
    andamento = repo.criar_campeonato(criar_campeonato("Copa de Outubro", date(2026, 10, 1), date(2026, 10, 10)))
    futura = repo.criar_campeonato(criar_campeonato(NOME_COMPRIDO, date(2026, 12, 1), date(2026, 12, 7)))
    terminada = repo.criar_campeonato(criar_campeonato("Copa de Setembro", date(2026, 9, 1), date(2026, 9, 7)))
    assert andamento.id is not None and futura.id is not None and terminada.id is not None
    for jogador_id in ("veterano", "lia", "kai", "nina", "bruno"):
        repo.inscrever(andamento.id, jogador_id, datetime(2026, 9, 20, 10, 0))
    for jogador_id, pontos, colocacao in (("kai", 14, 1), ("lia", 11, 2), ("nina", 8, 3), ("veterano", 6, 4)):
        repo.registrar_partida(
            jogador_id, ResultadoPartida(TipoPartida.RANQUEADA, colocacao, pontos, 1, 1400, 0, 10, False)
        )
    return repo, Site("", andamento.id, futura.id, terminada.id)


@pytest.fixture
def site() -> Iterator[Site]:
    """Um servidor novo por teste, com dados em memória e "hoje" em 04/10/2026."""
    repo, dados = _preparar()
    with pytest.MonkeyPatch.context() as mp:
        mp.setenv("ADMIN_USUARIO", ADMIN)
        app = criar_app(repo, hoje=lambda: HOJE)
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        porta = s.getsockname()[1]
    servidor = uvicorn.Server(uvicorn.Config(app, host="127.0.0.1", port=porta, log_level="warning"))
    linha = threading.Thread(target=servidor.run, daemon=True)
    linha.start()
    limite = time.monotonic() + 15
    while not servidor.started:
        if time.monotonic() > limite:
            raise RuntimeError("O servidor de teste não subiu.")
        time.sleep(0.05)
    dados.endereco = f"http://127.0.0.1:{porta}"
    yield dados
    servidor.should_exit = True
    linha.join(timeout=5)


@pytest.fixture(scope="module")
def navegador() -> Iterator[Browser]:
    with sync_playwright() as p:
        try:
            chrome = p.chromium.launch(channel="chrome")
        except ErroPlaywright as erro:
            pytest.skip(f"Chrome não disponível para o Playwright: {erro}")
        yield chrome
        chrome.close()


@pytest.fixture
def pagina(navegador: Browser, site: Site) -> Iterator[Page]:
    contexto = navegador.new_context(viewport={"width": LARGURA, "height": 844})

    def so_o_servidor(rota: Route) -> None:
        if rota.request.url.startswith(site.endereco):
            rota.continue_()
        else:
            rota.abort()

    contexto.route("**/*", so_o_servidor)
    yield contexto.new_page()
    contexto.close()


def _conferir_que_cabe(pagina: Page) -> None:
    """Nada passa dos 390 px: a página não rola de lado e as tabelas cabem inteiras."""
    largura = pagina.evaluate("document.documentElement.scrollWidth")
    assert largura <= LARGURA, f"a página tem {largura} px e rola para o lado"
    for caixa in pagina.locator(".rolagem").all():
        interna, visivel = caixa.evaluate("e => [e.scrollWidth, e.clientWidth]")
        assert interna <= visivel, f"uma tabela tem {interna} px num espaço de {visivel} px"


def _entrar_como_admin(pagina: Page, site: Site) -> None:
    pagina.context.request.post(f"{site.endereco}/jogador", form={"jogador_id": "novato"})


# ---------- páginas públicas ----------


def test_lista_de_campeonatos_cabe_em_390px(pagina: Page, site: Site) -> None:
    resposta = pagina.goto(f"{site.endereco}/campeonatos")
    assert resposta is not None and resposta.status == 200
    assert pagina.locator(".lista-campeonatos li").count() == 3
    assert pagina.get_by_text(NOME_COMPRIDO).is_visible()
    _conferir_que_cabe(pagina)


def test_pagina_do_campeonato_com_a_tabela_cabe_em_390px(pagina: Page, site: Site) -> None:
    pagina.goto(f"{site.endereco}/campeonatos/{site.andamento}")
    assert pagina.locator("#classificacao tbody tr").count() == 5
    assert pagina.locator("#classificacao").get_by_text("(você)").is_visible()
    _conferir_que_cabe(pagina)


def test_inscricao_pelo_botao_sem_htmx_cabe_em_390px(pagina: Page, site: Site) -> None:
    pagina.goto(f"{site.endereco}/campeonatos/{site.futura}")
    pagina.get_by_role("button", name="Inscrever-me").click()
    pagina.wait_for_load_state()
    assert pagina.url == f"{site.endereco}/campeonatos/{site.futura}"
    assert f"Você se inscreveu em {NOME_COMPRIDO}." in pagina.locator(".aviso").inner_text()
    assert pagina.get_by_text("Você está inscrito").is_visible()
    _conferir_que_cabe(pagina)


def test_campeonato_inexistente_cabe_em_390px(pagina: Page, site: Site) -> None:
    resposta = pagina.goto(f"{site.endereco}/campeonatos/999")
    assert resposta is not None and resposta.status == 404
    _conferir_que_cabe(pagina)


# ---------- painel do admin ----------


def test_campeonatos_no_admin_cabem_em_390px(pagina: Page, site: Site) -> None:
    _entrar_como_admin(pagina, site)
    pagina.goto(f"{site.endereco}/admin")
    assert pagina.locator(".campeonatos-admin li").count() == 3
    _conferir_que_cabe(pagina)


def test_criar_campeonato_pelo_formulario_sem_htmx_cabe_em_390px(pagina: Page, site: Site) -> None:
    _entrar_como_admin(pagina, site)
    pagina.goto(f"{site.endereco}/admin")
    formulario = pagina.locator("#admin-campeonatos form").first
    formulario.locator('input[name="nome"]').fill("Copa de Janeiro")
    formulario.locator('input[name="inicio"]').fill("2027-01-05")
    formulario.locator('input[name="fim"]').fill("2027-01-11")
    formulario.get_by_role("button", name="Criar campeonato").click()
    pagina.wait_for_load_state()
    assert "Campeonato Copa de Janeiro criado." in pagina.locator(".aviso").inner_text()
    assert pagina.locator(".campeonatos-admin li").count() == 4
    _conferir_que_cabe(pagina)


def test_encerrar_pelo_botao_sem_htmx_cabe_em_390px(pagina: Page, site: Site) -> None:
    _entrar_como_admin(pagina, site)
    pagina.goto(f"{site.endereco}/admin")
    pagina.locator(f'form[action="/admin/campeonatos/{site.terminada}/encerrar"] button').click()
    pagina.wait_for_load_state()
    assert "Campeonato Copa de Setembro encerrado." in pagina.locator(".aviso").inner_text()
    _conferir_que_cabe(pagina)
