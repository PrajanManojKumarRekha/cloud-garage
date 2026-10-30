"""Reading the stored request goal and analysis_context into the recommendation step's input.

analysis_context is {"files": [{path, content}], "project": <Project Service GET /projects/{id}/context, unchanged>}.
"""

import copy

import pytest

from app.jobs.context import InvalidContext, goal_from_request, project_context_from_json
from app.jobs.lifecycle import classify
from app.recommendations import (
    Column, Component, DatabaseTable, ForeignKey, Index, Project, ProjectContext, Relationship, SourceFile,
)

DB = "11111111-1111-4111-8111-111111111111"
API = "22222222-2222-4222-8222-222222222222"
REPO = "33333333-3333-4333-8333-333333333333"
PROJECT = {
    "project": {"id": "44444444-4444-4444-8444-444444444444", "name": "shop",
                "description": "Flask shop on Postgres.", "architectureType": "microservices"},
    "repositories": [],
    "components": [
        {"id": API, "repositoryId": REPO, "name": "checkout-api", "componentType": "service",
         "description": "Takes orders.", "technology": "Flask", "sourcePath": "services/checkout"},
        {"id": DB, "repositoryId": None, "name": "orders-db", "componentType": "database",
         "description": None, "technology": "PostgreSQL 16", "sourcePath": None},
    ],
    "relationships": [{"id": "55555555-5555-4555-8555-555555555555", "sourceComponentId": API,
                       "targetComponentId": DB, "relationshipType": "reads"}],
    "environments": [],
    "integrations": [],
    "databaseMetadata": [{
        "id": "66666666-6666-4666-8666-666666666666", "databaseComponentId": DB, "tableName": "orders",
        "schemaName": "public", "description": "One row per order.",
        "columns": [{"name": "id", "dataType": "bigint", "nullable": False, "primaryKey": True},
                    {"name": "customer_id", "dataType": "bigint", "nullable": False, "primaryKey": False}],
        "foreignKeys": [{"name": "orders_customer_fk", "columns": ["customer_id"], "referencedSchema": "public",
                         "referencedTable": "customers", "referencedColumns": ["id"]}],
        "indexes": [{"name": "orders_pkey", "columns": ["id"], "unique": True}],
        "createdAt": "2026-10-20T10:00:00Z", "updatedAt": "2026-10-20T10:00:00Z",
    }],
}
GOOD = {"files": [{"path": "app/checkout.py", "content": "def checkout(): ..."}], "project": PROJECT}


def with_project(**changes) -> dict:
    data = copy.deepcopy(GOOD)
    data["project"].update(changes)
    return data


def problems_of(call) -> list[tuple[str, str]]:
    with pytest.raises(InvalidContext) as caught:
        call()
    return [(p.path, p.message) for p in caught.value.problems]


def test_a_good_context_becomes_a_project_context():
    context = project_context_from_json("make checkout faster", GOOD)

    assert context == ProjectContext(
        goal="make checkout faster", repo_summary="Flask shop on Postgres.",
        files=[SourceFile("app/checkout.py", "def checkout(): ...")],
        components=[
            Component(API, "checkout-api", type="service", technology="Flask", description="Takes orders.",
                      source_path="services/checkout"),
            Component(DB, "orders-db", type="database", technology="PostgreSQL 16"),
        ],
        project=Project(name="shop", description="Flask shop on Postgres.", architecture_type="microservices"),
        relationships=(Relationship(source_id=API, target_id=DB, type="reads"),),
        tables=(DatabaseTable(
            component_id=DB, schema="public", name="orders", description="One row per order.",
            columns=(Column("id", "bigint", nullable=False, primary_key=True),
                     Column("customer_id", "bigint", nullable=False, primary_key=False)),
            indexes=(Index("orders_pkey", ("id",), unique=True),),
            foreign_keys=(ForeignKey(("customer_id",), "customers", ("id",)),),
        ),),
    )


def test_no_files_is_allowed():
    assert project_context_from_json("faster", {**GOOD, "files": []}).files == []


def test_a_project_with_no_description_has_an_empty_summary():
    context = project_context_from_json("faster", with_project(project={"name": "shop", "description": None,
                                                                        "architectureType": None}))

    assert context.repo_summary == ""
    assert context.project == Project(name="shop", description=None, architecture_type=None)


