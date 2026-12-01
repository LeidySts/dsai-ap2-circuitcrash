"""Aplicação web do CircuitCrash.

Starlette + Jinja2 + HTMX. O FastAPI é construído sobre o Starlette, então estas
rotas podem migrar para ele sem reescrever as telas.
"""

from __future__ import annotations

import contextlib
import os
import secrets
import time
from collections.abc import AsyncIterator, Callable
from datetime import date, datetime
from pathlib import Path
from typing import Any

from starlette.applications import Starlette
from starlette.middleware import Middleware
from starlette.middleware.sessions import SessionMiddleware
from starlette.requests import Request
from starlette.responses import JSONResponse, RedirectResponse, Response
from starlette.routing import Mount, Route
from starlette.staticfiles import StaticFiles
from starlette.templating import Jinja2Templates

from circuitcrash.dados.config import url_do_banco
from circuitcrash.dados.fabrica import criar_repositorio
from circuitcrash.dados.repositorio import Repositorio
from circuitcrash.domain import admin, bots, campeonato, conta, economia, loja, tabuleiro
from circuitcrash.domain.economia import LIMITE_DIARIO_FAGULHAS, RECOMPENSA_COLOCACAO
from circuitcrash.domain.modelos import PRECOS, Jogador, Raridade, ResultadoPartida, TipoPartida
from circuitcrash.login import google
from circuitcrash.mcps import servidor as servidor_mcp
from circuitcrash.web import visao

AQUI = Path(__file__).parent
templates = Jinja2Templates(directory=str(AQUI / "web" / "templates"))

JOGADOR_PADRAO = "veterano"

# Partidas de demonstração ficam em memória, uma por navegador.
_partidas: dict[str, tabuleiro.EstadoPartida] = {}
# Resultado gravado de cada partida terminada, com a mesma chave (spec 006).
_resultados: dict[str, ResultadoPartida] = {}


def _repo(request: Request) -> Repositorio:
    repo: Repositorio = request.app.state.repo
    return repo


def _jogador(request: Request) -> Jogador:
    repo = _repo(request)
    jogador = repo.obter_jogador(request.session.get("jogador_id", JOGADOR_PADRAO))
    if jogador is None:
        # Jogador sumiu (por exemplo, o banco foi recriado): volta à demonstração.
        request.session.pop("conta_google", None)
        jogador = repo.obter_jogador(JOGADOR_PADRAO)
    assert jogador is not None
    return jogador


def _render(request: Request, nome: str, pagina: str, **contexto: Any) -> Response:
    repo = _repo(request)
    jogador = _jogador(request)
    avatar = repo.obter_avatar(jogador.avatar_id) if jogador.avatar_id else None
    aviso = request.session.pop("aviso", None)
    return templates.TemplateResponse(
        request,
        nome,
        {
            "pagina": pagina,
            "eu": jogador,
            "meu_avatar": avatar,
            "jogadores_demo": repo.listar_jogadores()[:2],
            "aviso": aviso,
            "conta_google": bool(request.session.get("conta_google")),
            "google_ativo": request.app.state.google is not None,
            **contexto,
        },
    )


def _avisar(request: Request, ok: bool, mensagem: str) -> None:
    request.session["aviso"] = {"ok": ok, "texto": mensagem}


# ---------- páginas ----------


async def inicio(request: Request) -> Response:
    repo = _repo(request)
    jogador = _jogador(request)
    return _render(
        request,
        "inicio.html",
        "jogar",
        ranking=repo.ranking(5),
        missoes=repo.missoes_do_dia(jogador.id),
        avatares=repo.listar_avatares(),
    )


async def perfil(request: Request) -> Response:
    repo = _repo(request)
    jogador = _jogador(request)
    meus = repo.inventario(jogador.id)
    avatares = repo.listar_avatares()
    possuidos = [a for a in avatares if a.id in meus]
    proximo = _proximo_avatar(repo, jogador, meus)
    posicao = next((i + 1 for i, j in enumerate(repo.ranking(1000)) if j.id == jogador.id), None)
    return _render(
        request,
        "perfil.html",
        "perfil",
        partidas=repo.partidas_recentes(jogador.id),
        missoes=repo.missoes_do_dia(jogador.id),
        conquistas=repo.conquistas(jogador.id),
        possuidos=possuidos,
        proximo=proximo,
        posicao=posicao,
        preco_comum=PRECOS[Raridade.COMUM],
    )


