"""What the recommendation step is told about a project.

Plain types for now. Nothing produces a ProjectContext yet, so there is no
contract schema; one will be added once we know what the sender can provide.
"""

from dataclasses import dataclass


@dataclass(frozen=True)
class Component:
    """A part of the project a bottleneck can be in. `id` is the UUID the model must cite."""

    id: str
    name: str


@dataclass(frozen=True)
class SourceFile:
    """One file from the project's repository."""

    path: str
    content: str


@dataclass(frozen=True)
class ProjectContext:
    """The user's goal and the project it applies to."""

    goal: str
    repo_summary: str
    files: list[SourceFile]
    components: list[Component]
