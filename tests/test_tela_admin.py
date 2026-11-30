"""Tela /admin num navegador de verdade, a 390 px de largura e sem HTMX (spec 015, T008).

Usa o Chrome instalado na máquina (na CI, o do ubuntu do GitHub) pelo Playwright.
Sem Chrome, os testes são pulados. Toda a rede externa é bloqueada: o HTMX (unpkg)
e as fontes não carregam, então a tela precisa funcionar só com o servidor.
"""

from collections.abc import Iterator

import pytest
from playwright.sync_api import Browser, Page

from circuitcrash.app import criar_app
from circuitcrash.dados.memoria import RepositorioMemoria
from conftest import abrir_pagina, conferir_que_cabe, subir_servidor

ADMIN = "luma_dev"  # apelido do jogador "novato", um dos dois perfis de demonstração


@pytest.fixture(scope="module")
def endereco() -> Iterator[str]:
    """Sobe o app com dados em memória, um servidor para o arquivo todo."""
    with pytest.MonkeyPatch.context() as mp:
        mp.setenv("ADMIN_USUARIO", ADMIN)
        app = criar_app(RepositorioMemoria())
    with subir_servidor(app) as endereco:
        yield endereco


@pytest.fixture
def pagina(navegador: Browser, endereco: str) -> Iterator[Page]:
    with abrir_pagina(navegador, endereco) as pagina:
        yield pagina


def _entrar_como_admin(pagina: Page, endereco: str) -> None:
    # O pedido usa os mesmos cookies da página, então a sessão vira a do "novato".
    pagina.context.request.post(f"{endereco}/jogador", form={"jogador_id": "novato"})


def test_painel_do_admin_cabe_em_390px(pagina: Page, endereco: str) -> None:
    _entrar_como_admin(pagina, endereco)
    resposta = pagina.goto(f"{endereco}/admin")
    assert resposta is not None and resposta.status == 200
    for secao in ("admin-resumo", "admin-ajuste", "admin-jogadores", "admin-acoes"):
        assert pagina.locator(f"#{secao}").is_visible()
    conferir_que_cabe(pagina)


def test_acesso_restrito_cabe_em_390px(pagina: Page, endereco: str) -> None:
    resposta = pagina.goto(f"{endereco}/admin")
    assert resposta is not None and resposta.status == 403
    assert pagina.get_by_role("heading", name="Acesso restrito").is_visible()
    conferir_que_cabe(pagina)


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
    conferir_que_cabe(pagina)


def test_aviso_de_erro_cabe_em_390px(pagina: Page, endereco: str) -> None:
    _entrar_como_admin(pagina, endereco)
    pagina.goto(f"{endereco}/admin")
    pagina.select_option('#admin-ajuste select[name="jogador_id"]', "kai")
    pagina.fill('#admin-ajuste input[name="valor"]', "-1000000")
    pagina.get_by_role("button", name="Ajustar").click()
    pagina.wait_for_load_state()
    assert "O saldo não pode ficar negativo." in pagina.locator(".aviso.erro").inner_text()
    conferir_que_cabe(pagina)
