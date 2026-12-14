"""Save what each variant's code changes were, as file paths and counts only (never the code)."""

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

revision = "0010_variant_code_changes"
down_revision = "0009_diagnosis_findings"
branch_labels = None
depends_on = None

KEYS_ONLY = (
    "NOT jsonb_path_exists(files, "
    "'$[*].keyvalue() ? (@.key != \"path\" && @.key != \"edits\" && @.key != \"linesAdded\" && @.key != \"linesRemoved\")')"
)
KEYS_PRESENT = (
    "NOT jsonb_path_exists(files, "
    "'$[*] ? (!(exists(@.path) && exists(@.edits) && exists(@.linesAdded) && exists(@.linesRemoved)))')"
)
TYPES = (
    "NOT jsonb_path_exists(files, "
    "'$[*] ? (@.path.type() != \"string\" || @.edits.type() != \"number\" || "
    "@.linesAdded.type() != \"number\" || @.linesRemoved.type() != \"number\")')"
)


def upgrade():
    op.create_table(
        "variant_code_changes",
        sa.Column("diagnosis_id", sa.Uuid(), nullable=False),
        sa.Column("variant_id", sa.String(20), nullable=False),
        sa.Column("rank", sa.Integer(), nullable=False),
        sa.Column("rebased", sa.Boolean(), nullable=False),
        sa.Column("files", postgresql.JSONB(), nullable=False),
        sa.PrimaryKeyConstraint("diagnosis_id", "variant_id", "rank", name="pk_variant_code_changes"),
        sa.ForeignKeyConstraint(["diagnosis_id", "variant_id"], ["variants.diagnosis_id", "variants.variant_id"],
                                name="fk_variant_code_changes_variant", ondelete="RESTRICT"),
        sa.CheckConstraint("rank BETWEEN 1 AND 5", name="ck_variant_code_changes_rank"),
        sa.CheckConstraint("jsonb_typeof(files) = 'array'", name="ck_variant_code_changes_files_array"),
        sa.CheckConstraint("CASE WHEN jsonb_typeof(files) = 'array' THEN jsonb_array_length(files) <= 50 ELSE FALSE END",
                           name="ck_variant_code_changes_files_max"),
        sa.CheckConstraint(KEYS_ONLY, name="ck_variant_code_changes_keys_only"),
        sa.CheckConstraint(KEYS_PRESENT, name="ck_variant_code_changes_keys_present"),
        sa.CheckConstraint(TYPES, name="ck_variant_code_changes_types"),
    )


def downgrade():
    op.drop_table("variant_code_changes")
