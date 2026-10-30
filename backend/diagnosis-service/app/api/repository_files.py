"""Choose which repository files go into `analysis_context.files`.

Takes candidate files (`{"path", "content"}`), drops the ones a model cannot use and puts files under
the components' source paths first. It does not cut or drop files for size: the prompt builder
(app/recommendations/prompting.py) clips long files, enforces the total budget and tells the model
which files it was not shown, and it can only do that for files it receives. No network: fetching
comes later.
"""

SKIPPED_FOLDERS = frozenset({
    ".git", "node_modules", "dist", "build", "target", "out", "venv", ".venv", "__pycache__",
    ".idea", ".gradle", "vendor", ".next", "coverage",
})
SKIPPED_EXTENSIONS = frozenset({
    ".png", ".jpg", ".jpeg", ".gif", ".ico", ".svg", ".pdf", ".zip", ".gz", ".jar", ".class",
    ".exe", ".bin", ".woff", ".woff2", ".ttf", ".lock", ".map",
})


def usable_path(path: object) -> bool:
    """Whether a file at this path could be source code worth reading (judged by its path alone)."""
    if not isinstance(path, str) or not path.strip():
        return False
    parts = path.strip("/").split("/")
    if any(part in SKIPPED_FOLDERS for part in parts[:-1]):
        return False
    return not any(parts[-1].lower().endswith(extension) for extension in SKIPPED_EXTENSIONS)


def _usable(candidate: object) -> bool:
    if not isinstance(candidate, dict):
        return False
    path, content = candidate.get("path"), candidate.get("content")
    if not usable_path(path) or not isinstance(content, str):
        return False
    return bool(content.strip()) and "\0" not in content


def under_folder(path: str, folder: str) -> bool:
    """Whether `path` is the folder itself or inside it; whole folder names only."""
    folder = folder.strip().strip("/")
    return bool(folder) and (path == folder or path.startswith(folder + "/"))


def select_files(candidates: list, source_paths: list[str]) -> list[dict]:
    """Return `[{"path", "content"}]` ready for `analysis_context.files`; `[]` means no files.

    Content is passed through unchanged. The prompt builder keeps files in this order and leaves out
    every file after the first one that does not fit, so the order is the priority.
    """
    seen: set[str] = set()
    usable = []
    for candidate in candidates:
        if _usable(candidate) and candidate["path"] not in seen:
            seen.add(candidate["path"])
            usable.append({"path": candidate["path"], "content": candidate["content"]})
    # sorted() is stable, so files with the same priority keep the order they were given.
    return sorted(usable, key=lambda item: 0 if any(under_folder(item["path"].lstrip("/"), folder)
                                                    for folder in source_paths) else 1)