def _proximo_avatar(repo: Repositorio, jogador: Jogador, meus: set[str]) -> dict[str, Any] | None:
    a_venda = sorted(
        (a for a in repo.listar_avatares() if a.preco is not None and a.id not in meus),
        key=lambda a: a.preco or 0,
    )
    alvo = next((a for a in a_venda if (a.preco or 0) > jogador.fagulhas), None)
    if alvo is None or alvo.preco is None:
        return None
    return {
        "avatar": alvo,
        "falta": alvo.preco - jogador.fagulhas,
        "pct": min(100, round(100 * jogador.fagulhas / alvo.preco)),
    }


async def pagina_loja(request: Request) -> Response:
    repo = _repo(request)
    jogador = _jogador(request)
    meus = repo.inventario(jogador.id)
    filtro = request.query_params.get("raridade", "todos")
    avatares = repo.listar_avatares()
    if filtro != "todos":
        avatares = [a for a in avatares if a.raridade.value == filtro]
    cartoes = []
    for a in avatares:
        if a.id == jogador.avatar_id:
            estado = "em_uso"
        elif a.id in meus:
            estado = "possui"
        elif a.preco is None:
            estado = "exclusivo"
        elif a.preco <= jogador.fagulhas:
            estado = "comprar"
        else:
            estado = "falta"
        cartoes.append({"avatar": a, "estado": estado, "falta": (a.preco or 0) - jogador.fagulhas})
    filtros = [("todos", "Todos")] + [(r.value, r.rotulo) for r in Raridade]
    return _render(
        request,
        "loja.html",
        "loja",
        cartoes=cartoes,
        filtro=filtro,
        filtros=filtros,
        recompensas=RECOMPENSA_COLOCACAO,
        limite_diario=LIMITE_DIARIO_FAGULHAS,
    )


async def comprar(request: Request) -> Response:
    form = await request.form()
    resultado = loja.comprar(_repo(request), _jogador(request).id, str(form.get("avatar_id", "")))
    _avisar(request, resultado.ok, resultado.mensagem)
    return RedirectResponse("/loja", status_code=303)


async def usar(request: Request) -> Response:
    form = await request.form()
    resultado = loja.equipar(_repo(request), _jogador(request).id, str(form.get("avatar_id", "")))
    _avisar(request, resultado.ok, resultado.mensagem)
    destino = str(form.get("voltar", "/loja"))
    return RedirectResponse(destino if destino in ("/loja", "/perfil") else "/loja", status_code=303)


async def ranking(request: Request) -> Response:
    repo = _repo(request)
    return _render(
        request,
        "ranking.html",
        "ranking",
        jogadores=repo.ranking(50),
        avatares={a.id: a for a in repo.listar_avatares()},
    )


def _eh_admin(request: Request) -> bool:
    return admin.eh_admin(_jogador(request).apelido, request.app.state.admin_usuario)


def _acesso_restrito(request: Request) -> Response:
    resposta = _render(request, "admin.html", "admin", restrito=True)
    resposta.status_code = 403
    return resposta


async def painel_admin(request: Request) -> Response:
    """Painel de administração (spec 015). Só o jogador de ADMIN_USUARIO vê o conteúdo."""
    repo = _repo(request)
    if not _eh_admin(request):
        return _acesso_restrito(request)
    jogadores = sorted(repo.listar_jogadores(), key=lambda j: -j.rating)
    return _render(
        request,
        "admin.html",
        "admin",
        restrito=False,
        resumo=admin.resumo([j.fagulhas for j in jogadores], repo.total_partidas()),
        jogadores=jogadores,
        acoes=repo.acoes_admin(),
        apelidos={j.id: j.apelido for j in jogadores},
        campeonatos=[
            (c, len(repo.inscricoes(c.id)), campeonato.estado(c, request.app.state.hoje()))
            for c in repo.listar_campeonatos()
            if c.id is not None
        ],
        # O botão "Encerrar e premiar" só aparece quando o campeonato já pode ser encerrado.
        aguardando=campeonato.EstadoCampeonato.AGUARDANDO_ENCERRAMENTO,
    )


