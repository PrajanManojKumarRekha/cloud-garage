"""Summarise the code changes each variant was built with, without keeping any of the code.

For every (variant, recommendation rank) the patch actually used is described by file: how many edits touched it
and how many lines they added and removed. A variant's own rebased patch is used where there is one (`rebased`
is then true), as in app.sandbox.workspace. Only counts and paths leave this module; `search`, `replace` and
`create` text is read to count lines and is never copied.
"""


def _lines(text: str) -> int:
    return len(text.splitlines())


def _files(edits: list[dict]) -> list[dict]:
    """One entry per file in first-edited order, combining that file's edits."""
    files: dict[str, dict] = {}
    for edit in edits:
        entry = files.setdefault(edit["path"], {"path": edit["path"], "edits": 0, "linesAdded": 0, "linesRemoved": 0})
        entry["edits"] += 1
        if "create" in edit:
            entry["linesAdded"] += _lines(edit["create"])
        else:
            entry["linesAdded"] += _lines(edit["replace"])
            entry["linesRemoved"] += _lines(edit["search"])
    return list(files.values())


def summarize_variant_changes(
    variants: list[dict], patches: dict[int, dict], rebased: dict[str, dict[int, dict]] | None = None,
) -> list[dict]:
    """Rows `{variantId, rank, rebased, files}` in variant then rank order. A rank with no patch gets no row."""
    rebased = rebased or {}
    rows = []
    for variant in variants:
        own = rebased.get(variant["id"], {})
        for rank in sorted(variant["recommendationRanks"]):
            patch = own.get(rank)
            used_rebased = patch is not None
            patch = patch or patches.get(rank)
            if patch is None:
                continue
            rows.append({"variantId": variant["id"], "rank": rank, "rebased": used_rebased,
                         "files": _files(patch["edits"])})
    return rows
