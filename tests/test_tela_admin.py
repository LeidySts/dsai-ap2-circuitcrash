"""Tela /admin num navegador de verdade, a 390 px de largura e sem HTMX (spec 015, T008).

Usa o Chrome instalado na máquina (na CI, o do ubuntu do GitHub) pelo Playwright.
Sem Chrome, os testes são pulados. Toda a rede externa é bloqueada: o HTMX (unpkg)
e as fontes não carregam, então a tela precisa funcionar só com o servidor.
"""

import socket
import threading
import time
from collections.abc import Iterator

import pytest
import uvicorn
from playwright.sync_api import Browser, Page, Route, sync_playwright
from playwright.sync_api import Error as ErroPlaywright

from circuitcrash.app import criar_app
from circuitcrash.dados.memoria import RepositorioMemoria

LARGURA = 390
ADMIN = "luma_dev"  # apelido do jogador "novato", um dos dois perfis de demonstração


@pytest.fixture(scope="module")
def endereco() -> Iterator[str]:
    """Sobe o app com uvicorn numa porta livre, com dados em memória."""
    with pytest.MonkeyPatch.context() as mp:
        mp.setenv("ADMIN_USUARIO", ADMIN)
        app = criar_app(RepositorioMemoria())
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
    yield f"http://127.0.0.1:{porta}"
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
def pagina(navegador: Browser, endereco: str) -> Iterator[Page]:
    contexto = navegador.new_context(viewport={"width": LARGURA, "height": 844})

    def so_o_servidor(rota: Route) -> None:
        if rota.request.url.startswith(endereco):
            rota.continue_()
        else:
            rota.abort()

    contexto.route("**/*", so_o_servidor)
    yield contexto.new_page()
    contexto.close()


def _entrar_como_admin(pagina: Page, endereco: str) -> None:
    # O pedido usa os mesmos cookies da página, então a sessão vira a do "novato".
    pagina.context.request.post(f"{endereco}/jogador", form={"jogador_id": "novato"})


def _conferir_que_cabe(pagina: Page) -> None:
    """Nada passa dos 390 px: a página não rola de lado e as tabelas cabem inteiras."""
    largura = pagina.evaluate("document.documentElement.scrollWidth")
    assert largura <= LARGURA, f"a página tem {largura} px e rola para o lado"
    for caixa in pagina.locator(".rolagem").all():
        interna, visivel = caixa.evaluate("e => [e.scrollWidth, e.clientWidth]")
        assert interna <= visivel, f"uma tabela tem {interna} px num espaço de {visivel} px"


def test_painel_do_admin_cabe_em_390px(pagina: Page, endereco: str) -> None:
    _entrar_como_admin(pagina, endereco)
    resposta = pagina.goto(f"{endereco}/admin")
    assert resposta is not None and resposta.status == 200
    for secao in ("admin-resumo", "admin-ajuste", "admin-jogadores", "admin-acoes"):
        assert pagina.locator(f"#{secao}").is_visible()
    _conferir_que_cabe(pagina)


def test_acesso_restrito_cabe_em_390px(pagina: Page, endereco: str) -> None:
    resposta = pagina.goto(f"{endereco}/admin")
    assert resposta is not None and resposta.status == 403
    assert pagina.get_by_role("heading", name="Acesso restrito").is_visible()
    _conferir_que_cabe(pagina)


def test_ajuste_pelo_formulario_sem_htmx_cabe_em_390px(pagina: Page, endereco: str) -> None:
    _entrar_como_admin(pagina, endereco)
    pagina.goto(f"{endereco}/admin")
    pagina.select_option('#admin-ajuste select[name="jogador_id"]', "kai")
    pagina.fill('#admin-ajuste input[name="valor"]', "50")
    pagina.get_by_role("button", name="Ajustar").click()
    pagina.wait_for_load_state()
    aviso = pagina.locator(".aviso")
    assert "kai_k" in aviso.inner_text() and "+50" in aviso.inner_text()
    assert "+50" in pagina.locator("#admin-acoes").inner_text()
    _conferir_que_cabe(pagina)


def test_aviso_de_erro_cabe_em_390px(pagina: Page, endereco: str) -> None:
    _entrar_como_admin(pagina, endereco)
    pagina.goto(f"{endereco}/admin")
    pagina.select_option('#admin-ajuste select[name="jogador_id"]', "kai")
    pagina.fill('#admin-ajuste input[name="valor"]', "-1000000")
    pagina.get_by_role("button", name="Ajustar").click()
    pagina.wait_for_load_state()
    assert "O saldo não pode ficar negativo." in pagina.locator(".aviso.erro").inner_text()
    _conferir_que_cabe(pagina)
