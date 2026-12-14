"""Unpack a repository archive (a .tar.gz, as GitHub and Bitbucket serve them) without trusting it.

Every entry is checked before anything is written: no absolute paths, nothing through "..", no device files,
and links must point inside the repository. The scan stops as soon as a limit is passed, so an archive that
unpacks to far more than it claims is not unpacked in full. Hard links become plain copies, and symbolic links
are created last and checked again by their real target, so no file is ever written through a link and a chain
of links cannot lead outside. A single top folder (GitHub's "owner-repo-sha/") is removed.
"""

import gzip
import io
import os
import posixpath
import shutil
import tarfile
import zlib
from dataclasses import dataclass
from pathlib import Path

CHUNK_BYTES = 1024 * 1024
GZIP_MAGIC = b"\x1f\x8b"
NOT_AN_ARCHIVE = "the download is not a gzip-compressed tar archive"


@dataclass(frozen=True)
class ArchiveSnapshot:
    """A downloaded repository archive and where it came from. The commit, ref and provider are as the Repository
    Integration Service reported them, and are None when it did not say (an older version of it)."""

    data: bytes
    commit_sha: str | None = None
    resolved_ref: str | None = None
    provider: str | None = None


@dataclass(frozen=True)
class ArchiveLimits:
    max_compressed_bytes: int = 50 * 1024 * 1024
    max_extracted_bytes: int = 200 * 1024 * 1024
    max_files: int = 20_000


class UnsafeArchive(Exception):
    """The archive cannot be unpacked safely; the message says why. Nothing it holds was written."""


def _check_name(name: str) -> str:
    """The entry's path, normalised; refused when absolute or leading outside."""
    if name.startswith("/") or name.startswith("\\") or (len(name) > 1 and name[1] == ":"):
        raise UnsafeArchive(f"the entry {name!r} has an absolute path")
    if "\\" in name:
        raise UnsafeArchive(f"the entry {name!r} has a backslash in its path")
    normal = posixpath.normpath(name)
    if normal == "." or normal.startswith(".."):
        raise UnsafeArchive(f"the entry {name!r} goes outside the repository")
    return normal


def _check_link(member: tarfile.TarInfo, name: str) -> None:
    target = member.linkname
    # A symbolic link is relative to its own folder; a hard link names another entry of the archive.
    base = posixpath.dirname(name) if member.issym() else ""
    resolved = posixpath.normpath(posixpath.join(base, target))
    if not target or target.startswith("/") or resolved == ".." or resolved.startswith("../"):
        raise UnsafeArchive(f"the link {name!r} points outside the repository")


def _scan(archive: tarfile.TarFile, limits: ArchiveLimits) -> list[tuple[tarfile.TarInfo, str]]:
    entries: list[tuple[tarfile.TarInfo, str]] = []
    files = 0
    total = 0
    for member in archive:
        name = _check_name(member.name)
        if member.issym() or member.islnk():
            _check_link(member, name)
        elif member.isfile():
            files += 1
            total += member.size
            if files > limits.max_files:
                raise UnsafeArchive(f"the archive has more than {limits.max_files} files")
            if total > limits.max_extracted_bytes:
                raise UnsafeArchive(f"the archive unpacks to more than {limits.max_extracted_bytes} bytes")
        elif not member.isdir():
            raise UnsafeArchive(f"the entry {name!r} is not a regular file, folder or link")
        entries.append((member, name))
    if files == 0:
        raise UnsafeArchive("the archive has no files")
    return entries


def _top_folder(entries: list[tuple[tarfile.TarInfo, str]]) -> str | None:
    """The one folder everything sits in, if there is one."""
    tops = {name.split("/", 1)[0] for _, name in entries}
    if len(tops) != 1:
        return None
    top = tops.pop()
    nested = all(name == top and member.isdir() or name.startswith(top + "/") for member, name in entries)
    return top if nested else None


def _strip(name: str, top: str | None) -> str | None:
    if top is None:
        return name
    return None if name == top else name[len(top) + 1:]


def _write_file(archive: tarfile.TarFile, member: tarfile.TarInfo, target: Path) -> None:
    """Copy one file out in chunks. tarfile reads exactly the size the scan already counted."""
    source = archive.extractfile(member)
    with open(target, "xb") as out:
        while chunk := source.read(CHUNK_BYTES):
            out.write(chunk)
    os.chmod(target, 0o755 if member.mode & 0o111 else 0o644)


def _unpack(archive, entries, top, dest: Path) -> None:
    paths: dict[str, Path] = {}
    links: list[tuple[str, Path]] = []
    for member, name in entries:
        relative = _strip(name, top)
        if relative is None:
            continue
        if relative in paths:
            raise UnsafeArchive(f"the entry {name!r} appears more than once")
        target = dest / relative
        paths[relative] = target
        if member.isdir():
            target.mkdir(parents=True, exist_ok=True)
        elif member.issym():
            links.append((member.linkname, target))
        elif member.islnk():
            original = paths.get(_strip(posixpath.normpath(member.linkname), top) or "")
            if original is None or not original.is_file():
                raise UnsafeArchive(f"the link {name!r} points to an entry that is not an earlier file")
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(original, target)
        else:
            target.parent.mkdir(parents=True, exist_ok=True)
            _write_file(archive, member, target)
    real_dest = dest.resolve()
    for link_target, path in links:  # last, so nothing is written through a link
        path.parent.mkdir(parents=True, exist_ok=True)
        os.symlink(link_target, path)
    for _, path in links:
        real = Path(os.path.realpath(path))
        if real != real_dest and real_dest not in real.parents:
            raise UnsafeArchive(f"the link {path.relative_to(dest).as_posix()!r} points outside the repository")


def safe_extract(data: bytes, dest: Path, limits: ArchiveLimits = ArchiveLimits()) -> Path:
    """Unpack `data` into `dest` (new or empty) and return the repository's root folder.

    Raises UnsafeArchive, with nothing left in `dest`, when the archive is too large, not a gzip tar, or holds an
    entry that is absolute, leads outside, is a device or other special file, or is a link pointing outside.
    """
    if dest.exists() and any(dest.iterdir()):
        raise ValueError(f"{dest} must be empty")
    if len(data) > limits.max_compressed_bytes:
        raise UnsafeArchive(f"the archive is larger than {limits.max_compressed_bytes} bytes")
    if not data.startswith(GZIP_MAGIC):
        raise UnsafeArchive(NOT_AN_ARCHIVE)
    try:
        with tarfile.open(fileobj=io.BytesIO(data), mode="r:gz") as archive:
            entries = _scan(archive, limits)
            dest.mkdir(parents=True, exist_ok=True)
            try:
                _unpack(archive, entries, _top_folder(entries), dest)
            except BaseException:
                shutil.rmtree(dest, ignore_errors=True)
                dest.mkdir(parents=True, exist_ok=True)
                raise
    except (tarfile.TarError, EOFError, zlib.error, gzip.BadGzipFile) as error:
        raise UnsafeArchive(NOT_AN_ARCHIVE) from error
    return dest
