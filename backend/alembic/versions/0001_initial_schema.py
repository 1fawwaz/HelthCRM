"""initial schema

Revision ID: 0001
Revises:
Create Date: 2026-01-01 00:00:00

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

revision: str = "0001"
down_revision: Union[str, None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.execute("CREATE EXTENSION IF NOT EXISTS \"uuid-ossp\"")

    # Enum type objects used for explicit, idempotent creation below.
    interaction_type_enum = postgresql.ENUM(
        "in_person", "virtual", "phone_call", "conference", "email",
        name="interaction_type_enum",
    )
    sentiment_enum = postgresql.ENUM(
        "positive", "neutral", "negative", name="sentiment_enum"
    )
    followup_status_enum = postgresql.ENUM(
        "pending", "completed", "cancelled", name="followup_status_enum"
    )

    bind = op.get_bind()
    interaction_type_enum.create(bind, checkfirst=True)
    sentiment_enum.create(bind, checkfirst=True)
    followup_status_enum.create(bind, checkfirst=True)

    # Column-level references to the same types, with create_type=False so
    # create_table does NOT emit a second CREATE TYPE for them.
    interaction_type_col = postgresql.ENUM(
        "in_person", "virtual", "phone_call", "conference", "email",
        name="interaction_type_enum", create_type=False,
    )
    sentiment_col = postgresql.ENUM(
        "positive", "neutral", "negative", name="sentiment_enum", create_type=False
    )
    followup_status_col = postgresql.ENUM(
        "pending", "completed", "cancelled",
        name="followup_status_enum", create_type=False,
    )

    op.create_table(
        "hcps",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("name", sa.String(255), nullable=False),
        sa.Column("specialty", sa.String(255), nullable=True),
        sa.Column("hospital", sa.String(255), nullable=True),
        sa.Column("city", sa.String(255), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
    )
    op.create_index("ix_hcps_name", "hcps", ["name"])

    op.create_table(
        "interactions",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column(
            "hcp_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("hcps.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("interaction_type", interaction_type_col, nullable=False,
                   server_default="in_person"),
        sa.Column("meeting_date", sa.Date, nullable=False),
        sa.Column("duration_minutes", sa.Integer, nullable=True),
        sa.Column("products", postgresql.ARRAY(sa.String), nullable=True),
        sa.Column("samples_shared", postgresql.ARRAY(sa.String), nullable=True),
        sa.Column("brochures_shared", postgresql.ARRAY(sa.String), nullable=True),
        sa.Column("competitor_mentioned", sa.String(255), nullable=True),
        sa.Column("sentiment", sentiment_col, nullable=True),
        sa.Column("summary", sa.Text, nullable=True),
        sa.Column("notes", sa.Text, nullable=True),
        sa.Column("followup_date", sa.Date, nullable=True),
        sa.Column("ai_confidence", sa.Float, nullable=True),
        sa.Column("source", sa.String(20), nullable=False, server_default="manual"),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
    )
    op.create_index("ix_interactions_hcp_id", "interactions", ["hcp_id"])
    op.create_index("ix_interactions_meeting_date", "interactions", ["meeting_date"])

    op.create_table(
        "followups",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column(
            "interaction_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("interactions.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("date", sa.Date, nullable=False),
        sa.Column("status", followup_status_col, nullable=False, server_default="pending"),
        sa.Column("notes", sa.Text, nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
    )
    op.create_index("ix_followups_interaction_id", "followups", ["interaction_id"])
    op.create_index("ix_followups_date", "followups", ["date"])

    op.create_table(
        "audit_logs",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column(
            "interaction_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("interactions.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("field_name", sa.String(100), nullable=False),
        sa.Column("old_value", sa.Text, nullable=True),
        sa.Column("new_value", sa.Text, nullable=True),
        sa.Column("changed_by", sa.String(20), nullable=False, server_default="user"),
        sa.Column("change_reason", sa.Text, nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
    )
    op.create_index("ix_audit_logs_interaction_id", "audit_logs", ["interaction_id"])

    op.create_table(
        "chat_messages",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("session_id", sa.String(100), nullable=False),
        sa.Column("role", sa.String(20), nullable=False),
        sa.Column("content", sa.Text, nullable=False),
        sa.Column("tool_name", sa.String(100), nullable=True),
        sa.Column("extra_data", postgresql.JSONB, nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
    )
    op.create_index("ix_chat_messages_session_id", "chat_messages", ["session_id"])


def downgrade() -> None:
    op.drop_table("chat_messages")
    op.drop_table("audit_logs")
    op.drop_table("followups")
    op.drop_table("interactions")
    op.drop_table("hcps")

    bind = op.get_bind()
    postgresql.ENUM(name="followup_status_enum").drop(bind, checkfirst=True)
    postgresql.ENUM(name="sentiment_enum").drop(bind, checkfirst=True)
    postgresql.ENUM(name="interaction_type_enum").drop(bind, checkfirst=True)
