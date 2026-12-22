"""Read-only role for LLM-written SQL, limited to the f1 schema

Revision ID: a3b4c5d6e7f8
Revises: f2a3b4c5d6e7
"""
from typing import Sequence, Union

from alembic import op


revision: str = "a3b4c5d6e7f8"
down_revision: Union[str, Sequence[str], None] = "f2a3b4c5d6e7"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # Roles belong to the whole server, not one database, so it may exist.
    op.execute("""
        DO $$ BEGIN
            IF NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'sportsona_reader') THEN
                CREATE ROLE sportsona_reader NOLOGIN;
            END IF;
        END $$
    """)
    # The app's own user must be a member to switch to it.
    op.execute("GRANT sportsona_reader TO CURRENT_USER")
    op.execute("GRANT USAGE ON SCHEMA f1 TO sportsona_reader")
    op.execute("GRANT SELECT ON ALL TABLES IN SCHEMA f1 TO sportsona_reader")
    # Cover tables that later migrations add.
    op.execute("ALTER DEFAULT PRIVILEGES IN SCHEMA f1 GRANT SELECT ON TABLES TO sportsona_reader")


def downgrade() -> None:
    # The role itself stays: another database on the server may use it.
    op.execute("ALTER DEFAULT PRIVILEGES IN SCHEMA f1 REVOKE SELECT ON TABLES FROM sportsona_reader")
    op.execute("REVOKE SELECT ON ALL TABLES IN SCHEMA f1 FROM sportsona_reader")
    op.execute("REVOKE USAGE ON SCHEMA f1 FROM sportsona_reader")
