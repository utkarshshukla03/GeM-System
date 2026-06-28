"""initial schema

Revision ID: 0001
Revises:
Create Date: 2026-06-25
"""
from alembic import op
import sqlalchemy as sa

revision = "0001"
down_revision = None
branch_labels = None
depends_on = None


tender_status = sa.Enum("NEW", "OPEN", "UPDATED", "CLOSED", name="tenderstatus")
change_type = sa.Enum(
    "TITLE", "DESCRIPTION", "CATEGORY", "CORRIGENDUM",
    "DEADLINE_EXTENSION", "VALUE_CHANGE", name="changetype",
)
notification_type = sa.Enum(
    "NEW_TENDER", "UPDATE", "CORRIGENDUM", "DEADLINE_EXTENSION",
    "VALUE_CHANGE", "WEEKLY_REPORT", name="notificationtype",
)


def upgrade() -> None:
    op.create_table(
        "tenders",
        sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column("gem_tender_id", sa.String(length=128), nullable=False),
        sa.Column("title", sa.String(length=1024), nullable=False),
        sa.Column("department", sa.String(length=512), nullable=True),
        sa.Column("category", sa.String(length=256), nullable=True),
        sa.Column("description", sa.Text(), nullable=True),
        sa.Column("estimated_value", sa.Float(), nullable=True),
        sa.Column("publication_date", sa.DateTime(), nullable=True),
        sa.Column("closing_date", sa.DateTime(), nullable=True),
        sa.Column("location", sa.String(length=256), nullable=True),
        sa.Column("url", sa.String(length=1024), nullable=True),
        sa.Column("status", tender_status, nullable=False),
        sa.Column("match_score", sa.Float(), nullable=False),
        sa.Column("matched_keywords", sa.Text(), nullable=True),
        sa.Column("classification", sa.String(length=64), nullable=True),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.Column("updated_at", sa.DateTime(), nullable=False),
    )
    op.create_index("ix_tenders_gem_tender_id", "tenders", ["gem_tender_id"], unique=True)

    op.create_table(
        "tender_changes",
        sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column("tender_id", sa.Integer(), sa.ForeignKey("tenders.id", ondelete="CASCADE"), nullable=False),
        sa.Column("change_type", change_type, nullable=False),
        sa.Column("old_value", sa.Text(), nullable=True),
        sa.Column("new_value", sa.Text(), nullable=True),
        sa.Column("detected_at", sa.DateTime(), nullable=False),
    )
    op.create_index("ix_tender_changes_tender_id", "tender_changes", ["tender_id"])

    op.create_table(
        "notifications",
        sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column("tender_id", sa.Integer(), sa.ForeignKey("tenders.id", ondelete="CASCADE"), nullable=True),
        sa.Column("notification_type", notification_type, nullable=False),
        sa.Column("dedupe_key", sa.String(length=128), nullable=False, server_default=""),
        sa.Column("sent_at", sa.DateTime(), nullable=False),
        sa.UniqueConstraint("tender_id", "notification_type", "dedupe_key", name="uq_notification"),
    )
    op.create_index("ix_notifications_tender_id", "notifications", ["tender_id"])


def downgrade() -> None:
    op.drop_table("notifications")
    op.drop_table("tender_changes")
    op.drop_index("ix_tenders_gem_tender_id", table_name="tenders")
    op.drop_table("tenders")
