from __future__ import annotations

import sqlalchemy as sa
from alembic import op

from agentqa.platform.storage.tables import P35_TABLES, ensure_p35_schema

revision = "0015_provider_connections"
down_revision = "0014_experiments"
branch_labels = None
depends_on = None


def upgrade() -> None:
    ensure_p35_schema(op.get_bind())


def downgrade() -> None:
    connection = op.get_bind()
    for table_name in reversed(P35_TABLES):
        connection.execute(sa.text(f"DROP TABLE IF EXISTS {table_name} CASCADE"))
