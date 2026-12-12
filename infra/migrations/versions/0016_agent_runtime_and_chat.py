from __future__ import annotations

import sqlalchemy as sa
from alembic import op

from agentqa.platform.storage.tables import P39_TABLES, ensure_p39_schema

revision = "0016_agent_runtime_and_chat"
down_revision = "0015_provider_connections"
branch_labels = None
depends_on = None


def upgrade() -> None:
    ensure_p39_schema(op.get_bind())


def downgrade() -> None:
    connection = op.get_bind()
    for table_name in reversed(P39_TABLES):
        connection.execute(sa.text(f"DROP TABLE IF EXISTS {table_name} CASCADE"))
