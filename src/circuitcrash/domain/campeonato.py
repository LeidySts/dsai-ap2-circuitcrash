"""Regras dos campeonatos (spec 016).

Python puro: sem banco, rede nem relógio. As datas entram como parâmetro.
"""

import re
from collections.abc import Collection, Iterable, Sequence
from dataclasses import dataclass
from datetime import date, datetime
from enum import Enum

VAGAS_MIN = 2
VAGAS_MAX = 16
PARTIDAS_MIN = 1
PARTIDAS_MAX = 10
PARTIDAS_PADRAO = 3
# Prêmios pagos ao encerrar (fora do limite diário de Fagulhas).
PREMIOS_FAGULHAS = {1: 300, 2: 150, 3: 75}
AVATAR_CAMPEAO = "coroa"


@dataclass(frozen=True)
class Campeonato:
    nome: str
    inicio: date
    fim: date
    partidas_que_contam: int
    vagas: int
    encerrado: bool = False
    id: int | None = None  # dado pelo repositório ao gravar


def criar_campeonato(
    nome: str,
    inicio: date,
    fim: date,
    partidas_que_contam: int = PARTIDAS_PADRAO,
    vagas: int = VAGAS_MAX,
) -> Campeonato:
    """Campeonato novo, com as inscrições abertas. Dados inválidos levantam ValueError."""
    nome_limpo = nome.strip()
    if not nome_limpo:
        raise ValueError("Informe o nome do campeonato.")
    if fim < inicio:
        raise ValueError("A data de fim não pode ser antes da data de início.")
    if not VAGAS_MIN <= vagas <= VAGAS_MAX:
        raise ValueError(f"O campeonato precisa ter de {VAGAS_MIN} a {VAGAS_MAX} vagas.")
    if not PARTIDAS_MIN <= partidas_que_contam <= PARTIDAS_MAX:
        raise ValueError(f"Contam de {PARTIDAS_MIN} a {PARTIDAS_MAX} partidas por jogador.")
    return Campeonato(nome_limpo, inicio, fim, partidas_que_contam, vagas)


class EstadoCampeonato(Enum):
    INSCRICOES_ABERTAS = "Inscrições abertas"
    EM_ANDAMENTO = "Em andamento"
    AGUARDANDO_ENCERRAMENTO = "Aguardando encerramento"
    ENCERRADO = "Encerrado"

    @property
    def texto(self) -> str:
        return self.value


def estado(campeonato: Campeonato, hoje: date) -> EstadoCampeonato:
    """Inscrições até o dia anterior ao início; partidas do início ao fim; depois, à espera do admin."""
    if campeonato.encerrado:
        return EstadoCampeonato.ENCERRADO
    if hoje < campeonato.inicio:
        return EstadoCampeonato.INSCRICOES_ABERTAS
    if hoje <= campeonato.fim:
        return EstadoCampeonato.EM_ANDAMENTO
    return EstadoCampeonato.AGUARDANDO_ENCERRAMENTO


def _inteiro_ou_padrao(texto: str, padrao: int) -> int:
    limpo = texto.strip()
    if not limpo:
        return padrao
    if not re.fullmatch(r"[0-9]+", limpo):
        raise ValueError("Informe números inteiros nas partidas e nas vagas.")
    return int(limpo)


def ler_campeonato(nome: str, inicio: str, fim: str, partidas: str, vagas: str) -> Campeonato:
    """Campeonato a partir do formulário do /admin: datas no formato do campo de data (2026-12-01).

    Partidas e vagas em branco usam o padrão. Depois de ler, valem as regras de criar_campeonato.
    """
    try:
        data_inicio, data_fim = date.fromisoformat(inicio.strip()), date.fromisoformat(fim.strip())
    except ValueError:
        raise ValueError("Informe as datas de início e de fim.") from None
    return criar_campeonato(
        nome,
        data_inicio,
        data_fim,
        _inteiro_ou_padrao(partidas, PARTIDAS_PADRAO),
        _inteiro_ou_padrao(vagas, VAGAS_MAX),
    )


