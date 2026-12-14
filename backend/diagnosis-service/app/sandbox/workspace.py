"""One copy of the repository per variant, with that variant's recommendations applied as code.

Each variant's ranks apply in ascending order, each patch to the result of the one before, using the same
in-memory rules as the patch check (app.patches.apply_edits). Files are read and written as UTF-8 with their
line endings kept. An edit never goes through a symbolic link, so a link in the repository cannot redirect a
write outside the copy. A variant whose patches do not all apply is marked patchDidNotApply and its copy is
removed; the other variants are unaffected. The snapshot itself is never changed.
"""

import re
import shutil
from dataclasses import dataclass
from pathlib import Path, PurePosixPath

from app.patches.edits import apply_edits

READY = "ready"
PATCH_DID_NOT_APPLY = "patchDidNotApply"
_VARIANT_ID = re.compile(r"^[A-Za-z][A-Za-z0-9]{0,30}$")


@dataclass(frozen=True)
class Workspace:
    """A variant's copy: ready to build, or patchDidNotApply with `detail` saying which recommendation and why."""

    variant_id: str
    path: Path
    status: str
    detail: str | None = None


def _through_link(root: Path, parts: tuple[str, ...]) -> bool:
    current = root
    for part in parts:
        current = current / part
        if current.is_symlink():
            return True
    return False


def _read(target: Path) -> str:
    with open(target, encoding="utf-8", newline="") as handle:
        return handle.read()


def _apply(root: Path, patch: dict) -> str | None:
    """Apply one patch to the copy at `root`; the problem as plain text, or None when it applied."""
    files: dict[str, str] = {}
    for edit in patch["edits"]:
        path = edit["path"]
        parts = PurePosixPath(path).parts
        if PurePosixPath(path).is_absolute() or ".." in parts:
            return f"{path} is outside the repository"
        if _through_link(root, parts):
            return f"{path} goes through a symbolic link, so it is not edited"
        target = root.joinpath(*parts)
        if path in files or not target.exists():
            continue
        if not target.is_file():
            return f"{path} is not a file"
        try:
            files[path] = _read(target)
        except UnicodeDecodeError:
            return f"{path} is not UTF-8 text, so it is not edited"
    changed, problems = apply_edits(files, patch["edits"])
    if problems:
        return "; ".join(f"{problem.path}: {problem.message}" for problem in problems)
    for path, content in changed.items():
        if files.get(path) == content:
            continue
        target = root.joinpath(*PurePosixPath(path).parts)
        try:
            target.parent.mkdir(parents=True, exist_ok=True)
            with open(target, "w", encoding="utf-8", newline="") as handle:
                handle.write(content)
        except OSError:
            return f"{path} could not be written"
    return None


def _in_repository(patch: dict, repository_id: str | None) -> dict:
    """The patch with the benchmarked repository's "<id>/" prefix removed from its paths."""
    if not repository_id:
        return patch
    prefix = f"{repository_id}/"
    edits = [{**edit, "path": edit["path"].removeprefix(prefix)} for edit in patch["edits"]]
    return {**patch, "edits": edits}


def build_workspaces(
    snapshot: Path, variants: list[dict], patches: dict[int, dict], root: Path,
    variant_patches: dict[str, dict[int, dict]] | None = None, repository_id: str | None = None,
) -> dict[str, Workspace]:
    """A Workspace per variant (by id) under `root`, which must not exist yet.

    `variants` follow contracts/variant.schema.json; `patches` are checked RecommendationPatches by rank (a rank
    missing from it has no code change, so its variants cannot be built). `variant_patches` replaces a rank's patch
    for one variant only (a patch rebased on that variant's earlier ones, app.patches.rebase_variant_patches).
    `repository_id` is the benchmarked repository: when a project links several, the model is shown its paths as
    "<repository id>/<path>", so that prefix is removed here; an edit to another repository's files does not apply.
    """
    variant_patches = variant_patches or {}
    if root.exists():
        raise ValueError(f"{root} already exists; workspaces need a new folder")
    root.mkdir(parents=True)
    spaces: dict[str, Workspace] = {}
    for variant in variants:
        variant_id = variant["id"]
        if not _VARIANT_ID.match(variant_id):
            raise ValueError(f"unexpected variant id {variant_id!r}")
        path = root / variant_id
        shutil.copytree(snapshot, path, symlinks=True)
        problem = None
        own = variant_patches.get(variant_id, {})
        for rank in sorted(variant["recommendationRanks"]):
            patch = own.get(rank) or patches.get(rank)
            if patch is None:
                problem = f"recommendation {rank} has no code change"
                break
            issue = _apply(path, _in_repository(patch, repository_id))
            if issue:
                problem = f"recommendation {rank}: {issue}"
                break
        if problem:
            shutil.rmtree(path)
            spaces[variant_id] = Workspace(variant_id, path, PATCH_DID_NOT_APPLY, problem)
        else:
            spaces[variant_id] = Workspace(variant_id, path, READY)
    return spaces
