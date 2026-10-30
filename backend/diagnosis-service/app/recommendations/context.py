"""What the recommendation step is told about a project.

Mirrors what Project Service's GET /projects/{id}/context returns (read by app/jobs/context.py),
plus the files the user chose. Optional text is None when the user left it empty.
"""

from dataclasses import dataclass


@dataclass(frozen=True)
class Component:
    """A part of the project a bottleneck can be in. `id` is the UUID the model must cite."""

    id: str
    name: str
    type: str | None = None
    technology: str | None = None
    description: str | None = None
    source_path: str | None = None


@dataclass(frozen=True)
class SourceFile:
    """One file from the project's repository."""

    path: str
    content: str


@dataclass(frozen=True)
class Project:
    """The project as a whole."""

    name: str
    description: str | None
    architecture_type: str | None


@dataclass(frozen=True)
class Relationship:
    """One component talks to another, e.g. checkout-api reads orders-db."""

    source_id: str
    target_id: str
    type: str


@dataclass(frozen=True)
class Column:
    name: str
    data_type: str
    nullable: bool
    primary_key: bool


@dataclass(frozen=True)
class Index:
    name: str
    columns: tuple[str, ...]
    unique: bool


@dataclass(frozen=True)
class ForeignKey:
    columns: tuple[str, ...]
    ref_table: str
    ref_columns: tuple[str, ...]


@dataclass(frozen=True)
class DatabaseTable:
    """A table in one of the project's database components. Column details may be empty."""

    component_id: str
    schema: str | None
    name: str
    description: str | None
    columns: tuple[Column, ...] = ()
    indexes: tuple[Index, ...] = ()
    foreign_keys: tuple[ForeignKey, ...] = ()


@dataclass(frozen=True)
class ProjectContext:
    """The user's goal and the project it applies to."""

    goal: str
    repo_summary: str
    files: list[SourceFile]
    components: list[Component]
    project: Project | None = None
    relationships: tuple[Relationship, ...] = ()
    tables: tuple[DatabaseTable, ...] = ()
