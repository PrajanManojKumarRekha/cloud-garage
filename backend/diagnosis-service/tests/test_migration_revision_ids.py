"""Alembic stores the current revision in alembic_version.version_num, a VARCHAR(32). No database needed to check it."""

from pathlib import Path

from alembic.config import Config
from alembic.script import ScriptDirectory

SERVICE = Path(__file__).resolve().parents[1]
VERSION_COLUMN_LENGTH = 32


def scripts() -> ScriptDirectory:
    return ScriptDirectory.from_config(Config(str(SERVICE / "alembic.ini")))


def test_every_revision_id_fits_the_version_column():
    too_long = [revision.revision for revision in scripts().walk_revisions()
                if len(revision.revision) > VERSION_COLUMN_LENGTH]

    assert too_long == [], f"revision ids over {VERSION_COLUMN_LENGTH} characters cannot be saved by Alembic"


def test_the_migrations_form_one_chain():
    assert len(scripts().get_heads()) == 1
