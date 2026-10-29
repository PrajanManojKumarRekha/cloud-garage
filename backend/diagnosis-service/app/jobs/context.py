"""Read what SCRUM-32/33 store on a diagnosis into the recommendation step's input.

`request_payload["goal"]` is the user's goal. `analysis_context` is
`{"repoSummary": str, "files": [{"path", "content"}], "components": [{"id", "name"}]}`;
`files` may be empty and unknown extra fields are ignored.
"""

from app.recommendations import Component, ProjectContext, SourceFile
from app.spec.validation import SpecProblem

ROOT = "analysis_context"
NOT_AN_OBJECT = "must be an object with repoSummary, files and components"


class InvalidContext(ValueError):
    """Raised when the stored goal or analysis_context cannot be used; lists every problem."""

    def __init__(self, problems: list[SpecProblem]) -> None:
        self.problems = problems
        lines = [f"- {problem.path}: {problem.message}" for problem in problems]
        super().__init__("Invalid diagnosis context. Problems:\n" + "\n".join(lines))


def _items(data: dict, key: str, fields: tuple[str, str], problems: list[SpecProblem]) -> list[dict]:
    value = data.get(key)
    if not isinstance(value, list):
        problems.append(SpecProblem(f"{ROOT}.{key}", "must be a list"))
        return []
    good = []
    for index, item in enumerate(value):
        path = f"{ROOT}.{key}[{index}]"
        if not isinstance(item, dict):
            problems.append(SpecProblem(path, f"must be an object with {fields[0]} and {fields[1]}"))
            continue
        wrong = [field for field in fields if not isinstance(item.get(field), str)]
        problems += [SpecProblem(f"{path}.{field}", "must be a string") for field in wrong]
        if not wrong:
            good.append(item)
    return good


def project_context_from_json(goal: str, data: object) -> ProjectContext:
    if not isinstance(data, dict):
        raise InvalidContext([SpecProblem(ROOT, NOT_AN_OBJECT)])
    problems: list[SpecProblem] = []
    summary = data.get("repoSummary")
    if not isinstance(summary, str):
        problems.append(SpecProblem(f"{ROOT}.repoSummary", "must be a string"))
    files = _items(data, "files", ("path", "content"), problems)
    components = _items(data, "components", ("id", "name"), problems)
    if problems:
        raise InvalidContext(sorted(problems, key=lambda problem: (problem.path, problem.message)))
    return ProjectContext(
        goal=goal, repo_summary=summary,
        files=[SourceFile(item["path"], item["content"]) for item in files],
        components=[Component(item["id"], item["name"]) for item in components],
    )


def goal_from_request(payload: object) -> str:
    goal = payload.get("goal") if isinstance(payload, dict) else None
    if not isinstance(goal, str) or not goal.strip():
        raise InvalidContext([SpecProblem("request_payload.goal", "must be a non-empty string")])
    return goal
