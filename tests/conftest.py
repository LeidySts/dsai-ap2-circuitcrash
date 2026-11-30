import contextlib
import socket
import threading
import time as relogio
from collections.abc import Iterator
from datetime import date, datetime, time
from pathlib import Path

import pytest
import uvicorn
from playwright.sync_api import Browser, Page, Route, sync_playwright
from playwright.sync_api import Error as ErroPlaywright
from starlette.applications import Starlette

from circuitcrash.dados.carga import carregar_exemplo
from circuitcrash.dados.memoria import RepositorioMemoria
from circuitcrash.dados.repositorio import Repositorio
from circuitcrash.dados.sql import RepositorioSQL

# Dia fixo para "hoje", "ontem" e as missões do dia não dependerem do relógio.
HOJE = date(2026, 10, 4)
# Hora fixa para as partidas gravadas nos testes. Com a hora do relógio, uma partida
# gravada entre 00:00 e 00:30 ficava antes das de exemplo de "hoje" (00:30) e os
# testes falhavam nesse horário (na CI, em UTC, das 21:00 às 21:30 no Brasil).
AGORA = datetime.combine(HOJE, time(12, 0))


def abrir_repo_sql(url: str) -> RepositorioSQL:
    """RepositorioSQL com o dia e a hora fixos dos testes."""
    return RepositorioSQL(url, hoje=lambda: HOJE, agora=lambda: AGORA)


def url_sqlite(pasta: Path) -> str:
    return f"sqlite:///{(pasta / 'teste.db').as_posix()}"


def criar_repo_sql(pasta: Path) -> RepositorioSQL:
    """SQLite em arquivo temporário, migrado e com os dados de exemplo."""
    url = url_sqlite(pasta)
    carregar_exemplo(url, hoje=HOJE)
    return abrir_repo_sql(url)


@pytest.fixture(params=["memoria", "sql"])
def repo(request: pytest.FixtureRequest, tmp_path: Path) -> Iterator[Repositorio]:
    """Memória e SQL, as duas com a mesma hora fixa (AGORA) nas partidas gravadas."""
    if request.param == "memoria":
        yield RepositorioMemoria(agora=lambda: AGORA)
        return
    sql = criar_repo_sql(tmp_path)
    yield sql
    sql.fechar()


# ---------- páginas (TestClient) ----------


class Calendario:
    """O dia de "hoje" do app (`criar_app(hoje=...)`), que o teste muda à mão."""

    def __init__(self, dia: date) -> None:
        self.dia = dia

    def __call__(self) -> date:
        return self.dia


def texto_do_aviso(html: str) -> str:
    """Texto do aviso de sucesso ou erro mostrado no topo da página."""
    inicio = html.index('class="aviso')
    return html[inicio : html.index("</div>", inicio)]


# ---------- telas no Chrome (Playwright) ----------

LARGURA_CELULAR = 390


@contextlib.contextmanager
def subir_servidor(app: Starlette) -> Iterator[str]:
    """Sobe o app com uvicorn numa porta livre e devolve o endereço."""
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        porta = s.getsockname()[1]
    servidor = uvicorn.Server(uvicorn.Config(app, host="127.0.0.1", port=porta, log_level="warning"))
    linha = threading.Thread(target=servidor.run, daemon=True)
    linha.start()
    limite = relogio.monotonic() + 15
    while not servidor.started:
        if relogio.monotonic() > limite:
            raise RuntimeError("O servidor de teste não subiu.")
        relogio.sleep(0.05)
    try:
        yield f"http://127.0.0.1:{porta}"
    finally:
        servidor.should_exit = True
        linha.join(timeout=5)


@pytest.fixture(scope="session")
def navegador() -> Iterator[Browser]:
    """O Chrome instalado (na CI, o do ubuntu do GitHub). Sem Chrome, os testes de tela são pulados."""
    with sync_playwright() as p:
        try:
            chrome = p.chromium.launch(channel="chrome")
        except ErroPlaywright as erro:
            pytest.skip(f"Chrome não disponível para o Playwright: {erro}")
        yield chrome
        chrome.close()


@contextlib.contextmanager
def abrir_pagina(navegador: Browser, endereco: str) -> Iterator[Page]:
    """Página de 390 × 844 px com toda a rede externa bloqueada (sem HTMX e sem fontes)."""
    contexto = navegador.new_context(viewport={"width": LARGURA_CELULAR, "height": 844})

    def so_o_servidor(rota: Route) -> None:
        if rota.request.url.startswith(endereco):
            rota.continue_()
        else:
            rota.abort()

    contexto.route("**/*", so_o_servidor)
    try:
        yield contexto.new_page()
    finally:
        contexto.close()


def conferir_que_cabe(pagina: Page) -> None:
    """Nada passa dos 390 px: a página não rola de lado e as tabelas cabem inteiras."""
    largura = pagina.evaluate("document.documentElement.scrollWidth")
    assert largura <= LARGURA_CELULAR, f"a página tem {largura} px e rola para o lado"
    for caixa in pagina.locator(".rolagem").all():
        interna, visivel = caixa.evaluate("e => [e.scrollWidth, e.clientWidth]")
        assert interna <= visivel, f"uma tabela tem {interna} px num espaço de {visivel} px"
