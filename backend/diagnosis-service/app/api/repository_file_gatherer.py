"""Gather the repository files a diagnosis can read, within budgets.

Given the Project Service context, a file source and a budget, list each linked repository (asking the source
for them unless the context already lists them), pick the files most likely to matter (implementation first,
taking turns across component source folders), read them in batches and return them with plain-language
warnings. It never raises: a repository that cannot be read becomes a warning and the diagnosis goes on with
whatever was read.

No HTTP here. The source is an interface; the Repository Integration Service client implements it.
"""

import asyncio
import logging
from dataclasses import dataclass, field
from itertools import zip_longest
from pathlib import PurePosixPath
from time import monotonic
from typing import Awaitable, Callable, Optional, Protocol, TypeVar

from app.api.repository_files import is_setup_file, select_files, under_folder, usable_path
from app.api.secret_redaction import redact_secrets
from app.recommendations.source_selection import goal_terms, relevance_score, source_folder

logger = logging.getLogger(__name__)

SUPPORTED_PROVIDERS = frozenset({"github", "bitbucket"})
READ_BATCH_SIZE = 20  # the Repository Integration Service refuses more paths than this in one read
MAX_FILE_BYTES = 100 * 1024  # the Repository Integration Service skips larger files, so they are never requested
MAX_SETUP_FILES = 10  # read instead of code when no component names a source folder
CODE_EXTENSIONS = frozenset({
    ".py", ".java", ".kt", ".kts", ".scala", ".ts", ".tsx", ".js", ".jsx", ".mjs", ".cjs",
    ".go", ".rs", ".cs", ".rb", ".php", ".c", ".h", ".cpp", ".hpp", ".swift",
    ".vue", ".svelte", ".sql", ".sh",
})
SUPPORT_FOLDERS = frozenset({
    "test", "tests", "__tests__", "fixtures", "docs", "doc", "examples", "config", "configuration",
    "migrations", "migration", "environments", "assets", "static",
})
RUNTIME_FOLDERS = frozenset({
    "service", "services", "controller", "controllers", "repository", "repositories", "filter",
    "filters", "middleware", "jobs", "handlers",
})

CREDENTIAL_UNAVAILABLE = "credential_unavailable"
NOT_FOUND = "not_found"
PROVIDER_FAILED = "provider_failed"  # GitHub or Bitbucket failed for this repository
NOT_READABLE = "not_readable"  # this repository's files were refused, for a reason we cannot tell
UNAVAILABLE = "unavailable"
NOT_CONFIGURED = "not_configured"

T = TypeVar("T")


class FileSourceError(Exception):
    """A file source could not answer; `kind` is one of the constants above."""

    def __init__(self, kind: str) -> None:
        super().__init__(kind)
        self.kind = kind


@dataclass(frozen=True)
class ListedFile:
    path: str
    size: int


@dataclass(frozen=True)
class FileListing:
    files: list[ListedFile]
    truncated: bool = False


@dataclass(frozen=True)
class FileContents:
    files: dict[str, str]  # path -> text
    skipped: dict[str, str]  # path -> why it was left out


class RepositoryFileSource(Protocol):
    async def list_repositories(self, project_id: str, owner_id: str) -> list[dict]: ...

    async def list_files(
        self, project_id: str, repository_id: str, owner_id: str, ref: Optional[str] = None
    ) -> FileListing: ...

    async def read_files(
        self, project_id: str, repository_id: str, owner_id: str, paths: list[str], ref: Optional[str] = None
    ) -> FileContents: ...


@dataclass(frozen=True)
class FetchBudget:
    max_files: int = 40
    max_seconds: float = 60.0
    max_repositories: int = 3


@dataclass(frozen=True)
class GatheredFiles:
    files: list[dict]  # [{"path", "content"}], ready for analysis_context.files
    warnings: list[str]
    files_read: list[dict] = field(default_factory=list)  # [{"repositoryId", "paths"}], paths only, kept for good


class _OutOfTime(Exception):
    pass


