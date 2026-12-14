"""What the rest of the service can import from app.variants."""

import importlib

import pytest

PUBLIC_NAMES = [
    "plan_variants",
    "VariantPlan",
    "VariantPlanFailed",
    "validate_variant_plan",
    "conflict_pairs",
]


@pytest.mark.parametrize("name", PUBLIC_NAMES)
def test_public_names_are_importable_from_the_package(name):
    package = importlib.import_module("app.variants")

    assert hasattr(package, name)
    assert name in package.__all__


def test_the_package_lists_exactly_the_public_names():
    package = importlib.import_module("app.variants")

    assert sorted(package.__all__) == sorted(PUBLIC_NAMES)


def test_everything_the_package_lists_exists():
    package = importlib.import_module("app.variants")

    assert all(hasattr(package, name) for name in package.__all__)
