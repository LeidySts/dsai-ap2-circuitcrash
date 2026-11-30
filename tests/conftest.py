from collections.abc import Iterator
from datetime import date, datetime, time
from pathlib import Path

import pytest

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
    if request.param == "memoria":
        yield RepositorioMemoria()
        return
    sql = criar_repo_sql(tmp_path)
    yield sql
    sql.fechar()
