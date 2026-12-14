"""What the rest of the service (SCRUM-33's endpoints, a future Service Bus worker) can import from app.jobs."""

import importlib

import pytest

PUBLIC_NAMES = [
    "InProcessJobRunner",
    "JobRefused",
    "JobMessage",
    "InvalidJobMessage",
    "BenchmarkRunner",
    "SimulatedBenchmarkRunner",
]


@pytest.mark.parametrize("name", PUBLIC_NAMES)
def test_public_names_are_importable_from_the_package(name):
    package = importlib.import_module("app.jobs")

    assert hasattr(package, name)
    assert name in package.__all__


def test_the_package_lists_exactly_the_public_names():
    package = importlib.import_module("app.jobs")

    assert sorted(package.__all__) == sorted(PUBLIC_NAMES)


def test_everything_the_package_lists_exists():
    package = importlib.import_module("app.jobs")

    assert all(hasattr(package, name) for name in package.__all__)