async def _within(deadline: float, call: Callable[[], Awaitable[T]]) -> T:
    """Run a source call, giving up when the shared deadline passes (even if the call hangs)."""
    remaining = deadline - monotonic()
    if remaining <= 0:
        raise _OutOfTime
    try:
        return await asyncio.wait_for(call(), remaining)
    except asyncio.TimeoutError:
        raise _OutOfTime from None


def _clean(text: object, limit: int = 80) -> str:
    """User-supplied text for a warning: printable, one line, no quotes or angle brackets."""
    printable = "".join(c if c.isprintable() else " " for c in str(text))
    return " ".join(printable.translate({ord(c): " " for c in "<>\"'"}).split())[:limit] or "repository"


def _files(count: int) -> str:
    return f"{count} file" if count == 1 else f"{count} files"


def _dicts(value: object) -> list[dict]:
    return [item for item in value if isinstance(item, dict)] if isinstance(value, list) else []


def _repositories_to_read(context: dict, budget: FetchBudget, warnings: list[str]) -> list[dict]:
    """Repositories that components point at first, then the rest; supported providers only."""
    repositories = [r for r in _dicts(context.get("repositories")) if isinstance(r.get("id"), str)]
    referenced = [c.get("repositoryId") for c in _dicts(context.get("components"))]
    rank = {}
    for repository_id in referenced:
        rank.setdefault(repository_id, len(rank))
    ordered = sorted(repositories, key=lambda r: rank.get(r["id"], len(rank)))  # stable for the rest

    chosen = []
    for repository in ordered:
        name = _clean(repository.get("name"))
        provider = str(repository.get("provider") or "").lower()
        if provider not in SUPPORTED_PROVIDERS:
            warnings.append(
                f'The repository "{name}" is hosted on {_clean(provider or "an unknown provider")}, '
                "which is not supported yet, so its files were not read."
            )
        elif len(chosen) >= budget.max_repositories:
            warnings.append(f"Only the first {budget.max_repositories} repositories were read.")
            break
        else:
            chosen.append(repository)
    return chosen


def _folder(value: object) -> str | None:
    """A component's source folder as a plain relative path; None when it does not narrow anything."""
    return source_folder(value)


def _source_folders(context: dict, repository_id: str) -> list[str]:
    folders = (_folder(c.get("sourcePath")) for c in _dicts(context.get("components"))
               if c.get("repositoryId") == repository_id)
    return list(dict.fromkeys(folder for folder in folders if folder))


def _file_priority(path: str, folder: str) -> int:
    """Runtime handlers, then other code, then supporting files; none are excluded."""
    relative = PurePosixPath(path.lstrip("/")).relative_to(folder)
    name = relative.name.lower()
    supporting = (
        any(part.lower() in SUPPORT_FOLDERS for part in relative.parts[:-1])
        or name.startswith("test_") or name.endswith(("_test.py", "_test.go"))
        or ".spec." in name or ".test." in name
        or name.endswith(("test.java", "tests.java"))
        or name in {"__init__.py", "conftest.py", "setup.py", "package-info.java", "module-info.java"}
        or name in {"config.py", "main.py", "health.py", "main.ts", "main.js"}
        or name.endswith(("application.java", "config.java", "configuration.java"))
        or ".config." in name
    )
    if relative.suffix.lower() not in CODE_EXTENSIONS or supporting:
        return 2
    runtime = (
        any(part.lower() in RUNTIME_FOLDERS for part in relative.parts[:-1])
        or name in {"routes.py", "runner.py", "pipeline.py", "project_service.py", "repository_file_gatherer.py"}
        or name.endswith((".effects.ts", ".reducer.ts", ".routes.ts"))
    )
    return 0 if runtime else 1


