"""The `analysis_context` a diagnosis job reads, built from the Project Service context answer.

Shape (read by app/jobs/context.py): {"files": [], "project": <the answer, unchanged>}. `files` is
empty until repository file retrieval exists. Projects the job could not use are refused here,
before anything is locked, with a message that tells the user what to fix.
"""

from app.recommendations.prompting import MAX_COMPONENTS


class ProjectContextUnusable(Exception):
    """The project cannot be diagnosed as it is; the message tells the user what to fix."""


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
