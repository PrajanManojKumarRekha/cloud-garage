"""Choose which repository files go into `analysis_context.files`.

Takes candidate files (`{"path", "content"}`), drops the ones a model cannot use and puts files under
the components' source paths first. It does not cut or drop files for size: the prompt builder
(app/recommendations/prompting.py) clips long files, enforces the total budget and tells the model
which files it was not shown, and it can only do that for files it receives. No network: fetching
comes later.
"""

import os

SKIPPED_FOLDERS = frozenset({
    ".git", "node_modules", "dist", "build", "target", "out", "venv", ".venv", "__pycache__",
    ".idea", ".gradle", "vendor", ".next", "coverage",
})
SKIPPED_EXTENSIONS = frozenset({
    ".png", ".jpg", ".jpeg", ".gif", ".ico", ".svg", ".pdf", ".zip", ".gz", ".jar", ".class",
    ".exe", ".bin", ".woff", ".woff2", ".ttf", ".lock", ".map",
})

# Files that usually hold credentials are never requested. Templates such as .env.example are fine.
SECRET_EXTENSIONS = (".pem", ".key", ".p12", ".pfx", ".jks", ".keystore", ".tfstate", ".tfvars", ".secret", ".secrets")
SECRET_NAMES = frozenset({".npmrc", ".pypirc", ".netrc", ".htpasswd"})
SECRET_KEY_PREFIXES = ("id_rsa", "id_dsa", "id_ecdsa", "id_ed25519")
SECRET_STEMS = frozenset({"secrets", "secret", "credentials", "credential"})
SECRET_STEM_EXTENSIONS = frozenset({"", ".json", ".yml", ".yaml", ".xml", ".properties", ".ini", ".toml", ".txt"})
TEMPLATE_SUFFIXES = (".example", ".sample", ".template", ".dist")

# A project with no component source folder is described by a few root-level files instead of its code.
SETUP_FILE_NAMES = frozenset({
    "package.json", "pom.xml", "build.gradle", "build.gradle.kts", "settings.gradle", "settings.gradle.kts",
    "pyproject.toml", "setup.py", "go.mod", "cargo.toml", "gemfile", "composer.json", "dockerfile", "makefile",
})


def looks_like_secret_file(name: str) -> bool:
    """Whether a file name suggests credentials (keys, .env files, state files). Templates do not."""
    name = name.lower()
    if name.endswith(TEMPLATE_SUFFIXES):
        return False
    if name == ".env" or name.startswith(".env.") or name in SECRET_NAMES:
        return True
    if name.startswith(SECRET_KEY_PREFIXES) or name.endswith(SECRET_EXTENSIONS):
        return True
    stem, extension = os.path.splitext(name)
    return stem in SECRET_STEMS and extension in SECRET_STEM_EXTENSIONS


def usable_path(path: object) -> bool:
    """Whether a file at this path could be source code worth reading (judged by its path alone)."""
    if not isinstance(path, str) or not path.strip():
        return False
    parts = path.strip("/").split("/")
    if any(part in SKIPPED_FOLDERS for part in parts[:-1]):
        return False
    name = parts[-1]
    if looks_like_secret_file(name):
        return False
    return not any(name.lower().endswith(extension) for extension in SKIPPED_EXTENSIONS)


def is_setup_file(path: str) -> bool:
    """A root-level file that describes how the project is built or run (README, manifests, Dockerfile)."""
    path = path.strip("/")
    if "/" in path:
        return False
    name = path.lower()
    return (
        name in SETUP_FILE_NAMES
        or name.startswith("readme")
        or (name.startswith("requirements") and name.endswith(".txt"))
        or (name.startswith("docker-compose") and name.endswith((".yml", ".yaml")))
    )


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
