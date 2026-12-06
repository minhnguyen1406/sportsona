"""driver_entries.team_color — the team's colour for that season

Revision ID: f2a3b4c5d6e7
Revises: e1f2a3b4c5d6
Create Date: 2026-12-06
"""
from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

revision: str = "f2a3b4c5d6e7"
down_revision: Union[str, Sequence[str], None] = "e1f2a3b4c5d6"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column("driver_entries", sa.Column("team_color", sa.String(length=7), nullable=True), schema="f1")


def downgrade() -> None:
    op.drop_column("driver_entries", "team_color", schema="f1")
