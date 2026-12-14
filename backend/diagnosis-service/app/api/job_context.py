"""The `analysis_context` a diagnosis job reads, built from the Project Service context answer.

Shape (read by app/jobs/context.py): {"files": [], "project": <the answer, unchanged>}. confirm-spec then
fills `files` with repository code for the prompt (removed again once the run is over, see raw_code.py)
and adds `filesRead` (which files were read) and `warnings`; the job ignores those two. Projects the job could not use are refused here,
before anything is locked, with a message that tells the user what to fix.
"""

from app.recommendations.prompting import MAX_COMPONENTS


class ProjectContextUnusable(Exception):
    """The project cannot be diagnosed as it is; the message tells the user what to fix."""


def stored_warnings(analysis_context: object) -> list[str]:
    """The warnings saved with a diagnosis' analysis_context, for the API response."""
    warnings = analysis_context.get("warnings") if isinstance(analysis_context, dict) else None
    return [item for item in warnings if isinstance(item, str)] if isinstance(warnings, list) else []


def stored_source_coverage(analysis_context: object) -> dict | None:
    coverage = analysis_context.get("sourceCoverage") if isinstance(analysis_context, dict) else None
    return coverage if isinstance(coverage, dict) else None


def package_job_context(context: object) -> dict:
    if not isinstance(context, dict) or not isinstance(context.get("project"), dict) \
            or not isinstance(context["project"].get("name"), str):
        raise ProjectContextUnusable("The project service returned project details in an unexpected form.")
    components = context.get("components")
    usable = [item for item in components if isinstance(item, dict) and isinstance(item.get("id"), str)
              and isinstance(item.get("name"), str) and item["name"].strip()] if isinstance(components, list) else []
    if not usable:
        raise ProjectContextUnusable(
            "The project has no components. Add at least one component to the project before running a diagnosis.")
    if len(usable) > MAX_COMPONENTS:
        raise ProjectContextUnusable(
            f"The project has {len(usable)} components; a diagnosis can analyse at most {MAX_COMPONENTS}. "
            "Remove or combine some components first.")
    return {"files": [], "project": context}
