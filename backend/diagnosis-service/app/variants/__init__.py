"""Sandbox variants: split the five recommendations into the sandboxes that are benchmarked."""

from app.variants.conflicts import conflict_pairs
from app.variants.planner import VariantPlan, VariantPlanFailed, plan_variants
from app.variants.validation import validate_variant_plan

__all__ = [
    "VariantPlan",
    "VariantPlanFailed",
    "conflict_pairs",
    "plan_variants",
    "validate_variant_plan",
]
