"""Persist single-page business license tasks and field decisions."""

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

revision = "20261201_0002"
down_revision = "20260101_0001"
branch_labels = None
depends_on = None


def upgrade():
    op.create_table(
        "license_tasks",
        sa.Column("id", sa.Uuid(), primary_key=True),
        sa.Column("owner_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
        sa.Column("subject", sa.String(20), nullable=False),
        sa.Column("business", sa.String(30), nullable=False),
        sa.Column("source_png", sa.LargeBinary(), nullable=False),
        sa.Column("source_sha256", sa.String(64), nullable=False),
        sa.Column("status", sa.String(16), nullable=False),
        sa.Column("attempt", sa.Integer(), nullable=False, server_default="1"),
        sa.Column("revision", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("started_at", sa.DateTime(timezone=True)),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.Column("completed_at", sa.DateTime(timezone=True)),
        sa.Column("provider_job_id", sa.Text()),
        sa.Column("error_message", sa.Text()),
        sa.Column("ocr_raw", sa.Text()),
        sa.Column("ocr_values", postgresql.JSONB(), nullable=False, server_default=sa.text("'{}'::jsonb")),
        sa.Column("decisions", postgresql.JSONB(), nullable=False, server_default=sa.text("'{}'::jsonb")),
        sa.Column("company_name", sa.Text()),
        sa.Column("credit_code", sa.String(18)),
        sa.Column("entity_type", sa.Text()),
        sa.Column("representative", sa.Text()),
        sa.Column("address", sa.Text()),
        sa.Column("established_on", sa.Date()),
    )
    op.create_index("ix_license_tasks_owner_id", "license_tasks", ["owner_id"])
    op.create_table(
        "license_review_events",
        sa.Column("task_id", sa.Uuid(), sa.ForeignKey("license_tasks.id", ondelete="CASCADE"), primary_key=True),
        sa.Column("revision", sa.Integer(), primary_key=True),
        sa.Column("reviewer_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
        sa.Column("field", sa.String(24), nullable=False),
        sa.Column("decision", postgresql.JSONB(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
    )


def downgrade():
    op.drop_table("license_review_events")
    op.drop_table("license_tasks")
