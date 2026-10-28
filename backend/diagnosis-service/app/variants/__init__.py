"""Sandbox variants: split the five recommendations into the sandboxes that are benchmarked."""

from app.variants.conflicts import conflict_pairs
from app.variants.validation import validate_variant_plan

__all__ = [
    "conflict_pairs",
    "validate_variant_plan",
]
