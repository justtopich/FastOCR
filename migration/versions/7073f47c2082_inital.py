"""inital

Revision ID: 7073f47c2082
Revises:
Create Date: 2025-10-20 15:55:49.545866

"""

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op
from fastocr_server.models.status_code import StatusCodeEnum

# revision identifiers, used by Alembic.
revision: str = "7073f47c2082"
down_revision: Union[str, Sequence[str], None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    op.create_table(
        "status_code",
        sa.Column("id", sa.SMALLINT(), nullable=False),
        sa.Column("code", sa.VARCHAR(length=10), nullable=False),
        sa.PrimaryKeyConstraint("id"),
        schema="fastocr",
    )

    rows = ','.join(str((code.value, code.name)) for code in StatusCodeEnum)
    op.execute(
        'INSERT INTO fastocr.status_code (id, code) VALUES ' + rows
    )

    op.create_table(
        "task",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("lang", sa.String(length=5), nullable=False),
        sa.Column("file_in", sa.String(length=255), nullable=False),
        sa.Column("out_path", sa.String(length=255), nullable=False),
        sa.Column("out_format", sa.String(length=5), nullable=False),
        sa.Column("save_in", sa.Boolean(), nullable=False, server_default="False"),
        sa.Column("save_out", sa.Boolean(), nullable=False, server_default="False"),
        sa.PrimaryKeyConstraint("id"),
        schema="fastocr",
    )
    op.create_table(
        "task_status",
        sa.Column("task_id", sa.Integer(), nullable=False),
        sa.Column("status_id", sa.SMALLINT(), nullable=False),
        sa.Column("start_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("end_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("now()")),
        sa.ForeignKeyConstraint(
            ["status_id"],
            ["fastocr.status_code.id"],
        ),
        sa.ForeignKeyConstraint(["task_id"], ["fastocr.task.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("task_id"),
        schema="fastocr",
    )
    op.create_table(
        "task_token",
        sa.Column("task_id", sa.Integer(), nullable=False),
        sa.Column("token", sa.UUID(), nullable=False),
        sa.ForeignKeyConstraint(["task_id"], ["fastocr.task.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("task_id"),
        schema="fastocr",
    )
    op.create_index(
        op.f("ix_fastocr_task_token_token"),
        "task_token",
        ["token"],
        unique=False,
        schema="fastocr",
    )


def downgrade() -> None:
    """Downgrade schema."""
    op.drop_index(
        op.f("ix_fastocr_task_token_token"),
        table_name="task_token",
        schema="fastocr",
    )
    op.drop_table("task_token", schema="fastocr")
    op.drop_table("task_status", schema="fastocr")
    op.drop_table("task", schema="fastocr")
    op.drop_table("status_code", schema="fastocr")
