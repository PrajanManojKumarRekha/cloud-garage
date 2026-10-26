"""Store four experiment variants and same-diagnosis recommendation membership."""

from alembic import op
import sqlalchemy as sa


revision = "0004_variants"
down_revision = "0003_recommendations"
branch_labels = None
depends_on = None


def upgrade():
    op.create_table(
        "variants",
        sa.Column("diagnosis_id", sa.Uuid(), nullable=False),
        sa.Column("variant_id", sa.String(20), nullable=False),
        sa.PrimaryKeyConstraint("diagnosis_id", "variant_id"),
        sa.ForeignKeyConstraint(["diagnosis_id"], ["diagnoses.id"], name="fk_variants_diagnosis", ondelete="RESTRICT"),
        sa.ForeignKeyConstraint(["diagnosis_id"], ["locked_specs.diagnosis_id"], name="fk_variants_locked_spec", ondelete="RESTRICT"),
        sa.CheckConstraint("variant_id IN ('baseline','sandboxA','sandboxB','solo')", name="ck_variants_id"),
    )
    op.create_table(
        "variant_recommendations",
        sa.Column("diagnosis_id", sa.Uuid(), nullable=False),
        sa.Column("rank", sa.Integer(), nullable=False),
        sa.Column("variant_id", sa.String(20), nullable=False),
        sa.PrimaryKeyConstraint("diagnosis_id", "rank"),
        sa.ForeignKeyConstraint(["diagnosis_id", "variant_id"], ["variants.diagnosis_id", "variants.variant_id"],
                                name="fk_variant_links_variant", ondelete="RESTRICT"),
        sa.ForeignKeyConstraint(["diagnosis_id", "rank"], ["recommendations.diagnosis_id", "recommendations.rank"],
                                name="fk_variant_links_recommendation", ondelete="RESTRICT"),
        sa.CheckConstraint("rank BETWEEN 1 AND 5", name="ck_variant_links_rank"),
        sa.CheckConstraint("variant_id <> 'baseline'", name="ck_variant_links_no_baseline"),
    )
    op.create_index("ix_variant_links_variant", "variant_recommendations", ["diagnosis_id", "variant_id"])


def downgrade():
    op.drop_table("variant_recommendations")
    op.drop_table("variants")