def test_missing_relationships_and_tables_mean_none():
    data = copy.deepcopy(GOOD)
    del data["project"]["relationships"], data["project"]["databaseMetadata"]

    context = project_context_from_json("faster", data)

    assert (context.relationships, context.tables) == ((), ())


def test_a_table_without_column_details_is_kept():
    # Project Service stores only name, schema and description today, so these lists arrive empty.
    table = {**PROJECT["databaseMetadata"][0], "columns": [], "foreignKeys": [], "indexes": []}

    context = project_context_from_json("faster", with_project(databaseMetadata=[table]))

    assert context.tables[0].name == "orders"
    assert (context.tables[0].columns, context.tables[0].indexes, context.tables[0].foreign_keys) == ((), (), ())


def test_unknown_extra_fields_are_ignored():
    data = with_project(environments=[{"name": "dev"}], somethingNew=True)
    data["extra"] = 1

    assert project_context_from_json("faster", data).repo_summary == "Flask shop on Postgres."


def test_a_project_with_no_components_is_bad_context():
    assert problems_of(lambda: project_context_from_json("faster", with_project(components=[]))) == [
        ("analysis_context.project.components", "must list at least one component")]


def test_every_problem_is_listed():
    data = with_project(
        components=[{"id": 7, "name": "db"}],
        relationships=[{"sourceComponentId": API}],
        databaseMetadata=[{"databaseComponentId": DB, "tableName": "orders",
                           "columns": [{"name": "id", "dataType": "bigint", "nullable": "no", "primaryKey": True}],
                           "indexes": [{"name": "i", "columns": "id", "unique": True}]}],
    )
    data["files"] = [{"path": "a.py"}, "b.py"]

    assert problems_of(lambda: project_context_from_json("faster", data)) == [
        ("analysis_context.files[0].content", "must be a string"),
        ("analysis_context.files[1]", "must be an object with path and content"),
        ("analysis_context.project.components[0].id", "must be a string"),
        ("analysis_context.project.databaseMetadata[0].columns[0].nullable", "must be true or false"),
        ("analysis_context.project.databaseMetadata[0].indexes[0].columns", "must be a list of strings"),
        ("analysis_context.project.relationships[0].relationshipType", "must be a string"),
        ("analysis_context.project.relationships[0].targetComponentId", "must be a string"),
    ]


def test_optional_text_fields_must_be_text_or_null():
    component = {**PROJECT["components"][0], "technology": 3}

    assert problems_of(lambda: project_context_from_json("faster", with_project(components=[component]))) == [
        ("analysis_context.project.components[0].technology", "must be a string or null")]


@pytest.mark.parametrize("data", [None, [], "context"])
def test_a_missing_or_non_object_context_is_refused(data):
    assert problems_of(lambda: project_context_from_json("faster", data)) == [
        ("analysis_context", "must be an object with files and project")]


def test_the_project_must_be_an_object():
    assert problems_of(lambda: project_context_from_json("faster", {"files": [], "project": "shop"})) == [
        ("analysis_context.project", "must be the project context object")]


def test_lists_must_be_lists():
    data = with_project(components={"id": DB}, databaseMetadata="orders")
    data["files"] = "app/checkout.py"

    assert problems_of(lambda: project_context_from_json("faster", data)) == [
        ("analysis_context.files", "must be a list"),
        ("analysis_context.project.components", "must be a list"),
        ("analysis_context.project.databaseMetadata", "must be a list"),
    ]


def test_the_goal_is_read_from_the_request():
    assert goal_from_request({"goal": "make checkout faster", "options": {}}) == "make checkout faster"


@pytest.mark.parametrize("payload", [{}, {"goal": ""}, {"goal": "   "}, {"goal": 5}, None])
def test_a_missing_or_empty_goal_is_refused(payload):
    assert problems_of(lambda: goal_from_request(payload)) == [("request_payload.goal", "must be a non-empty string")]


@pytest.mark.parametrize("data", [None, with_project(components=[])])
def test_a_bad_context_is_classified_as_bad_context(data):
    with pytest.raises(InvalidContext) as caught:
        project_context_from_json("faster", data)

    failure = classify(caught.value)
    assert (failure.code, failure.retryable) == ("bad_context", False)
