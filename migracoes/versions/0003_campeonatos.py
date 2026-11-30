"""Tabelas campeonatos e inscricoes_campeonato (spec 016).

Revisao: 0003
Anterior: 0002
Criada em: 29/11/2026
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0003"
down_revision: str | Sequence[str] | None = "0002"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "campeonatos",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("nome", sa.Text(), nullable=False),
        sa.Column("inicio", sa.Date(), nullable=False),
        sa.Column("fim", sa.Date(), nullable=False),
        sa.Column("partidas_que_contam", sa.Integer(), nullable=False),
        sa.Column("vagas", sa.Integer(), nullable=False),
        sa.Column("encerrado", sa.Boolean(), nullable=False),
        sa.CheckConstraint("vagas BETWEEN 2 AND 16", name=op.f("ck_campeonatos_vagas")),
        sa.CheckConstraint("partidas_que_contam BETWEEN 1 AND 10", name=op.f("ck_campeonatos_partidas_que_contam")),
        sa.CheckConstraint("fim >= inicio", name=op.f("ck_campeonatos_periodo")),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_campeonatos")),
    )
    op.create_table(
        "inscricoes_campeonato",
        sa.Column("campeonato_id", sa.Integer(), nullable=False),
        sa.Column("jogador_id", sa.String(length=40), nullable=False),
        sa.Column("quando", sa.DateTime(), nullable=False),
        sa.ForeignKeyConstraint(
            ["campeonato_id"],
            ["campeonatos.id"],
            name=op.f("fk_inscricoes_campeonato_campeonato_id_campeonatos"),
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["jogador_id"],
            ["jogadores.id"],
            name=op.f("fk_inscricoes_campeonato_jogador_id_jogadores"),
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("campeonato_id", "jogador_id", name=op.f("pk_inscricoes_campeonato")),
    )


def downgrade() -> None:
    op.drop_table("inscricoes_campeonato")
    op.drop_table("campeonatos")
