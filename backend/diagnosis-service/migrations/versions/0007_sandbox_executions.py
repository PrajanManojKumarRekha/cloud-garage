"""Track sandbox executions (one per variant run) and accept runs measured in a sandbox."""

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

revision = "0007_sandbox_executions"
down_revision = "0006_diagnosis_results"
branch_labels = None
depends_on = None


def upgrade():
    op.drop_constraint("ck_benchmark_runs_source", "benchmark_runs", type_="check")
    op.create_check_constraint("ck_benchmark_runs_source", "benchmark_runs", "source IN ('simulated','sandbox')")

    op.create_table(
        "sandbox_executions",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("diagnosis_id", sa.Uuid(), nullable=False),
        sa.Column("variant_id", sa.String(20), nullable=False),
        sa.Column("status", sa.String(20), nullable=False, server_default="PENDING"),
        sa.Column("token_sha256", postgresql.BYTEA(), nullable=False),
        sa.Column("results", postgresql.JSONB(), nullable=True),
        sa.Column("error", sa.Text(), nullable=True),
        sa.Column("deadline_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("clock_timestamp()")),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("clock_timestamp()")),
        sa.PrimaryKeyConstraint("id"),
        sa.ForeignKeyConstraint(["diagnosis_id"], ["diagnoses.id"], name="fk_sandbox_executions_diagnosis",
                                ondelete="RESTRICT"),
        sa.CheckConstraint("variant_id IN ('baseline','sandboxA','sandboxB','solo')",
                           name="ck_sandbox_executions_variant"),
        sa.CheckConstraint("status IN ('PENDING','REPORTED','FAILED','TIMED_OUT')", name="ck_sandbox_executions_status"),
        sa.CheckConstraint("octet_length(token_sha256) = 32", name="ck_sandbox_executions_token"),
        sa.CheckConstraint(
            "CASE status WHEN 'PENDING' THEN results IS NULL AND error IS NULL "
            "WHEN 'REPORTED' THEN COALESCE(jsonb_typeof(results) = 'array', FALSE) AND error IS NULL "
            "ELSE results IS NULL AND error IS NOT NULL AND length(error) BETWEEN 1 AND 2000 END",
            name="ck_sandbox_executions_outcome",
        ),
    )
    op.create_index("ix_sandbox_executions_diagnosis", "sandbox_executions", ["diagnosis_id", "created_at"])


def downgrade():
    op.drop_index("ix_sandbox_executions_diagnosis", table_name="sandbox_executions")
    op.drop_table("sandbox_executions")
    op.drop_constraint("ck_benchmark_runs_source", "benchmark_runs", type_="check")
    op.create_check_constraint("ck_benchmark_runs_source", "benchmark_runs", "source = 'simulated'")
