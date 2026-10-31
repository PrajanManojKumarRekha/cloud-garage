"""Apply a recommendation's exact edits to the files the model was shown. Pure: no disk, no model.

A replace edit swaps the one place `search` appears for `replace`; a create edit adds a new file. Edits apply
in order, so a later edit sees an earlier one. Every problem is reported, and files are only returned when
there are none, so a half-applied patch can never be used.
"""

from app.spec.validation import SpecProblem


def apply_edits(files: dict[str, str], edits: list[dict]) -> tuple[dict[str, str] | None, list[SpecProblem]]:
    """The files after the edits and no problems, or None and every problem. `files` is never changed."""
    current = dict(files)
    problems: list[SpecProblem] = []
    for index, edit in enumerate(edits):
        path = edit["path"]
        if "create" in edit:
            if path in current:
                problems.append(SpecProblem(f"edits[{index}].path",
                                            f"{path} already exists; change it with a replace edit"))
            else:
                current[path] = edit["create"]
            continue
        if path not in current:
            problems.append(SpecProblem(f"edits[{index}].path",
                                        f"{path} was not shown, so it cannot be edited; edit only the files shown"))
            continue
        count = current[path].count(edit["search"])
        if count == 0:
            problems.append(SpecProblem(f"edits[{index}].search",
                                        f"this text is not in {path}; copy it exactly from the file shown"))
        elif count > 1:
            problems.append(SpecProblem(f"edits[{index}].search",
                                        f"this text appears {count} times in {path}; include enough surrounding "
                                        "lines that it appears exactly once"))
        else:
            current[path] = current[path].replace(edit["search"], edit["replace"], 1)
    return (None, problems) if problems else (current, [])