async def ajuste_admin(request: Request) -> Response:
    """Soma ou subtrai Fagulhas de um jogador (spec 015, FR-003 e FR-005)."""
    if not _eh_admin(request):
        return _acesso_restrito(request)
    repo = _repo(request)
    form = await request.form()
    alvo = repo.obter_jogador(str(form.get("jogador_id", "")))
    try:
        valor = admin.ler_valor(str(form.get("valor", "")))
        if alvo is None:
            raise ValueError("Jogador não encontrado.")
        novo_saldo = repo.ajustar_fagulhas(_jogador(request).apelido, alvo.id, valor, datetime.now())
    except ValueError as erro:
        _avisar(request, False, str(erro))
    else:
        _avisar(request, True, f"Fagulhas de {alvo.apelido} ajustadas em {valor:+d}. Novo saldo: {novo_saldo}.")
    return RedirectResponse("/admin", status_code=303)


async def criar_campeonato_admin(request: Request) -> Response:
    """Cria um campeonato pelo painel (spec 016, FR-001 e FR-006)."""
    if not _eh_admin(request):
        return _acesso_restrito(request)
    form = await request.form()
    campos = [str(form.get(nome, "")) for nome in ("nome", "inicio", "fim", "partidas", "vagas")]
    try:
        novo = campeonato.ler_campeonato(*campos)
    except ValueError as erro:
        _avisar(request, False, str(erro))
    else:
        _repo(request).criar_campeonato(novo)
        _avisar(request, True, f"Campeonato {novo.nome} criado.")
    return RedirectResponse("/admin", status_code=303)


def _texto_dos_premios(premios: list[campeonato.Premio], apelidos: dict[str, str]) -> str:
    partes = [
        f"{apelidos.get(p.jogador_id, p.jogador_id)} {p.fagulhas} Fagulhas" + (" e a Coroa" if p.coroa else "")
        for p in premios
    ]
    return "Prêmios: " + "; ".join(partes) + "."


async def encerrar_campeonato_admin(request: Request) -> Response:
    """Encerra o campeonato e paga os prêmios uma vez só (spec 016, FR-004 e FR-006)."""
    if not _eh_admin(request):
        return _acesso_restrito(request)
    repo = _repo(request)
    campeonato_id: int = request.path_params["campeonato_id"]
    atual = repo.obter_campeonato(campeonato_id)
    try:
        if atual is None:
            raise ValueError("Campeonato não encontrado.")
        campeonato.validar_encerramento(atual, request.app.state.hoje())
        inscritos = [i.jogador_id for i in repo.inscricoes(campeonato_id)]
        tabela = campeonato.classificacao(
            atual, repo.inscricoes(campeonato_id), repo.partidas_no_periodo(inscritos, atual.inicio, atual.fim)
        )
        ja_tem_coroa = [j for j in inscritos if campeonato.AVATAR_CAMPEAO in repo.inventario(j)]
        premios = campeonato.premios(tabela, ja_tem_coroa)
        if not repo.encerrar_campeonato(campeonato_id, premios):
            raise ValueError("Este campeonato já foi encerrado.")
    except ValueError as erro:
        _avisar(request, False, str(erro))
    else:
        apelidos = {j.id: j.apelido for j in repo.listar_jogadores()}
        resultado = _texto_dos_premios(premios, apelidos) if premios else "Como ninguém jogou, não houve prêmios."
        _avisar(request, True, f"Campeonato {atual.nome} encerrado. {resultado}")
    return RedirectResponse("/admin", status_code=303)


async def pagina_campeonatos(request: Request) -> Response:
    """Lista pública dos campeonatos, com a inscrição (spec 016, FR-002 e FR-005)."""
    repo = _repo(request)
    hoje = request.app.state.hoje()
    eu = _jogador(request).id
    itens = []
    for c in repo.listar_campeonatos():
        if c.id is None:
            continue
        inscritos = [i.jogador_id for i in repo.inscricoes(c.id)]
        itens.append(
            {
                "campeonato": c,
                "estado": campeonato.estado(c, hoje),
                "inscritos": len(inscritos),
                "inscrito": eu in inscritos,
            }
        )
    return _render(
        request,
        "campeonatos.html",
        "campeonatos",
        itens=itens,
        abertas=campeonato.EstadoCampeonato.INSCRICOES_ABERTAS,
    )


