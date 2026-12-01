"""Persist online configuration and task policy snapshots."""

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects.postgresql import JSONB

revision = "20261202_0003"
down_revision = "20261201_0002"
branch_labels = None
depends_on = None


def upgrade():
    op.add_column("users", sa.Column("is_config_admin", sa.Boolean(), nullable=False, server_default=sa.false()))
    op.create_table(
        "system_configuration",
        sa.Column("id", sa.Integer(), primary_key=True, autoincrement=False),
        sa.Column("revision", sa.Integer(), nullable=False),
        sa.Column("overrides", JSONB(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True)),
        sa.Column("updated_by", sa.String(64)),
        sa.CheckConstraint("id = 1", name="ck_system_configuration_singleton"),
    )
    op.execute("INSERT INTO system_configuration (id, revision, overrides) VALUES (1, 0, '{}')")
    op.add_column("license_tasks", sa.Column("ocr_timeout_seconds", sa.Integer()))
    op.add_column(
        "license_tasks",
        sa.Column("require_rejection_reason", sa.Boolean(), nullable=False, server_default=sa.false()),
    )


def downgrade():
    op.drop_column("license_tasks", "require_rejection_reason")
    op.drop_column("license_tasks", "ocr_timeout_seconds")
    op.drop_table("system_configuration")
    op.drop_column("users", "is_config_admin")