def validar_inscricao(campeonato: Campeonato, inscritos: Collection[str], jogador_id: str, hoje: date) -> None:
    """Recusa a inscrição com ValueError; não devolve nada quando ela pode ser feita.

    Inscrições vão até o dia anterior ao início. Quem já está inscrito fica sabendo
    disso antes de qualquer outra mensagem.
    """
    if jogador_id in inscritos:
        raise ValueError("Você já está inscrito.")
    if campeonato.encerrado or hoje >= campeonato.inicio:
        raise ValueError("Inscrições encerradas.")
    if len(inscritos) >= campeonato.vagas:
        raise ValueError("Inscrições esgotadas.")


@dataclass(frozen=True)
class Inscricao:
    jogador_id: str
    quando: datetime


@dataclass(frozen=True)
class PartidaDoCampeonato:
    """Uma partida gravada (spec 006) de um jogador, com a hora em que terminou.

    Só as ranqueadas contam no campeonato; as casuais (como contra o computador, spec 017) não.
    """

    jogador_id: str
    terminada_em: datetime
    colocacao: int
    pontos: int
    ranqueada: bool = True


@dataclass(frozen=True)
class LinhaClassificacao:
    posicao: int
    jogador_id: str
    partidas: int
    pontos: int
    vitorias: int


def classificacao(
    campeonato: Campeonato,
    inscricoes: Sequence[Inscricao],
    partidas: Iterable[PartidaDoCampeonato],
) -> list[LinhaClassificacao]:
    """Tabela do campeonato: todos os inscritos, do maior total de pontos para o menor.

    Contam as primeiras partidas de cada inscrito, pela hora de término, entre 00:00
    do início e 23:59 do fim, até partidas_que_contam. Desempate: mais 1º lugares
    nessas partidas; depois, quem se inscreveu antes.
    """
    inscrito_em: dict[str, datetime] = {}
    for inscricao in inscricoes:
        inscrito_em.setdefault(inscricao.jogador_id, inscricao.quando)

    no_periodo = sorted(
        (
            p
            for p in partidas
            if p.ranqueada
            and p.jogador_id in inscrito_em
            and campeonato.inicio <= p.terminada_em.date() <= campeonato.fim
        ),
        key=lambda p: p.terminada_em,
    )
    contadas: dict[str, list[PartidaDoCampeonato]] = {jogador_id: [] for jogador_id in inscrito_em}
    for p in no_periodo:
        if len(contadas[p.jogador_id]) < campeonato.partidas_que_contam:
            contadas[p.jogador_id].append(p)

    def pontos(jogador_id: str) -> int:
        return sum(p.pontos for p in contadas[jogador_id])

    def vitorias(jogador_id: str) -> int:
        return sum(1 for p in contadas[jogador_id] if p.colocacao == 1)

    ordem = sorted(inscrito_em, key=lambda j: (-pontos(j), -vitorias(j), inscrito_em[j]))
    return [
        LinhaClassificacao(posicao, jogador_id, len(contadas[jogador_id]), pontos(jogador_id), vitorias(jogador_id))
        for posicao, jogador_id in enumerate(ordem, start=1)
    ]


@dataclass(frozen=True)
class Premio:
    posicao: int
    jogador_id: str
    fagulhas: int
    coroa: bool


def premios(tabela: Sequence[LinhaClassificacao], ja_tem_coroa: Collection[str]) -> list[Premio]:
    """Prêmios do pódio, na ordem da tabela, só para quem jogou pelo menos 1 partida.

    Quem não jogou sai do pódio e o prêmio passa ao próximo que jogou. O 1º ganha
    a Coroa, a não ser que já a tenha; as Fagulhas são pagas de qualquer jeito.
    """
    jogaram = [linha for linha in tabela if linha.partidas > 0]
    return [
        Premio(posicao, linha.jogador_id, fagulhas, coroa=posicao == 1 and linha.jogador_id not in ja_tem_coroa)
        for (posicao, fagulhas), linha in zip(sorted(PREMIOS_FAGULHAS.items()), jogaram, strict=False)
    ]


def validar_encerramento(campeonato: Campeonato, hoje: date) -> None:
    """Recusa com ValueError; o encerramento vale a partir do dia seguinte ao fim."""
    if campeonato.encerrado:
        raise ValueError("Este campeonato já foi encerrado.")
    if hoje <= campeonato.fim:
        raise ValueError("O campeonato só pode ser encerrado depois do dia do fim.")
