"""Create diagnosis and job storage; engine artifacts follow in later revisions."""

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql


revision = "0001_diagnosis_and_jobs"
down_revision = None
branch_labels = None
depends_on = None


def upgrade():
    op.create_table(
        "diagnoses",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("project_id", sa.Uuid(), nullable=False),
        sa.Column("owner_id", sa.Uuid(), nullable=False),
        sa.Column("status", sa.String(20), server_default="SPEC_DRAFT", nullable=False),
        sa.Column("request_payload", postgresql.JSONB(), nullable=False),
        sa.Column("analysis_context", postgresql.JSONB(none_as_null=True)),
        sa.Column("draft_spec_payload", postgresql.JSONB(none_as_null=True)),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("clock_timestamp()"), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("clock_timestamp()"), nullable=False),
        sa.Column("completed_at", sa.DateTime(timezone=True)),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("id", "project_id", name="uq_diagnoses_id_project"),
        sa.CheckConstraint("status IN ('SPEC_DRAFT','SPEC_LOCKED','RUNNING','COMPLETED','FAILED')", name="ck_diagnoses_status"),
        sa.CheckConstraint("(status = 'COMPLETED') = (completed_at IS NOT NULL)", name="ck_diagnoses_completion"),
        sa.CheckConstraint("jsonb_typeof(request_payload) = 'object'", name="ck_diagnoses_request_object"),
        sa.CheckConstraint("jsonb_typeof(analysis_context) = 'object'", name="ck_diagnoses_context_object"),
        sa.CheckConstraint("jsonb_typeof(draft_spec_payload) = 'object'", name="ck_diagnoses_draft_object"),
    )
    op.create_index("ix_diagnoses_owner_project_created", "diagnoses", ["owner_id", "project_id", "created_at"])
    op.execute("""
        CREATE FUNCTION diagnosis_touch_updated_at() RETURNS trigger LANGUAGE plpgsql AS $$
        BEGIN
            NEW.updated_at = clock_timestamp();
            RETURN NEW;
        END;
        $$
    """)
    op.execute("""
        CREATE TRIGGER diagnoses_updated_at BEFORE UPDATE ON diagnoses
        FOR EACH ROW EXECUTE FUNCTION diagnosis_touch_updated_at()
    """)
    op.create_table(
        "diagnosis_jobs",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("diagnosis_id", sa.Uuid(), nullable=False),
        sa.Column("project_id", sa.Uuid(), nullable=False),
        sa.Column("status", sa.String(20), server_default="QUEUED", nullable=False),
        sa.Column("attempt_count", sa.Integer(), server_default="0", nullable=False),
        sa.Column("retry_limit", sa.Integer(), nullable=False),
        sa.Column("error_code", sa.String(100)),
        sa.Column("error_message", sa.Text()),
        sa.Column("queued_at", sa.DateTime(timezone=True), server_default=sa.text("clock_timestamp()"), nullable=False),
        sa.Column("started_at", sa.DateTime(timezone=True)),
        sa.Column("completed_at", sa.DateTime(timezone=True)),
        sa.Column("next_retry_at", sa.DateTime(timezone=True)),
        sa.PrimaryKeyConstraint("id"),
        sa.ForeignKeyConstraint(["diagnosis_id", "project_id"], ["diagnoses.id", "diagnoses.project_id"], name="fk_jobs_diagnosis_project", ondelete="RESTRICT"),
        sa.CheckConstraint("status IN ('QUEUED','RUNNING','RETRYING','COMPLETED','FAILED')", name="ck_jobs_status"),
        sa.CheckConstraint("attempt_count >= 0 AND retry_limit >= 0", name="ck_jobs_nonnegative_counts"),
        sa.CheckConstraint("attempt_count::bigint <= retry_limit::bigint + 1", name="ck_jobs_attempt_budget"),
        sa.CheckConstraint("(status IN ('COMPLETED','FAILED')) = (completed_at IS NOT NULL)", name="ck_jobs_completion"),
        sa.CheckConstraint("(status = 'RETRYING') = (next_retry_at IS NOT NULL)", name="ck_jobs_retry_time"),
    )
    op.create_index("uq_jobs_one_active_per_diagnosis", "diagnosis_jobs", ["diagnosis_id"], unique=True,
                    postgresql_where=sa.text("status IN ('QUEUED','RUNNING','RETRYING')"))
    op.create_index("ix_jobs_status_next_retry", "diagnosis_jobs", ["status", "next_retry_at"])
    op.create_index("ix_jobs_diagnosis_id", "diagnosis_jobs", ["diagnosis_id"])


def downgrade():
    op.drop_table("diagnosis_jobs")
    op.drop_table("diagnoses")
    op.execute("DROP FUNCTION diagnosis_touch_updated_at()")
