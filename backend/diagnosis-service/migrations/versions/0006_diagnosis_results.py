"""Store one final result per diagnosis and reject result updates."""

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

revision = "0006_diagnosis_results"
down_revision = "0005_benchmark_runs"
branch_labels = None
depends_on = None


def upgrade():
    op.create_table(
        "diagnosis_results",
        sa.Column("diagnosis_id", sa.Uuid(), nullable=False),
        sa.Column("spec_hash", sa.String(71), nullable=False),
        sa.Column("payload", postgresql.JSONB(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("clock_timestamp()")),
        sa.PrimaryKeyConstraint("diagnosis_id"),
        sa.ForeignKeyConstraint(["diagnosis_id"], ["diagnoses.id"], name="fk_results_diagnosis", ondelete="RESTRICT"),
        sa.ForeignKeyConstraint(["diagnosis_id"], ["locked_specs.diagnosis_id"], name="fk_results_locked_spec", ondelete="RESTRICT"),
        sa.CheckConstraint("spec_hash ~ '^sha256:[0-9a-f]{64}$'", name="ck_results_hash_format"),
        sa.CheckConstraint("jsonb_typeof(payload) = 'object'", name="ck_results_payload_object"),
        sa.CheckConstraint("payload ? 'specHash' AND payload->>'specHash' = spec_hash", name="ck_results_payload_hash"),
    )
    op.execute("""
        CREATE FUNCTION diagnosis_reject_result_update() RETURNS trigger LANGUAGE plpgsql AS $$
        BEGIN
            RAISE EXCEPTION 'Final result is immutable; create a new diagnosis for another experiment'
                USING ERRCODE = '23514';
        END;
        $$
    """)
    op.execute("""
        CREATE TRIGGER diagnosis_results_no_update BEFORE UPDATE ON diagnosis_results
        FOR EACH ROW EXECUTE FUNCTION diagnosis_reject_result_update()
    """)


def downgrade():
    op.drop_table("diagnosis_results")
    op.execute("DROP FUNCTION diagnosis_reject_result_update()")
