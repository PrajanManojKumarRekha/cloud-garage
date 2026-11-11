"""Deterministic relevance hints; no model calls and no execution of repository code."""

import re

_STOP = frozenset("the and for with from this that code source files project actual find using across improve performance bottleneck bottlenecks explain shown function class recommendation recommendations".split())
_TOPICS = (
    {"database", "query", "queries", "sql", "repository", "jdbc", "storage", "postgres", "index"},
    {"network", "http", "client", "gateway", "request", "connection", "pool", "timeout"},
    {"job", "worker", "queue", "retry", "runner", "pipeline"},
    {"frontend", "browser", "render", "component", "effect", "reducer"},
)


def _words(text: str) -> set[str]:
    text = re.sub(r"([a-z])([A-Z])", r"\1 \2", text)
    return {w for w in re.findall(r"[a-z]+", text.lower()) if len(w) >= 3}


def goal_terms(goal: str) -> frozenset[str]:
    words = _words(goal[:4000]) - _STOP
    expanded = set(words)
    for topic in _TOPICS:
        if words & topic:
            expanded.update(topic)
    return frozenset(expanded)


def relevance_score(terms: frozenset[str], text: str) -> int:
    return len(terms & _words(text))


def source_folder(value: object) -> str | None:
    if not isinstance(value, str):
        return None
    folder = value.strip()
    while folder.startswith("./"):
        folder = folder[2:]
    folder = folder.strip("/")
    return folder if folder and folder != "." else None
