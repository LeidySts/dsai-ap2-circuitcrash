"""Contrato da camada de dados.

As telas só conversam com este Protocol. Hoje quem responde é o
RepositorioMemoria (dados de exemplo); a implementação com banco de dados
deve seguir exatamente estes métodos. Detalhes em docs/banco-de-dados.md.
"""

from __future__ import annotations

from collections.abc import Collection, Sequence
from datetime import date, datetime
from typing import Protocol

from circuitcrash.domain.admin import AcaoAdmin
from circuitcrash.domain.campeonato import Campeonato, Inscricao, PartidaDoCampeonato, Premio
from circuitcrash.domain.modelos import Avatar, Conquista, Jogador, Missao, ResultadoPartida, ResumoPartida


class Repositorio(Protocol):
    # Jogadores
    def obter_jogador(self, jogador_id: str) -> Jogador | None: ...

    def listar_jogadores(self) -> list[Jogador]: ...

    def salvar_jogador(self, jogador: Jogador) -> None: ...

    def ranking(self, limite: int = 10) -> list[Jogador]:
        """Jogadores fora do período provisório, do maior rating para o menor."""
        ...

    # Avatares e inventário
    def listar_avatares(self) -> list[Avatar]: ...

    def obter_avatar(self, avatar_id: str) -> Avatar | None: ...

    def inventario(self, jogador_id: str) -> set[str]:
        """Ids dos avatares que o jogador possui."""
        ...

    def adicionar_ao_inventario(self, jogador_id: str, avatar_id: str) -> None: ...

    # Histórico e progresso
    def partidas_recentes(self, jogador_id: str, limite: int = 5) -> list[ResumoPartida]: ...

    def missoes_do_dia(self, jogador_id: str) -> list[Missao]: ...

    def conquistas(self, jogador_id: str) -> list[Conquista]: ...

    # Partidas terminadas (spec 006)
    def fagulhas_ganhas_hoje(self, jogador_id: str) -> int:
        """Soma das Fagulhas ganhas em partidas que terminaram hoje (para o limite diário)."""
        ...

    def registrar_partida(self, jogador_id: str, resultado: ResultadoPartida) -> None:
        """Grava a partida e aplica o resultado ao jogador, tudo ou nada.

        Fagulhas, rating, partidas, vitórias e objetivos capturados são somados ao
        valor guardado. Levanta ValueError se o jogador não existe.
        """
        ...

    # Conta Google (spec 008)
    def obter_jogador_por_google(self, google_sub: str) -> Jogador | None: ...

    def obter_jogador_por_email(self, email: str) -> Jogador | None:
        """Sem diferenciar maiúsculas."""
        ...

    def criar_jogador_google(self, jogador: Jogador, google_sub: str) -> None:
        """Insere o jogador, no fim da lista, já ligado à conta Google."""
        ...

    def vincular_google(self, jogador_id: str, google_sub: str) -> bool:
        """Liga a conta a um jogador que ainda não tem conta (ou já tem esta).

        Devolve False se o jogador não existe ou já está ligado a outra conta.
        """
        ...

    # Painel de administração (spec 015)
    def ajustar_fagulhas(self, admin: str, jogador_id: str, valor: int, quando: datetime) -> int:
        """Soma valor (pode ser negativo) ao saldo e registra a ação, tudo ou nada.

        Devolve o novo saldo. Levanta ValueError se o saldo ficaria negativo e
        KeyError se o jogador não existe; nos dois casos nada é gravado.
        """
        ...

    def acoes_admin(self) -> list[AcaoAdmin]:
        """Ajustes de saldo feitos pelo administrador, do mais recente para o mais antigo."""
        ...

    def total_partidas(self) -> int:
        """Quantas partidas foram gravadas no jogo (não a soma de Jogador.partidas)."""
        ...

    # Campeonatos (spec 016). As regras (prazo, vagas, classificação, prêmios) ficam em domain/campeonato.py.
    def criar_campeonato(self, campeonato: Campeonato) -> Campeonato:
        """Grava o campeonato e devolve uma cópia com o id."""
        ...

    def listar_campeonatos(self) -> list[Campeonato]:
        """Na ordem em que foram criados."""
        ...

    def obter_campeonato(self, campeonato_id: int) -> Campeonato | None: ...

    def inscrever(self, campeonato_id: int, jogador_id: str, quando: datetime) -> None:
        """KeyError se o campeonato ou o jogador não existe; ValueError se já está inscrito."""
        ...

    def inscricoes(self, campeonato_id: int) -> list[Inscricao]:
        """Da inscrição mais antiga para a mais nova."""
        ...

    def partidas_no_periodo(self, jogadores: Collection[str], inicio: date, fim: date) -> list[PartidaDoCampeonato]:
        """Partidas gravadas desses jogadores, terminadas de 00:00 do início a 23:59 do fim, pela hora de término."""
        ...

    def encerrar_campeonato(self, campeonato_id: int, premios: Sequence[Premio]) -> bool:
        """Marca como encerrado e paga os prêmios, tudo ou nada.

        As Fagulhas entram direto no saldo (fora do limite diário) e a Coroa vai para o
        inventário, sem duplicar. Devolve False, sem pagar, se já estava encerrado.
        KeyError se o campeonato ou algum jogador dos prêmios não existe.
        """
        ...
