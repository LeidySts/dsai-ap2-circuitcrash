"""Regras dos campeonatos (spec 016).

Python puro: sem banco, rede nem relógio. As datas entram como parâmetro.
"""

from collections.abc import Collection
from dataclasses import dataclass
from datetime import date

VAGAS_MIN = 2
VAGAS_MAX = 16
PARTIDAS_MIN = 1
PARTIDAS_MAX = 10
PARTIDAS_PADRAO = 3


@dataclass(frozen=True)
class Campeonato:
    nome: str
    inicio: date
    fim: date
    partidas_que_contam: int
    vagas: int
    encerrado: bool = False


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
