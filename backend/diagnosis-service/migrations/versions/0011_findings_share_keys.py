"""Let a diagnosis keep findings that share a key when they are in different components.

A finding's key is what a recommendation cites, such as `public.orders`. The same table name can exist in two
database components, so two findings can share a key and differ only by component. The finding's place in the
detected order is what is unique per diagnosis, so it becomes the primary key.
"""

from alembic import op

revision = "0011_findings_share_keys"
down_revision = "0010_variant_code_changes"
branch_labels = None
depends_on = None


def upgrade():
    op.drop_constraint("pk_diagnosis_findings", "diagnosis_findings", type_="primary")
    op.drop_constraint("uq_diagnosis_findings_position", "diagnosis_findings", type_="unique")
    op.create_primary_key("pk_diagnosis_findings", "diagnosis_findings", ["diagnosis_id", "position"])


def downgrade():
    # Restores one finding per key. It fails, by design, while two findings share a key: those rows cannot be kept.
    op.drop_constraint("pk_diagnosis_findings", "diagnosis_findings", type_="primary")
    op.create_unique_constraint("uq_diagnosis_findings_position", "diagnosis_findings", ["diagnosis_id", "position"])
    op.create_primary_key("pk_diagnosis_findings", "diagnosis_findings", ["diagnosis_id", "key"])
