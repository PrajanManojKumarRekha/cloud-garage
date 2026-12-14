"""Deterministic findings about a project, which recommendations can cite as evidence.

Computed from the same ProjectContext the prompt shows, so the prompt and the check always agree:
- unindexedForeignKey: a foreign key whose columns are not the start of any index or of the primary key.
- missingPrimaryKey: a table with column details but no primary-key column.
- queryInLoop: in a Python file, a database call (execute, query, fetchone, ...) inside a for/while loop
  or a comprehension, i.e. one query per item.
Tables without column details give no findings. Only Python files are read; files that do not parse are
skipped. Each finding's `key` is what a recommendation cites, copied exactly.
"""

import ast
from dataclasses import dataclass

from app.recommendations.context import Component, DatabaseTable, ProjectContext, SourceFile
from app.recommendations.text import clean_line

MAX_FINDINGS = 50
MAX_KEY_PART_CHARS = 100
MAX_PATH_CHARS = 200
QUERY_METHODS = frozenset({
    "execute", "executemany", "fetchone", "fetchall", "fetchmany", "query", "filter", "filter_by", "scalar",
    "scalars",
})
_LOOPS = (ast.For, ast.AsyncFor, ast.While, ast.ListComp, ast.SetComp, ast.DictComp, ast.GeneratorExp)


@dataclass(frozen=True)
class Finding:
    key: str
    kind: str
    component_id: str | None
    detail: str


def _plain(text: str) -> str:
    return clean_line(text, MAX_KEY_PART_CHARS)


def _names(values) -> str:
    return ", ".join(_plain(value) for value in values)


def _table_findings(table: DatabaseTable, known: set[str]) -> list[Finding]:
    if not table.columns:
        return []
    name = f"{_plain(table.schema)}.{_plain(table.name)}" if table.schema else _plain(table.name)
    component = table.component_id if table.component_id.lower() in known else None
    primary = tuple(column.name for column in table.columns if column.primary_key)
    found = []
    if not primary:
        found.append(Finding(name, "missingPrimaryKey", component, "table has no primary key column"))
    starts = [index.columns for index in table.indexes] + [primary]
    for key in table.foreign_keys:
        if any(columns[:len(key.columns)] == key.columns for columns in starts):
            continue
        found.append(Finding(
            f"{name}({_names(key.columns)})", "unindexedForeignKey", component,
            f"foreign key ({_names(key.columns)}) -> {_plain(key.ref_table)}({_names(key.ref_columns)}) "
            "has no index that starts with these columns",
        ))
    return found


def _loop_parts(loop: ast.AST) -> list[ast.AST]:
    """What runs once per item: a loop's body, or a comprehension's element and conditions."""
    if isinstance(loop, (ast.For, ast.AsyncFor, ast.While)):
        return list(loop.body)
    parts = [loop.key, loop.value] if isinstance(loop, ast.DictComp) else [loop.elt]
    return parts + [condition for generator in loop.generators for condition in generator.ifs]


def _query_calls(tree: ast.AST) -> dict[int, str]:
    """Line -> the first query method called on it inside a loop."""
    calls: dict[int, tuple[int, str]] = {}
    for loop in ast.walk(tree):
        if not isinstance(loop, _LOOPS):
            continue
        for part in _loop_parts(loop):
            for node in ast.walk(part):
                if (isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute)
                        and node.func.attr in QUERY_METHODS):
                    previous = calls.get(node.lineno)
                    if previous is None or (node.col_offset, node.func.attr) < previous:
                        calls[node.lineno] = (node.col_offset, node.func.attr)
    return {line: method for line, (_, method) in calls.items()}


def _normal(path: str) -> str:
    path = path.strip().replace("\\", "/")
    while path.startswith("./"):
        path = path[2:]
    return path.strip("/")


def _component_for(path: str, components: list[Component]) -> str | None:
    """The component whose source path is the longest whole-folder prefix of the file's path."""
    best, length = None, -1
    for component in components:
        if not component.source_path:
            continue
        folder = _normal(component.source_path)
        if folder and (path == folder or path.startswith(folder + "/")) and len(folder) > length:
            best, length = component.id, len(folder)
    return best


def _file_findings(source: SourceFile, components: list[Component]) -> list[Finding]:
    if not source.path.endswith(".py"):
        return []
    try:
        tree = ast.parse(source.content)
    except (SyntaxError, ValueError):
        return []
    path = _normal(source.path)
    shown = clean_line(source.path, MAX_PATH_CHARS)
    component = _component_for(path, components)
    return [Finding(f"{shown}:{line}", "queryInLoop", component,
                    f"{method}() is called inside a loop, once per item")
            for line, method in sorted(_query_calls(tree).items())]


def find_evidence(project: ProjectContext) -> list[Finding]:
    """Table findings in table order, then file findings in file and line order, at most MAX_FINDINGS."""
    known = {component.id.lower() for component in project.components}
    found: list[Finding] = []
    for table in project.tables:
        found += _table_findings(table, known)
    for source in project.files:
        found += _file_findings(source, project.components)
    unique = list(dict.fromkeys(found))
    return unique[:MAX_FINDINGS]
