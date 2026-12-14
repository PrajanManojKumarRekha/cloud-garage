"""The evidence tables work for an application role that only holds data privileges, as on Supabase. PostgreSQL only.

There the service's role does not own the tables: it has USAGE on the schema and select/insert/update/delete on the
tables (see "Diagnosis database schema" in README.md). The other storage tests connect as the owner, who can do
anything, so a table the role was never granted would only show up after deploy. These tests run the service as a role
with exactly those privileges. The role is set on every new connection, so the schema check that runs at the start of
each transaction is made as that role too.
"""

import socket

import pytest
from sqlalchemy import event, text
from sqlalchemy.exc import DBAPIError

from app.storage.code_changes import get_code_changes, save_code_changes
from app.storage.database import DATABASE_SCHEMA, create_database_engine, create_session_factory
from app.storage.evidence import get_evidence
from test_evidence_storage import LOOP_KEY, WITH_FINDING, citing, diagnose
from test_jobs_runner import factory  # noqa: F401  (function-scoped fixture that cleans up the diagnoses it saw)
from test_storage import database  # noqa: F401  (module-scoped PostgreSQL fixture)

pytestmark = pytest.mark.storage

ROLE = "garage_evidence_grants_test"
# Taken at import, before the shared test setup blocks network connections, as the real benchmark test does.
REAL_CONNECT, REAL_CONNECT_EX = socket.socket.connect, socket.socket.connect_ex


@pytest.fixture
def app_sessions(database, monkeypatch):  # noqa: F811
    """Sessions that connect as a role with only USAGE on the schema and select/insert/update/delete on its tables."""
    owner, _ = database
    # The role needs its own connections, and the shared setup only lets the module's own pool talk to the database.
    monkeypatch.setattr(socket.socket, "connect", REAL_CONNECT)
    monkeypatch.setattr(socket.socket, "connect_ex", REAL_CONNECT_EX)
    try:
        with owner.begin() as connection:
            connection.exec_driver_sql(
                f"DO $$ BEGIN IF NOT EXISTS (SELECT FROM pg_roles WHERE rolname = '{ROLE}') "
                f"THEN CREATE ROLE {ROLE} NOLOGIN; END IF; END $$")
    except DBAPIError:
        pytest.skip("Needs a database user that can create roles")
    with owner.begin() as connection:
        connection.exec_driver_sql(f"GRANT USAGE ON SCHEMA {DATABASE_SCHEMA} TO {ROLE}")
        connection.exec_driver_sql(f"GRANT SELECT, INSERT, UPDATE, DELETE ON ALL TABLES IN SCHEMA {DATABASE_SCHEMA} TO {ROLE}")
    engine = create_database_engine(owner.url.render_as_string(hide_password=False))  # the shared setup unsets the env var

    @event.listens_for(engine, "connect")
    def act_as_the_role(dbapi_connection, record):
        with dbapi_connection.cursor() as cursor:
            cursor.execute(f"SET ROLE {ROLE}")
        dbapi_connection.commit()  # a role set inside an open transaction would be undone by a rollback

    yield create_session_factory(engine)
    engine.dispose()
    with owner.begin() as connection:
        connection.exec_driver_sql(f"DROP OWNED BY {ROLE}")
        connection.exec_driver_sql(f"DROP ROLE IF EXISTS {ROLE}")


def acting_as(sessions) -> tuple[str, bool]:
    """Who the sessions really are: the role's name, and whether it is a superuser."""
    with sessions() as session:
        return tuple(session.execute(text(
            "SELECT current_user, (SELECT rolsuper FROM pg_roles WHERE rolname = current_user)")).one())


@pytest.mark.asyncio
async def test_a_whole_diagnosis_runs_as_an_app_role_with_only_data_privileges(app_sessions, factory):  # noqa: F811
    _, created = factory  # the owner's factory deletes whatever the role saves
    assert acting_as(app_sessions) == (ROLE, False)

    diagnosis_id = await diagnose((app_sessions, created), WITH_FINDING, citing(LOOP_KEY))

    with app_sessions() as session:
        evidence = get_evidence(session, diagnosis_id)
    assert evidence["recorded"] == {"findings": True, "codeChanges": True}
    assert [finding["key"] for finding in evidence["findings"]] == [LOOP_KEY]
    assert sum(len(variant["runs"]) for variant in evidence["variants"]) == 9


@pytest.mark.asyncio
async def test_a_table_the_role_was_not_granted_fails_here_instead_of_after_deploy(app_sessions, factory, database):  # noqa: F811
    owner, _ = database
    diagnosis_id = await diagnose(factory, WITH_FINDING, citing(LOOP_KEY))  # saved by the owner
    with app_sessions() as session:  # with the grants, the role can read it all and write the code changes again
        assert get_evidence(session, diagnosis_id)["recorded"]["findings"]
        saved = get_code_changes(session, diagnosis_id)
    assert saved

    with owner.begin() as connection:
        connection.exec_driver_sql(f"REVOKE SELECT ON diagnosis_findings FROM {ROLE}")
    with app_sessions() as session, pytest.raises(DBAPIError, match="permission denied for table diagnosis_findings"):
        get_evidence(session, diagnosis_id)

    with owner.begin() as connection:
        connection.exec_driver_sql(f"REVOKE INSERT ON variant_code_changes FROM {ROLE}")
    with pytest.raises(DBAPIError, match="permission denied for table variant_code_changes"):
        with app_sessions.begin() as session:
            save_code_changes(session, diagnosis_id, saved)
