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


def _usable(candidate: object) -> bool:
    if not isinstance(candidate, dict):
        return False
    path, content = candidate.get("path"), candidate.get("content")
    if not isinstance(path, str) or not isinstance(content, str) or not path.strip():
        return False
    if not content.strip() or "\0" in content:
        return False
    parts = path.strip("/").split("/")
    if any(part in SKIPPED_FOLDERS for part in parts[:-1]):
        return False
    return not any(parts[-1].lower().endswith(extension) for extension in SKIPPED_EXTENSIONS)


def _under(path: str, folder: str) -> bool:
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
    return sorted(usable, key=lambda item: 0 if any(_under(item["path"].lstrip("/"), folder)
                                                    for folder in source_paths) else 1)
