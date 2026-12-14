"""Run explicit migrations without importing app.main or LLM settings."""

from alembic import context

from app.storage.database import DATABASE_SCHEMA, configure_schema_for_transaction, create_database_engine
from app.storage.models import Base


def include_name(name, type_, parent_names):
    return not (type_ == "table" and name == "alembic_version")


def migrate(connection):
    context.configure(
        connection=connection,
        target_metadata=Base.metadata,
        compare_type=True,
        version_table_schema=DATABASE_SCHEMA,
        include_name=include_name,
    )
    with context.begin_transaction():
        configure_schema_for_transaction(connection)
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
                version_table_schema=DATABASE_SCHEMA,
                include_name=include_name,
            )
            with context.begin_transaction():
                context.execute(f"SET LOCAL search_path TO {DATABASE_SCHEMA}")
                context.run_migrations()
        else:
            with engine.connect() as connection:
                migrate(connection)
    finally:
        engine.dispose()
