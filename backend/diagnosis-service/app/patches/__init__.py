"""Turn recommendations into exact code edits (contracts/recommendation-patch.schema.json)."""

from app.patches.combining import rebase_variant_patches
from app.patches.edits import apply_edits
from app.patches.generation import NO_FILES, PatchSet, generate_patches
from app.patches.prompting import BuiltPatchPrompt, build_patch_prompt, build_patch_retry_prompt
from app.patches.summary import summarize_variant_changes
from app.patches.validation import validate_patch

__all__ = [
    "NO_FILES",
    "BuiltPatchPrompt",
    "PatchSet",
    "apply_edits",
    "build_patch_prompt",
    "build_patch_retry_prompt",
    "generate_patches",
    "rebase_variant_patches",
    "summarize_variant_changes",
    "validate_patch",
]
