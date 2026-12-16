"""add knowledge documents, message sources, and feedback

Revision ID: c94d23b18f6a
Revises: 3c51a7d2e8f4
Create Date: 2026-12-14

"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import context, op

revision: str = "c94d23b18f6a"
down_revision: str | Sequence[str] | None = "3c51a7d2e8f4"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    if context.is_offline_mode():
        existing_columns: set[str] = set()
        existing_tables: set[str] = set()
    else:
        inspector = sa.inspect(op.get_bind())
        existing_columns = {
            column["name"] for column in inspector.get_columns("messages")
        }
        existing_tables = set(inspector.get_table_names())

    if "sources" not in existing_columns:
        op.add_column(
            "messages",
            sa.Column(
                "sources",
                sa.JSON(),
                server_default=sa.text("'[]'::json"),
                nullable=False,
            ),
        )
    if "knowledge_documents" not in existing_tables:
        op.create_table(
            "knowledge_documents",
            sa.Column("id", sa.Uuid(), nullable=False),
            sa.Column("filename", sa.String(length=255), nullable=False),
            sa.Column("content_type", sa.String(length=255), nullable=True),
            sa.Column("size_bytes", sa.BigInteger(), nullable=False),
            sa.Column("checksum", sa.String(length=64), nullable=False),
            sa.Column("storage_key", sa.String(length=100), nullable=False),
            sa.Column("chunk_count", sa.Integer(), nullable=False),
            sa.Column(
                "created_at",
                sa.DateTime(timezone=True),
                server_default=sa.text("clock_timestamp()"),
                nullable=False,
            ),
            sa.PrimaryKeyConstraint("id"),
            sa.UniqueConstraint("storage_key"),
        )
    if "message_feedback" not in existing_tables:
        op.create_table(
            "message_feedback",
            sa.Column("id", sa.Uuid(), nullable=False),
            sa.Column("message_id", sa.Uuid(), nullable=False),
            sa.Column("useful", sa.Boolean(), nullable=False),
            sa.Column("comment", sa.String(length=2000), nullable=True),
            sa.Column(
                "created_at",
                sa.DateTime(timezone=True),
                server_default=sa.text("clock_timestamp()"),
                nullable=False,
            ),
            sa.ForeignKeyConstraint(
                ["message_id"],
                ["messages.id"],
                ondelete="CASCADE",
            ),
            sa.PrimaryKeyConstraint("id"),
            sa.UniqueConstraint("message_id"),
        )


def downgrade() -> None:
    op.drop_table("message_feedback")
    op.drop_table("knowledge_documents")
    op.drop_column("messages", "sources")
