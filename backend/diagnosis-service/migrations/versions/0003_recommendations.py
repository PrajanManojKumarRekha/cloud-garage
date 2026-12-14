"""Store ranked findings and their stable bottleneck keys."""

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql


revision = "0003_recommendations"
down_revision = "0002_locked_specs"
branch_labels = None
depends_on = None


def upgrade():
    op.create_table(
        "recommendations",
        sa.Column("diagnosis_id", sa.Uuid(), nullable=False),
        sa.Column("rank", sa.Integer(), nullable=False),
        sa.Column("payload", postgresql.JSONB(), nullable=False),
        sa.Column("bottleneck_type", sa.String(30), nullable=False),
        sa.Column("component_id", sa.Uuid(), nullable=False),
        sa.PrimaryKeyConstraint("diagnosis_id", "rank"),
        sa.ForeignKeyConstraint(["diagnosis_id"], ["diagnoses.id"], name="fk_recommendations_diagnosis", ondelete="RESTRICT"),
        sa.ForeignKeyConstraint(["diagnosis_id"], ["locked_specs.diagnosis_id"], name="fk_recommendations_locked_spec", ondelete="RESTRICT"),
        sa.CheckConstraint("rank BETWEEN 1 AND 5", name="ck_recommendations_rank"),
        sa.CheckConstraint("jsonb_typeof(payload) = 'object'", name="ck_recommendations_payload_object"),
        sa.CheckConstraint("payload ? 'rank' AND payload->'rank' = to_jsonb(rank)", name="ck_recommendations_payload_rank"),
        sa.CheckConstraint(
            "(payload #> '{bottleneck,type}') IS NOT NULL AND "
            "payload #> '{bottleneck,type}' = to_jsonb(bottleneck_type)",
            name="ck_recommendations_payload_type",
        ),
        sa.CheckConstraint(
            "(payload #>> '{bottleneck,componentId}') IS NOT NULL AND "
            "lower(payload #>> '{bottleneck,componentId}') = component_id::text",
            name="ck_recommendations_payload_component",
        ),
        sa.CheckConstraint(
            "bottleneck_type IN ('database','cpu','memory','network','diskIo','concurrency','externalDependency','other')",
            name="ck_recommendations_bottleneck_type",
        ),
    )
    op.create_index("ix_recommendations_bottleneck", "recommendations", ["bottleneck_type", "component_id"])


def downgrade():
    op.drop_table("recommendations")