def _pick(listing: FileListing, folders: list[str], goal: str = "") -> tuple[list[ListedFile], int]:
    """Implementation first, balanced across component folders, plus the count of oversized files.

    With component source folders: just the files inside them (tests and docs included, they explain the
    code). Without any: just the root-level project setup files, a few files that describe the stack.
    """
    usable = [f for f in listing.files if usable_path(f.path) and f.size > 0]
    if folders:
        wanted = [f for f in usable if any(under_folder(f.path.lstrip("/"), folder) for folder in folders)]
    else:
        wanted = sorted((f for f in usable if is_setup_file(f.path)), key=lambda f: f.path)[:MAX_SETUP_FILES]
    too_large = sum(1 for f in wanted if f.size > MAX_FILE_BYTES)
    readable = sorted((f for f in wanted if f.size <= MAX_FILE_BYTES), key=lambda f: (f.path.count("/"), f.path))
    if not folders:
        return readable, too_large

    # Assign overlapping paths to their most specific component exactly once. Within each priority
    # take one file per component before taking its next, so a large service cannot monopolize the cap.
    groups = {folder: {0: [], 1: [], 2: []} for folder in folders}
    for item in readable:
        folder = max((f for f in folders if under_folder(item.path.lstrip("/"), f)), key=len)
        groups[folder][_file_priority(item.path, folder)].append(item)
    terms = goal_terms(goal)
    for group in groups.values():
        for items in group.values():
            items.sort(key=lambda item: (-relevance_score(terms, item.path), item.path.count("/"), item.path))
    ordered = []
    for priority in (0, 1, 2):
        for row in zip_longest(*(group[priority] for group in groups.values())):
            ordered.extend(item for item in row if item is not None)
    return ordered, too_large


_WARNINGS = {
    CREDENTIAL_UNAVAILABLE: 'Files from "{name}" were not read because its connection needs to be set up again. '
    "Reconnect the repository and run a new diagnosis.",
    NOT_FOUND: 'The repository "{name}" could not be found, so its files were not read.',
    PROVIDER_FAILED: 'Files from "{name}" could not be read because its hosting provider (GitHub or Bitbucket) '
    "did not answer, so the analysis continues without them.",
    NOT_READABLE: 'Files from "{name}" could not be read, so the analysis continues without them.',
    UNAVAILABLE: "Repository files could not be read right now because the service is unavailable, "
    "so the analysis uses project details only.",
    NOT_CONFIGURED: "Reading repository files is not set up on this server, "
    "so the analysis uses project details only.",
}
_STOP_ALL = frozenset({UNAVAILABLE, NOT_CONFIGURED})  # every later repository would fail the same way
_LISTING_WARNINGS = {NOT_CONFIGURED: _WARNINGS[NOT_CONFIGURED], UNAVAILABLE: _WARNINGS[UNAVAILABLE]}
LISTING_FAILED = "The project's linked repositories could not be listed, so the analysis uses project details only."


async def gather_repository_files(
    context: object,
    source: RepositoryFileSource,
    project_id: str,
    owner_id: str,
    budget: FetchBudget = FetchBudget(),
    *, goal: str = "", refs: Optional[dict[str, str]] = None,
) -> GatheredFiles:
    """`refs` maps a repository id to the branch, tag or commit to read it at (the one being benchmarked), so
    the model sees the code that is measured; any other repository is read on its linked branch."""
    candidates: list[dict] = []
    warnings: list[str] = []
    origins: dict[str, tuple[str, str]] = {}  # path as returned -> (repository id, path in the repository)
    try:
        await _gather(context, source, project_id, owner_id, budget, candidates, warnings, origins, goal, refs or {})
    except Exception:  # file reading must never break a diagnosis
        logger.exception("Reading repository files failed unexpectedly")
        warnings.append("Repository files could not be read, so the analysis uses project details only.")
    files = select_files(candidates, [])
    if not files and not warnings:
        warnings.append("No readable source files were found, so the analysis uses project details only.")
    read: dict[str, list[str]] = {}
    for item in files:
        repository_id, path = origins[item["path"]]
        read.setdefault(repository_id, []).append(path)
    files_read = [{"repositoryId": repository_id, "paths": paths} for repository_id, paths in read.items()]
    return GatheredFiles(files=files, warnings=list(dict.fromkeys(warnings)), files_read=files_read)


