"""Unpacking a repository archive: everything is checked before anything is written."""

import io
import tarfile

import pytest

from app.sandbox.archive import ArchiveLimits, UnsafeArchive, safe_extract


def tarball(*members: tuple, compress: bool = True) -> bytes:
    """members: (name, kind, data_or_target) with kind file, dir, symlink, hardlink or device."""
    buffer = io.BytesIO()
    with tarfile.open(fileobj=buffer, mode="w:gz" if compress else "w") as archive:
        for name, kind, value in members:
            info = tarfile.TarInfo(name)
            if kind == "file":
                info.size = len(value)
                archive.addfile(info, io.BytesIO(value))
                continue
            info.type = {"dir": tarfile.DIRTYPE, "symlink": tarfile.SYMTYPE, "hardlink": tarfile.LNKTYPE,
                         "device": tarfile.CHRTYPE}[kind]
            if kind in ("symlink", "hardlink"):
                info.linkname = value
            archive.addfile(info)
    return buffer.getvalue()


REPO = (("shop-abc123/", "dir", None), ("shop-abc123/app/", "dir", None),
        ("shop-abc123/app/orders.py", "file", b"print('orders')\n"), ("shop-abc123/Dockerfile", "file", b"FROM x\n"))


def test_a_github_tarball_is_unpacked_without_its_top_folder(tmp_path):
    root = safe_extract(tarball(*REPO), tmp_path / "snapshot")

    assert root == tmp_path / "snapshot"
    assert (root / "app" / "orders.py").read_bytes() == b"print('orders')\n"
    assert (root / "Dockerfile").is_file()


def test_an_archive_without_one_top_folder_is_unpacked_as_it_is(tmp_path):
    root = safe_extract(tarball(("a.py", "file", b"a"), ("lib/b.py", "file", b"b")), tmp_path / "snapshot")

    assert sorted(p.relative_to(root).as_posix() for p in root.rglob("*") if p.is_file()) == ["a.py", "lib/b.py"]


def test_a_link_that_stays_inside_the_repository_is_kept(tmp_path):
    root = safe_extract(tarball(*REPO, ("shop-abc123/current.py", "symlink", "app/orders.py")), tmp_path / "s")

    assert (root / "current.py").is_symlink()
    assert (root / "current.py").read_bytes() == b"print('orders')\n"


@pytest.mark.parametrize("member, reason", [
    (("/etc/cron.d/evil", "file", b"x"), "absolute path"),
    (("../evil.py", "file", b"x"), "goes outside"),
    (("shop-abc123/app/../../../evil.py", "file", b"x"), "goes outside"),
    (("shop-abc123/etc", "symlink", "/etc"), "link"),
    (("shop-abc123/up", "symlink", "../../outside"), "link"),
    (("shop-abc123/hard", "hardlink", "../../etc/passwd"), "link"),
    (("shop-abc123/tty", "device", None), "not a regular file"),
], ids=["absolute", "parent", "parent inside the path", "link to /etc", "link upwards", "hard link outside",
        "device"])
def test_an_entry_that_could_escape_or_is_not_plain_is_refused_before_anything_is_written(tmp_path, member, reason):
    dest = tmp_path / "snapshot"

    with pytest.raises(UnsafeArchive, match=reason):
        safe_extract(tarball(*REPO, member), dest)

    assert list(tmp_path.iterdir()) == []  # refused by the scan: not even the folder was made


def test_a_backslash_in_a_path_is_refused(tmp_path):
    with pytest.raises(UnsafeArchive, match="backslash"):
        safe_extract(tarball(*REPO, ("shop-abc123/..\\evil.py", "file", b"x")), tmp_path / "s")


def test_a_chain_of_links_that_leads_outside_is_refused_and_everything_is_removed(tmp_path):
    # Each link looks inside on its own: sub/up points at the repository root, and escape climbs from there.
    dest = tmp_path / "snapshot"
    chain = (("shop-abc123/sub/", "dir", None), ("shop-abc123/sub/up", "symlink", ".."),
             ("shop-abc123/escape", "symlink", "sub/up/../.."))

    with pytest.raises(UnsafeArchive, match="link 'escape' points outside"):
        safe_extract(tarball(*REPO, *chain), dest)

    assert dest.exists() and not any(dest.iterdir())


def test_a_hard_link_to_a_file_becomes_a_plain_copy(tmp_path):
    root = safe_extract(tarball(*REPO, ("shop-abc123/copy.py", "hardlink", "shop-abc123/app/orders.py")),
                        tmp_path / "s")

    assert not (root / "copy.py").is_symlink()
    assert (root / "copy.py").read_bytes() == b"print('orders')\n"


def test_too_many_files_is_refused(tmp_path):
    with pytest.raises(UnsafeArchive, match="more than 3 files"):
        safe_extract(tarball(*REPO, ("shop-abc123/x.py", "file", b"x"), ("shop-abc123/y.py", "file", b"y")),
                     tmp_path / "s", ArchiveLimits(max_files=3))


def test_too_much_unpacked_data_is_refused(tmp_path):
    with pytest.raises(UnsafeArchive, match="more than 20 bytes"):
        safe_extract(tarball(*REPO, ("shop-abc123/big.bin", "file", b"0" * 21)), tmp_path / "s",
                     ArchiveLimits(max_extracted_bytes=20))


def test_too_large_a_download_is_refused(tmp_path):
    data = tarball(*REPO)

    with pytest.raises(UnsafeArchive, match="larger than 10 bytes"):
        safe_extract(data, tmp_path / "s", ArchiveLimits(max_compressed_bytes=10))


@pytest.mark.parametrize("data", [b"", b"not an archive", tarball(*REPO, compress=False)],
                         ids=["empty", "garbage", "plain tar"])
def test_anything_but_a_gzip_tar_is_refused(tmp_path, data):
    with pytest.raises(UnsafeArchive, match="not a gzip-compressed tar archive"):
        safe_extract(data, tmp_path / "s")


def test_an_archive_with_no_files_is_refused(tmp_path):
    with pytest.raises(UnsafeArchive, match="no files"):
        safe_extract(tarball(("shop-abc123/", "dir", None)), tmp_path / "s")


def test_the_destination_must_not_already_hold_files(tmp_path):
    dest = tmp_path / "s"
    dest.mkdir()
    (dest / "old.py").write_text("x")

    with pytest.raises(ValueError, match="empty"):
        safe_extract(tarball(*REPO), dest)
