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


def share_budget(demands: list[int], budget: int) -> list[int]:
    """Equal shares with unused space redistributed; output never exceeds demand or budget."""
    allocated = [0] * len(demands)
    active = [i for i, demand in enumerate(demands) if demand > 0]
    while active and budget > 0:
        share = max(1, budget // len(active))
        for i in active:
            take = min(share, demands[i] - allocated[i], budget)
            allocated[i] += take
            budget -= take
        active = [i for i in active if allocated[i] < demands[i]]
    return allocated


def excerpt(content: str, budget: int, terms: frozenset[str]) -> tuple[str, str]:
    """A bounded contiguous section around a goal match, not a claim to parse whole functions."""
    if len(content) <= budget:
        return content, f"source lines 1-{max(1, len(content.splitlines()))} (complete)"
    suffix = " [cut off]"
    prefix = "[earlier code omitted]\n"
    if budget <= len(prefix) + len(suffix):
        return "", ""
    lines = content.splitlines(keepends=True)
    best = max(range(len(lines)), key=lambda i: relevance_score(terms, lines[i]), default=0)
    anchor = sum(len(line) for line in lines[:best]) if lines and relevance_score(terms, lines[best]) else 0
    start = max(0, anchor - (budget - len(prefix) - len(suffix)) // 3)
    boundary = content.rfind("\n", 0, start) + 1
    if start - boundary < budget // 3:
        start = boundary
    leading = prefix if start else ""
    body = content[start:start + budget - len(leading) - len(suffix)]
    first = content.count("\n", 0, start) + 1
    last = first + max(1, len(body.splitlines())) - 1
    return leading + body + suffix, f"source lines {first}-{last} (partial; other code was not shown)"
