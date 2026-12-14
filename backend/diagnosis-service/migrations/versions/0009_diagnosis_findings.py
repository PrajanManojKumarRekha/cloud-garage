"""Save the deterministic findings found for each diagnosis, so the evidence can be shown after the code is gone."""

from alembic import op
import sqlalchemy as sa

revision = "0009_diagnosis_findings"
down_revision = "0008_sandbox_resource_metadata"
branch_labels = None
depends_on = None


def upgrade():
    op.create_table(
        "diagnosis_findings",
        sa.Column("diagnosis_id", sa.Uuid(), nullable=False),
        sa.Column("key", sa.Text(), nullable=False),
        sa.Column("position", sa.Integer(), nullable=False),
        sa.Column("kind", sa.String(30), nullable=False),
        sa.Column("component_id", sa.String(100), nullable=True),
        sa.Column("detail", sa.Text(), nullable=False),
        sa.PrimaryKeyConstraint("diagnosis_id", "key", name="pk_diagnosis_findings"),
        sa.ForeignKeyConstraint(["diagnosis_id"], ["diagnoses.id"], name="fk_diagnosis_findings_diagnosis",
                                ondelete="RESTRICT"),
        sa.UniqueConstraint("diagnosis_id", "position", name="uq_diagnosis_findings_position"),
        sa.CheckConstraint("kind IN ('unindexedForeignKey','missingPrimaryKey','queryInLoop')",
                           name="ck_diagnosis_findings_kind"),
        sa.CheckConstraint("position >= 0", name="ck_diagnosis_findings_position"),
    )


def downgrade():
    op.drop_table("diagnosis_findings")
