"""add priority to tasks

Revision ID: 0002
Revises: 0001
Create Date: 2026-12-08

Geriye dönük uyumlu: sütun varsayılan değerle (server_default) eklenir.
- Mevcut satırlar otomatik olarak "medium" alır.
- server_default kalıcıdır: priority'yi bilmeyen eski kod (ör. rollback sonrası)
  INSERT yaptığında da "medium" yazılır.
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0002"
down_revision: str | None = "0001"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.add_column(
        "tasks",
        sa.Column("priority", sa.String(length=10), nullable=False, server_default="medium"),
    )
    op.create_check_constraint(
        "ck_tasks_priority", "tasks", "priority IN ('low', 'medium', 'high')"
    )


def downgrade() -> None:
    op.drop_constraint("ck_tasks_priority", "tasks", type_="check")
    op.drop_column("tasks", "priority")