async def inscrever_campeonato(request: Request) -> Response:
    """Inscreve o jogador da sessão; as regras de prazo e vagas ficam no domínio."""
    repo = _repo(request)
    campeonato_id: int = request.path_params["campeonato_id"]
    atual = repo.obter_campeonato(campeonato_id)
    eu = _jogador(request).id
    form = await request.form()
    try:
        if atual is None:
            raise ValueError("Campeonato não encontrado.")
        hoje: date = request.app.state.hoje()
        campeonato.validar_inscricao(atual, [i.jogador_id for i in repo.inscricoes(campeonato_id)], eu, hoje)
        repo.inscrever(campeonato_id, eu, datetime.combine(hoje, datetime.now().time()))
    except ValueError as erro:
        _avisar(request, False, str(erro))
    else:
        _avisar(request, True, f"Você se inscreveu em {atual.nome}.")
    # Volta só para a lista ou para a página deste campeonato, nunca para um endereço vindo de fora.
    destino = str(form.get("voltar", ""))
    pagina_deste = f"/campeonatos/{campeonato_id}" if atual is not None else None
    return RedirectResponse(destino if destino == pagina_deste else "/campeonatos", status_code=303)


async def pagina_campeonato(request: Request) -> Response:
    """Página de um campeonato: dados, inscrição e classificação (spec 016, FR-003 e FR-005)."""
    repo = _repo(request)
    campeonato_id: int = request.path_params["campeonato_id"]
    atual = repo.obter_campeonato(campeonato_id)
    if atual is None:
        resposta = _render(request, "campeonato.html", "campeonatos", nao_encontrado=True)
        resposta.status_code = 404
        return resposta
    inscricoes = repo.inscricoes(campeonato_id)
    inscritos = [i.jogador_id for i in inscricoes]
    partidas = repo.partidas_no_periodo(inscritos, atual.inicio, atual.fim)
    eu = _jogador(request).id
    return _render(
        request,
        "campeonato.html",
        "campeonatos",
        nao_encontrado=False,
        c=atual,
        estado=campeonato.estado(atual, request.app.state.hoje()),
        abertas=campeonato.EstadoCampeonato.INSCRICOES_ABERTAS,
        inscritos=len(inscritos),
        inscrito=eu in inscritos,
        tabela=campeonato.classificacao(atual, inscricoes, partidas),
        apelidos={j.id: j.apelido for j in repo.listar_jogadores()},
        meu_id=eu,
    )


async def regras(request: Request) -> Response:
    return _render(
        request,
        "regras.html",
        "regras",
        objetivos=tabuleiro.OBJETIVOS,
        recompensas=RECOMPENSA_COLOCACAO,
        precos=PRECOS,
        limite_diario=LIMITE_DIARIO_FAGULHAS,
    )


async def trocar_jogador(request: Request) -> Response:
    form = await request.form()
    jogador_id = str(form.get("jogador_id", JOGADOR_PADRAO))
    # Só os perfis de demonstração: ninguém entra no perfil de outra pessoa por aqui (spec 008).
    if jogador_id in {j.id for j in _repo(request).listar_jogadores()[:2]}:
        request.session["jogador_id"] = jogador_id
        request.session.pop("conta_google", None)
    referer = request.headers.get("referer", "/")
    return RedirectResponse(referer if referer.startswith(str(request.base_url)) else "/", status_code=303)


# ---------- login Google (spec 008) ----------


def _redirect_uri(request: Request, config: google.ConfigGoogle) -> str:
    return config.redirect_uri or str(request.url_for("retorno_google"))


def _encerrar_partida(request: Request) -> None:
    chave = request.session.pop("partida_id", None)
    if chave:
        _partidas.pop(chave, None)
        _resultados.pop(chave, None)


async def entrar(request: Request) -> Response:
    config: google.ConfigGoogle | None = request.app.state.google
    if config is None:
        _avisar(request, False, "O login com Google não está configurado neste servidor.")
        return RedirectResponse("/", status_code=303)
    tentativa = google.nova_tentativa()
    request.session["login_google"] = tentativa.para_sessao()
    url = google.url_de_autorizacao(config, _redirect_uri(request, config), tentativa)
    return RedirectResponse(url, status_code=303)


