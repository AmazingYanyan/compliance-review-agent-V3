"""Record the queue job and enqueue time for each license OCR attempt."""

from alembic import op
import sqlalchemy as sa

revision = "20261202_0004"
down_revision = "20261202_0003"
branch_labels = None
depends_on = None


def upgrade():
    op.add_column("license_tasks", sa.Column("queued_at", sa.DateTime(timezone=True)))
    op.add_column("license_tasks", sa.Column("queue_job_id", sa.BigInteger()))
    op.execute("UPDATE license_tasks SET queued_at = created_at")
    op.execute("""
        DO $$
        BEGIN
            IF to_regclass('public.procrastinate_jobs') IS NOT NULL
               AND to_regclass('public.procrastinate_events') IS NOT NULL THEN
                WITH latest_jobs AS (
                    SELECT DISTINCT ON (task.id) task.id AS task_id, job.id AS job_id
                    FROM license_tasks AS task
                    JOIN procrastinate_jobs AS job ON job.task_name = 'recognize_business_license'
                      AND job.args->>'task_id' = task.id::text
                      AND job.args->>'attempt' = task.attempt::text
                    WHERE task.status IN ('queued', 'processing')
                    ORDER BY task.id, job.id DESC
                )
                UPDATE license_tasks AS task
                SET queue_job_id = latest.job_id,
                    queued_at = COALESCE(
                        (SELECT event.at FROM procrastinate_events AS event
                         WHERE event.job_id = latest.job_id AND event.type = 'deferred'
                         ORDER BY event.id DESC LIMIT 1),
                        task.created_at
                    )
                FROM latest_jobs AS latest
                WHERE task.id = latest.task_id;
            END IF;
        END
        $$;
    """)
    op.alter_column("license_tasks", "queued_at", nullable=False, server_default=sa.func.now())


def downgrade():
    op.drop_column("license_tasks", "queue_job_id")
    op.drop_column("license_tasks", "queued_at")
