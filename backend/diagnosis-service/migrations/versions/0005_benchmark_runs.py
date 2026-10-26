"""Store original runs and measurements, with no scores or winner fields."""

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

revision = "0005_benchmark_runs"
down_revision = "0004_variants"
branch_labels = None
depends_on = None


def upgrade():
    op.create_table(
        "benchmark_runs",
        sa.Column("diagnosis_id", sa.Uuid(), nullable=False),
        sa.Column("variant_id", sa.String(20), nullable=False),
        sa.Column("run_number", sa.Integer(), nullable=False),
        sa.Column("seed", sa.Numeric(), nullable=False),
        sa.Column("source", sa.String(20), nullable=False),
        sa.Column("outcome", sa.String(10), nullable=False),
        sa.Column("error_message", sa.Text()),
        sa.Column("correctness", postgresql.JSONB(none_as_null=True)),
        sa.Column("started_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("finished_at", sa.DateTime(timezone=True), nullable=False),
        sa.PrimaryKeyConstraint("diagnosis_id", "variant_id", "run_number"),
        sa.ForeignKeyConstraint(["diagnosis_id", "variant_id"], ["variants.diagnosis_id", "variants.variant_id"], name="fk_benchmark_runs_variant", ondelete="RESTRICT"),
        sa.UniqueConstraint("diagnosis_id", "variant_id", "run_number", "outcome", name="uq_benchmark_runs_outcome"),
        sa.CheckConstraint("run_number BETWEEN 1 AND 5", name="ck_benchmark_runs_number"),
        sa.CheckConstraint("seed >= 0 AND seed = trunc(seed) AND seed < 'Infinity'::numeric", name="ck_benchmark_runs_seed"),
        sa.CheckConstraint("source = 'simulated'", name="ck_benchmark_runs_source"),
        sa.CheckConstraint("outcome IN ('ok','errored')", name="ck_benchmark_runs_outcome"),
        sa.CheckConstraint("finished_at >= started_at", name="ck_benchmark_runs_time_order"),
        sa.CheckConstraint(
            "CASE WHEN outcome = 'ok' THEN error_message IS NULL AND correctness IS NOT NULL AND "
            "CASE WHEN jsonb_typeof(correctness) = 'array' THEN jsonb_array_length(correctness) > 0 ELSE FALSE END "
            "ELSE correctness IS NULL AND error_message IS NOT NULL AND length(error_message) BETWEEN 1 AND 2000 END",
            name="ck_benchmark_runs_evidence",
        ),
    )
    op.create_table(
        "benchmark_metrics",
        sa.Column("diagnosis_id", sa.Uuid(), nullable=False),
        sa.Column("variant_id", sa.String(20), nullable=False),
        sa.Column("run_number", sa.Integer(), nullable=False),
        sa.Column("metric_name", sa.String(20), nullable=False),
        sa.Column("run_outcome", sa.String(10), nullable=False, server_default="ok"),
        sa.Column("value", sa.Numeric(), nullable=False),
        sa.PrimaryKeyConstraint("diagnosis_id", "variant_id", "run_number", "metric_name"),
        sa.ForeignKeyConstraint(
            ["diagnosis_id", "variant_id", "run_number", "run_outcome"],
            ["benchmark_runs.diagnosis_id", "benchmark_runs.variant_id", "benchmark_runs.run_number", "benchmark_runs.outcome"],
            name="fk_benchmark_metrics_ok_run", ondelete="RESTRICT",
        ),
        sa.CheckConstraint("run_outcome = 'ok'", name="ck_benchmark_metrics_ok_run"),
        sa.CheckConstraint("metric_name IN ('latencyP50','latencyP95','latencyP99','throughput','errorRate')", name="ck_benchmark_metrics_name"),
        sa.CheckConstraint("value >= 0 AND value < 'Infinity'::numeric", name="ck_benchmark_metrics_finite_value"),
        sa.CheckConstraint("metric_name <> 'errorRate' OR value <= 1", name="ck_benchmark_metrics_error_rate"),
    )


def downgrade():
    op.drop_table("benchmark_metrics")
    op.drop_table("benchmark_runs")