async def _gather(
    context: object,
    source: RepositoryFileSource,
    project_id: str,
    owner_id: str,
    budget: FetchBudget,
    candidates: list[dict],
    warnings: list[str],
    origins: dict[str, tuple[str, str]],
    goal: str = "",
    refs: Optional[dict[str, str]] = None,
) -> None:
    refs = refs or {}
    context = context if isinstance(context, dict) else {}
    deadline = monotonic() + budget.max_seconds
    if "repositories" not in context:
        # Project Service's context no longer lists repositories (SCRUM-115), so ask the source for them.
        try:
            linked = await _within(deadline, lambda: source.list_repositories(project_id, owner_id))
        except FileSourceError as error:
            warnings.append(_LISTING_WARNINGS.get(error.kind, LISTING_FAILED))
            return
        except _OutOfTime:
            warnings.append(
                f"Stopped reading repository files after {budget.max_seconds:g} seconds, "
                "so the analysis uses project details only."
            )
            return
        context = dict(context, repositories=linked)
    repositories = _repositories_to_read(context, budget, warnings)
    if not repositories and not warnings:
        warnings.append("The project has no linked repository, so the analysis uses project details only.")
        return

    prefix_with_id = len(repositories) > 1  # paths from different repositories could clash
    requested = 0
    unusable = 0
    redacted_files = 0
    try:
        for repository in repositories:
            name = _clean(repository.get("name"))
            if requested >= budget.max_files:
                warnings.append(f"Stopped after {_files(budget.max_files)}; the analysis uses the files read so far.")
                break
            try:
                at = {"ref": refs[repository["id"]]} if refs.get(repository["id"]) else {}
                listing = await _within(
                    deadline, lambda r=repository, at=at: source.list_files(project_id, r["id"], owner_id, **at)
                )
                if listing.truncated:
                    warnings.append(f'"{name}" has more files than could be listed, so some were not considered.')
                folders = _source_folders(context, repository["id"])
                if not folders:
                    warnings.append(
                        f'Only the project setup files of "{name}" were read because none of its components '
                        "has a source folder. Set a source folder on a component to include its code."
                    )
                picked, too_large = _pick(listing, folders, goal)
                if too_large:
                    why = "was not read because it is" if too_large == 1 else "were not read because they are"
                    warnings.append(f'{_files(too_large)} in "{name}" {why} over 100 KB.')
                chosen = picked[: budget.max_files - requested]
                if len(chosen) < len(picked):
                    warnings.append(
                        f"Stopped after {_files(budget.max_files)}; the analysis uses the files read so far."
                    )
                for start in range(0, len(chosen), READ_BATCH_SIZE):
                    batch = [f.path for f in chosen[start : start + READ_BATCH_SIZE]]
                    contents = await _within(
                        deadline,
                        lambda r=repository, b=batch, at=at: source.read_files(project_id, r["id"], owner_id, b, **at),
                    )
                    requested += len(batch)
                    unusable += len(contents.skipped)
                    # Provider maps need not preserve request order. Keep our selection priority in
                    # the stored context and the prompt, and never accept an unrequested path.
                    for path in batch:
                        if path not in contents.files:
                            continue
                        text = contents.files[path]
                        text, redactions = redact_secrets(text)
                        redacted_files += 1 if redactions else 0
                        prefix = f"{_clean(repository['id'], 64)}/" if prefix_with_id else ""
                        candidates.append({"path": prefix + path, "content": text})
                        origins.setdefault(prefix + path, (repository["id"], path))
            except FileSourceError as error:
                warnings.append(_WARNINGS.get(error.kind, _WARNINGS[UNAVAILABLE]).format(name=name))
                if error.kind in _STOP_ALL:
                    break
    except _OutOfTime:
        stopped = f"Stopped reading repository files after {budget.max_seconds:g} seconds"
        if candidates:
            warnings.append(f"{stopped}; the analysis uses the {_files(len(candidates))} read so far.")
        else:
            warnings.append(f"{stopped}, so the analysis uses project details only.")
    if unusable:
        warnings.append(f"{_files(unusable)} could not be used (too large, not text, or missing).")
    if redacted_files:
        warnings.append(f"Possible secrets were removed from {_files(redacted_files)} before analysis.")
