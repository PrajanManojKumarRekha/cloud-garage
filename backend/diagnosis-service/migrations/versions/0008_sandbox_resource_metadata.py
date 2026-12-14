"""Add ownership and activity tracking to sandbox executions."""

from alembic import op
import sqlalchemy as sa

revision = "0008_sandbox_resource_metadata"
down_revision = "0007_sandbox_executions"
branch_labels = None
depends_on = None


def upgrade():
    # Add worker_id: identifies which worker created this execution
    op.add_column(
        "sandbox_executions",
        sa.Column("worker_id", sa.String(255), nullable=True),
    )

    # Add last_activity_at: tracks when the harness last reported results
    # Defaults to created_at so existing executions have a sensible value
    op.add_column(
        "sandbox_executions",
        sa.Column(
            "last_activity_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.text("clock_timestamp()"),
        ),
    )


def downgrade():
    op.drop_column("sandbox_executions", "last_activity_at")
    op.drop_column("sandbox_executions", "worker_id")
