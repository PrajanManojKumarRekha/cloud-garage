"""Read what is stored on a diagnosis into the recommendation step's input.

`request_payload["goal"]` is the user's goal. `analysis_context` is
`{"files": [{"path", "content"}], "project": <Project Service GET /projects/{id}/context, unchanged>}`.
`files` may be empty; the project must have at least one component. Relationships, tables and a
table's columns, indexes and foreign keys may be missing or empty. Unknown fields are ignored.
"""

from app.recommendations import (
    Column, Component, DatabaseTable, ForeignKey, Index, Project, ProjectContext, Relationship, SourceFile,
)
from app.spec.validation import SpecProblem

ROOT = "analysis_context"
NOT_AN_OBJECT = "must be an object with files and project"


class InvalidContext(ValueError):
    """Raised when the stored goal or analysis_context cannot be used; lists every problem."""

    def __init__(self, problems: list[SpecProblem]) -> None:
        self.problems = problems
        lines = [f"- {problem.path}: {problem.message}" for problem in problems]
        super().__init__("Invalid diagnosis context. Problems:\n" + "\n".join(lines))


class _Reader:
    """Collects every problem instead of stopping at the first."""

    def __init__(self) -> None:
        self.problems: list[SpecProblem] = []

    def problem(self, path: str, message: str) -> None:
        self.problems.append(SpecProblem(path, message))

    def text(self, item: dict, key: str, path: str) -> str | None:
        value = item.get(key)
        if not isinstance(value, str):
            self.problem(f"{path}.{key}", "must be a string")
            return None
        return value

    def optional_text(self, item: dict, key: str, path: str) -> str | None:
        value = item.get(key)
        if value is not None and not isinstance(value, str):
            self.problem(f"{path}.{key}", "must be a string or null")
            return None
        return value

    def flag(self, item: dict, key: str, path: str) -> bool | None:
        value = item.get(key)
        if not isinstance(value, bool):
            self.problem(f"{path}.{key}", "must be true or false")
            return None
        return value

    def names(self, item: dict, key: str, path: str) -> tuple[str, ...] | None:
        value = item.get(key)
        if not isinstance(value, list) or not all(isinstance(name, str) for name in value):
            self.problem(f"{path}.{key}", "must be a list of strings")
            return None
        return tuple(value)

    def objects(self, parent: dict, key: str, path: str, *, required: bool = False) -> list[tuple[str, dict]]:
        """(path, item) for each object in parent[key]; a missing optional list is empty."""
        value = parent.get(key)
        if value is None and not required:
            return []
        if not isinstance(value, list):
            self.problem(f"{path}.{key}", "must be a list")
            return []
        found = []
        for index, item in enumerate(value):
            if isinstance(item, dict):
                found.append((f"{path}.{key}[{index}]", item))
            else:
                self.problem(f"{path}.{key}[{index}]", "must be an object")
        return found


def _complete(*values) -> bool:
    """True when every required value was read (a problem was recorded otherwise)."""
    return all(value is not None for value in values)


def _files(reader: _Reader, data: dict) -> list[SourceFile]:
    value = data.get("files")
    if not isinstance(value, list):
        reader.problem(f"{ROOT}.files", "must be a list")
        return []
    files = []
    for index, item in enumerate(value):
        path = f"{ROOT}.files[{index}]"
        if not isinstance(item, dict):
            reader.problem(path, "must be an object with path and content")
            continue
        file_path, content = reader.text(item, "path", path), reader.text(item, "content", path)
        if _complete(file_path, content):
            files.append(SourceFile(file_path, content))
    return files


def _project(reader: _Reader, context: dict, path: str) -> Project | None:
    item = context.get("project")
    if not isinstance(item, dict):
        reader.problem(f"{path}.project", "must be an object")
        return None
    path = f"{path}.project"
    name = reader.text(item, "name", path)
    description = reader.optional_text(item, "description", path)
    architecture = reader.optional_text(item, "architectureType", path)
    return Project(name, description, architecture) if name is not None else None


def _components(reader: _Reader, context: dict, path: str) -> list[Component]:
    items = reader.objects(context, "components", path, required=True)
    if isinstance(context.get("components"), list) and not context["components"]:
        reader.problem(f"{path}.components", "must list at least one component")
    components = []
    for item_path, item in items:
        component_id, name = reader.text(item, "id", item_path), reader.text(item, "name", item_path)
        optional = [reader.optional_text(item, key, item_path)
                    for key in ("componentType", "technology", "description", "sourcePath")]
        if _complete(component_id, name):
            components.append(Component(component_id, name, *optional))
    return components


def _relationships(reader: _Reader, context: dict, path: str) -> tuple[Relationship, ...]:
    found = []
    for item_path, item in reader.objects(context, "relationships", path):
        values = [reader.text(item, key, item_path)
                  for key in ("sourceComponentId", "targetComponentId", "relationshipType")]
        if _complete(*values):
            found.append(Relationship(*values))
    return tuple(found)


def _table(reader: _Reader, item: dict, path: str) -> DatabaseTable | None:
    component_id, name = reader.text(item, "databaseComponentId", path), reader.text(item, "tableName", path)
    schema = reader.optional_text(item, "schemaName", path)
    description = reader.optional_text(item, "description", path)
    columns, indexes, foreign_keys = [], [], []
    for column_path, column in reader.objects(item, "columns", path):
        values = (reader.text(column, "name", column_path), reader.text(column, "dataType", column_path),
                  reader.flag(column, "nullable", column_path), reader.flag(column, "primaryKey", column_path))
        if _complete(*values):
            columns.append(Column(*values))
    for index_path, index in reader.objects(item, "indexes", path):
        values = (reader.text(index, "name", index_path), reader.names(index, "columns", index_path),
                  reader.flag(index, "unique", index_path))
        if _complete(*values):
            indexes.append(Index(*values))
    for key_path, key in reader.objects(item, "foreignKeys", path):
        values = (reader.names(key, "columns", key_path), reader.text(key, "referencedTable", key_path),
                  reader.names(key, "referencedColumns", key_path))
        if _complete(*values):
            foreign_keys.append(ForeignKey(*values))
    if not _complete(component_id, name):
        return None
    return DatabaseTable(component_id, schema, name, description, tuple(columns), tuple(indexes), tuple(foreign_keys))


def project_context_from_json(goal: str, data: object) -> ProjectContext:
    if not isinstance(data, dict):
        raise InvalidContext([SpecProblem(ROOT, NOT_AN_OBJECT)])
    reader = _Reader()
    files = _files(reader, data)
    context = data.get("project")
    if not isinstance(context, dict):
        reader.problem(f"{ROOT}.project", "must be the project context object")
        raise InvalidContext(sorted(reader.problems, key=lambda problem: (problem.path, problem.message)))
    path = f"{ROOT}.project"
    project = _project(reader, context, path)
    components = _components(reader, context, path)
    relationships = _relationships(reader, context, path)
    tables = tuple(table for table_path, item in reader.objects(context, "databaseMetadata", path)
                   if (table := _table(reader, item, table_path)) is not None)
    if reader.problems:
        raise InvalidContext(sorted(reader.problems, key=lambda problem: (problem.path, problem.message)))
    return ProjectContext(
        goal=goal, repo_summary=(project.description or "") if project else "", files=files,
        components=components, project=project, relationships=relationships, tables=tables,
    )


def goal_from_request(payload: object) -> str:
    goal = payload.get("goal") if isinstance(payload, dict) else None
    if not isinstance(goal, str) or not goal.strip():
        raise InvalidContext([SpecProblem("request_payload.goal", "must be a non-empty string")])
    return goal