async def retorno_google(request: Request) -> Response:
    config: google.ConfigGoogle | None = request.app.state.google
    # A tentativa vale uma vez só.
    tentativa = google.Tentativa.da_sessao(request.session.pop("login_google", None))
    parametros = request.query_params
    if config is None:
        return RedirectResponse("/", status_code=303)
    if parametros.get("error"):
        _avisar(request, False, "Login cancelado.")
        return RedirectResponse("/", status_code=303)
    code = parametros.get("code", "")
    state = parametros.get("state", "")
    if tentativa is None or not code or not secrets.compare_digest(state.encode(), tentativa.state.encode()):
        _avisar(request, False, "Esta resposta não pertence à sua tentativa de login. Tente de novo.")
        return RedirectResponse("/", status_code=303)

    trocar: google.TrocarCodigo = request.app.state.trocar_codigo
    try:
        info = trocar(config, code, tentativa.verificador, _redirect_uri(request, config))
        identidade = conta.conferir_identidade(info, config.client_id, tentativa.nonce, int(time.time()))
        jogador = conta.entrar_com_google(_repo(request), identidade, date.today())
    except conta.ErroLogin as erro:
        _avisar(request, False, str(erro))
        return RedirectResponse("/", status_code=303)

    _encerrar_partida(request)
    request.session["jogador_id"] = jogador.id
    request.session["conta_google"] = True
    _avisar(request, True, f"Olá, {jogador.apelido}!")
    return RedirectResponse("/perfil", status_code=303)


async def sair(request: Request) -> Response:
    _encerrar_partida(request)
    request.session.pop("jogador_id", None)
    request.session.pop("conta_google", None)
    _avisar(request, True, "Você saiu.")
    return RedirectResponse("/", status_code=303)


async def saude(request: Request) -> Response:
    return JSONResponse({"status": "ok"})


# ---------- partida de demonstração ----------


def _partida(request: Request) -> tabuleiro.EstadoPartida:
    chave = request.session.get("partida_id")
    if not chave or chave not in _partidas:
        chave = secrets.token_hex(8)
        request.session["partida_id"] = chave
        _partidas[chave] = tabuleiro.nova_partida()
    return _partidas[chave]


def _gravar_se_terminou(request: Request, estado: tabuleiro.EstadoPartida) -> bool:
    """Grava o resultado do jogador ativo uma única vez, quando a partida termina.

    Devolve True só na requisição que gravou.
    """
    chave = request.session.get("partida_id")
    if not estado.terminou or not chave or chave in _resultados:
        return False
    repo = _repo(request)
    jogador = _jogador(request)
    # Contra o computador a partida é casual: metade das Fagulhas, sem rating e fora dos campeonatos.
    tipo = TipoPartida.CASUAL if estado.niveis else TipoPartida.RANQUEADA
    resultado = economia.resultado_da_demo(jogador, estado, repo.fagulhas_ganhas_hoje(jogador.id), tipo)
    repo.registrar_partida(jogador.id, resultado)
    _resultados[chave] = resultado
    return True


