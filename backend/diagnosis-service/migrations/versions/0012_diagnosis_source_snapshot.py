"""Record which commit of the user's repository a diagnosis was benchmarked on.

One row per diagnosis, written when the sandbox runner downloads the repository (a retried job writes it again with
whatever it downloaded last). It is a table of its own, not columns on `diagnoses`, so that nothing but a sandbox run
and the result of a sandbox diagnosis ever reads it: the service keeps working, and diagnoses that were not
benchmarked in a sandbox are unaffected, until this migration has been applied.

The commit is null when the Repository Integration Service did not name it (an older version of it).
"""

from alembic import op
import sqlalchemy as sa

revision = "0012_diagnosis_source_snapshot"
down_revision = "0011_findings_share_keys"
branch_labels = None
depends_on = None


def upgrade():
    op.create_table(
        "diagnosis_sources",
        sa.Column("diagnosis_id", sa.Uuid(), nullable=False),
        sa.Column("commit_sha", sa.String(40)),
        sa.Column("ref", sa.String(255)),
        sa.Column("provider", sa.String(20)),
        sa.Column("recorded_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("clock_timestamp()")),
        sa.PrimaryKeyConstraint("diagnosis_id"),
        sa.ForeignKeyConstraint(["diagnosis_id"], ["diagnoses.id"], name="fk_sources_diagnosis", ondelete="CASCADE"),
        sa.CheckConstraint("commit_sha IS NULL OR commit_sha ~ '^[0-9a-f]{40}$'", name="ck_sources_commit_sha"),
        sa.CheckConstraint("provider IS NULL OR provider IN ('github', 'bitbucket')", name="ck_sources_provider"),
    )


def downgrade():
    op.drop_table("diagnosis_sources")
