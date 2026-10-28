"""Run explicit migrations without importing app.main or LLM settings."""

from alembic import context

from app.storage.database import create_database_engine
from app.storage.models import Base


def migrate(connection):
    context.configure(connection=connection, target_metadata=Base.metadata, compare_type=True)
    with context.begin_transaction():
        context.run_migrations()


connection = context.config.attributes.get("connection")
if connection is not None:
    migrate(connection)
else:
    engine = create_database_engine()
    try:
        if context.is_offline_mode():
            context.configure(
                url=engine.url, target_metadata=Base.metadata, literal_binds=True,
                dialect_opts={"paramstyle": "named"},
            )
            with context.begin_transaction():
                context.run_migrations()
        else:
            with engine.connect() as connection:
                migrate(connection)
    finally:
        engine.dispose()