def _contexto_partida(request: Request, estado: tabuleiro.EstadoPartida) -> dict[str, Any]:
    contra_bots = bool(estado.niveis)
    jogadores = [
        {
            "j": j,
            "pontos": estado.pontos[j.indice],
            "energizado": tabuleiro.circuito_do_jogador(estado, j.indice)[1],
            # Contra o computador: o nível de cada bot e as bases sem jogador.
            "nivel": NOMES_DOS_NIVEIS.get(estado.niveis.get(j.indice, ""), ""),
            "fora": contra_bots and j.indice not in estado.participantes,
        }
        for j in tabuleiro.JOGADORES_DEMO
    ]
    # A partida contra o computador é casual: a colocação paga metade (spec 017).
    recompensas = {c: v // 2 for c, v in RECOMPENSA_COLOCACAO.items()} if contra_bots else RECOMPENSA_COLOCACAO
    return {
        "estado": estado,
        "contra_bots": contra_bots,
        "casas": visao.casas(estado),
        "mao": visao.mao(estado),
        "jogadores": jogadores,
        "classificacao": tabuleiro.classificacao(estado) if estado.terminou else [],
        "recompensas": recompensas,
        "max_rodadas": tabuleiro.MAX_RODADAS,
        "objetivos": tabuleiro.OBJETIVOS,
        "resultado": _resultados.get(request.session.get("partida_id", "")),
        "limite_diario": LIMITE_DIARIO_FAGULHAS,
    }


async def partida(request: Request) -> Response:
    estado = _partida(request)
    _gravar_se_terminou(request, estado)
    return _render(request, "partida.html", "jogar", **_contexto_partida(request, estado))


async def _responder_jogo(request: Request) -> Response:
    estado = _partida(request)
    bots.jogar_vez_dos_bots(estado)
    gravou = _gravar_se_terminou(request, estado)
    if request.headers.get("hx-request"):
        resposta = templates.TemplateResponse(request, "_jogo.html", _contexto_partida(request, estado))
        if gravou:
            # O cabeçalho fica fora do #jogo: recarrega a página para mostrar as Fagulhas novas.
            resposta.headers["HX-Refresh"] = "true"
        return resposta
    return RedirectResponse("/partida", status_code=303)


def _inteiro(valor: Any, padrao: int = -1) -> int:
    try:
        return int(str(valor))
    except ValueError:
        return padrao


async def acao_selecionar(request: Request) -> Response:
    form = await request.form()
    tabuleiro.selecionar(_partida(request), _inteiro(form.get("indice")))
    return await _responder_jogo(request)


async def acao_girar_mao(request: Request) -> Response:
    tabuleiro.girar_selecionada(_partida(request))
    return await _responder_jogo(request)


async def acao_jogar(request: Request) -> Response:
    form = await request.form()
    tabuleiro.jogar_na_casa(_partida(request), _inteiro(form.get("linha")), _inteiro(form.get("coluna")))
    return await _responder_jogo(request)


async def acao_passar(request: Request) -> Response:
    tabuleiro.passar(_partida(request))
    return await _responder_jogo(request)


async def acao_carta(request: Request) -> Response:
    form = await request.form()
    estado = _partida(request)
    carta = str(form.get("carta", ""))
    linha = _inteiro(form.get("linha"))
    coluna = _inteiro(form.get("coluna"))
    if carta == "isolante":
        tabuleiro.usar_isolante(estado, 0, linha, coluna)
    elif carta == "curto":
        tabuleiro.usar_curto(estado, 0, linha, coluna)
    elif carta == "ponte":
        tabuleiro.usar_ponte(estado, 0, linha, coluna, str(form.get("direcao", "")))
    else:
        estado.mensagem = "Carta desconhecida."
        estado.erro = True
    return await _responder_jogo(request)


LUGARES_DOS_BOTS = [(j.indice, j.nome) for j in tabuleiro.JOGADORES_DEMO[1:]]
NOMES_DOS_NIVEIS = {"facil": "Fácil", "medio": "Médio", "dificil": "Difícil"}


async def pagina_contra_bots(request: Request) -> Response:
    """Página para montar a partida contra o computador (spec 017, FR-001)."""
    return _render(request, "contra_bots.html", "jogar", lugares=LUGARES_DOS_BOTS, niveis=NOMES_DOS_NIVEIS)


def _comecar_contra_bots(request: Request, niveis: dict[int, str]) -> None:
    """Partida nova contra estes bots, com semente nova, na sessão do jogador.

    Levanta ValueError (das regras) se a escolha de bots for inválida.
    """
    estado = tabuleiro.nova_partida_contra_bots(niveis, request.app.state.sortear_semente())
    chave = secrets.token_hex(8)
    request.session["partida_id"] = chave
    _partidas[chave] = estado


async def montar_contra_bots(request: Request) -> Response:
    """Cria a partida contra os bots escolhidos e leva para a tela da partida."""
    form = await request.form()
    niveis = {lugar: str(form.get(f"lugar_{lugar}", "")) for lugar, _ in LUGARES_DOS_BOTS}
    try:
        _comecar_contra_bots(request, {lugar: nivel for lugar, nivel in niveis.items() if nivel})
    except ValueError as erro:
        _avisar(request, False, str(erro))
        return RedirectResponse("/partida/contra-bots", status_code=303)
    return RedirectResponse("/partida", status_code=303)


async def acao_nova(request: Request) -> Response:
    """Jogar de novo: contra os mesmos bots, se a partida era contra o computador; senão, a demonstração."""
    niveis = dict(_partida(request).niveis)
    _encerrar_partida(request)
    if niveis:
        _comecar_contra_bots(request, niveis)
    else:
        _partida(request)
    return await _responder_jogo(request)


def criar_app(
    repo: Repositorio | None = None,
    google_config: google.ConfigGoogle | None = None,
    trocar_codigo: google.TrocarCodigo | None = None,
    hoje: Callable[[], date] | None = None,
    sortear_semente: Callable[[], int] | None = None,
) -> Starlette:
    rotas = [
        Route("/", inicio),
        Route("/partida", partida),
        Route("/partida/selecionar", acao_selecionar, methods=["POST"]),
        Route("/partida/girar-mao", acao_girar_mao, methods=["POST"]),
        Route("/partida/jogar", acao_jogar, methods=["POST"]),
        Route("/partida/passar", acao_passar, methods=["POST"]),
        Route("/partida/carta", acao_carta, methods=["POST"]),
        Route("/partida/nova", acao_nova, methods=["POST"]),
        Route("/partida/contra-bots", pagina_contra_bots),
        Route("/partida/contra-bots", montar_contra_bots, methods=["POST"]),
        Route("/perfil", perfil),
        Route("/loja", pagina_loja),
        Route("/loja/comprar", comprar, methods=["POST"]),
        Route("/loja/usar", usar, methods=["POST"]),
        Route("/ranking", ranking),
        Route("/regras", regras),
        Route("/admin", painel_admin),
        Route("/admin/ajuste", ajuste_admin, methods=["POST"]),
        Route("/campeonatos", pagina_campeonatos),
        Route("/campeonatos/{campeonato_id:int}", pagina_campeonato),
        Route("/campeonatos/{campeonato_id:int}/inscrever", inscrever_campeonato, methods=["POST"]),
        Route("/admin/campeonatos", criar_campeonato_admin, methods=["POST"]),
        Route("/admin/campeonatos/{campeonato_id:int}/encerrar", encerrar_campeonato_admin, methods=["POST"]),
        Route("/jogador", trocar_jogador, methods=["POST"]),
        Route("/entrar", entrar),
        Route("/auth/google/retorno", retorno_google, name="retorno_google"),
        Route("/sair", sair, methods=["POST"]),
        Route("/health", saude),
        Mount("/static", app=StaticFiles(directory=str(AQUI / "web" / "static")), name="static"),
    ]
    # Sem repositório passado: banco se DATABASE_URL estiver preenchida, senão dados em memória.
    dados = repo or criar_repositorio(url_do_banco())

    # Servidor MCP público em /mcp (spec 012): mesmo banco, sem gravar partidas, sem sessão.
    mcp = servidor_mcp.criar_servidor(dados, publico=True)
    mcp_app = mcp.streamable_http_app(streamable_http_path="/mcp", stateless_http=True, host="0.0.0.0")
    rotas.extend(mcp_app.routes)

    @contextlib.asynccontextmanager
    async def ciclo_de_vida(_app: Starlette) -> AsyncIterator[None]:
        async with mcp.session_manager.run():
            yield

    chave = os.environ.get("SECRET_KEY") or secrets.token_hex(32)
    app = Starlette(
        routes=rotas,
        middleware=[Middleware(SessionMiddleware, secret_key=chave, same_site="lax")],
        lifespan=ciclo_de_vida,
    )
    app.state.repo = dados
    # Sem configuração passada: GOOGLE_CLIENT_ID e GOOGLE_CLIENT_SECRET; vazias, o login fica desligado.
    app.state.google = google_config or google.ConfigGoogle.do_ambiente()
    app.state.trocar_codigo = trocar_codigo or google.trocar_codigo
    # Painel /admin (spec 015): apelido do administrador; vazia, ninguém entra.
    app.state.admin_usuario = os.environ.get("ADMIN_USUARIO")
    # Dia de "hoje" para as regras com data (spec 016); os testes passam um dia fixo.
    app.state.hoje = hoje or date.today
    # Semente de cada partida contra o computador (spec 017); os testes passam uma fixa.
    app.state.sortear_semente = sortear_semente or (lambda: secrets.randbelow(2**31))
    return app


app = criar_app()
