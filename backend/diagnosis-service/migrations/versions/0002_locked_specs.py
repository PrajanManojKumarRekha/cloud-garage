"""Store one confirmed spec per diagnosis and reject updates after insertion."""

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql


revision = "0002_locked_specs"
down_revision = "0001_diagnosis_and_jobs"
branch_labels = None
depends_on = None


def upgrade():
    op.create_table(
        "locked_specs",
        sa.Column("diagnosis_id", sa.Uuid(), nullable=False),
        sa.Column("spec_payload", postgresql.JSONB(), nullable=False),
        sa.Column("spec_hash", sa.String(71), nullable=False),
        sa.Column("locked_at", sa.DateTime(timezone=True), nullable=False),
        sa.PrimaryKeyConstraint("diagnosis_id"),
        sa.ForeignKeyConstraint(
            ["diagnosis_id"], ["diagnoses.id"], name="fk_locked_specs_diagnosis", ondelete="RESTRICT",
        ),
        sa.CheckConstraint("jsonb_typeof(spec_payload) = 'object'", name="ck_locked_specs_payload_object"),
        sa.CheckConstraint("spec_hash ~ '^sha256:[0-9a-f]{64}$'", name="ck_locked_specs_hash_format"),
    )
    op.create_index("ix_locked_specs_hash", "locked_specs", ["spec_hash"])
    op.execute("""
        CREATE FUNCTION diagnosis_reject_locked_spec_update() RETURNS trigger LANGUAGE plpgsql AS $$
        BEGIN
            RAISE EXCEPTION 'Locked spec is immutable; create a new diagnosis for different settings'
                USING ERRCODE = '23514';
        END;
        $$
    """)
    op.execute("""
        CREATE TRIGGER locked_specs_no_update BEFORE UPDATE ON locked_specs
        FOR EACH ROW EXECUTE FUNCTION diagnosis_reject_locked_spec_update()
    """)


def downgrade():
    op.drop_table("locked_specs")
    op.execute("DROP FUNCTION diagnosis_reject_locked_spec_update()")
