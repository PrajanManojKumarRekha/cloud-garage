"""Locating the contracts folder from different install layouts."""

from pathlib import Path

import pytest

from app.spec.contracts import (
    BENCHMARK_SPEC_SCHEMA,
    ContractsNotFound,
    check_contracts_dir,
    default_contracts_dir,
)


@pytest.fixture(autouse=True)
def clear_contracts_environment(monkeypatch):
    monkeypatch.delenv("DIAGNOSIS_CONTRACTS_DIR", raising=False)


def make_contracts(root: Path) -> Path:
    contracts = root / "contracts"
    contracts.mkdir()
    (contracts / BENCHMARK_SPEC_SCHEMA).write_text("{}", encoding="utf-8")
    return contracts


def test_default_finds_repository_contracts_folder():
    assert (default_contracts_dir() / BENCHMARK_SPEC_SCHEMA).is_file()


def test_shallow_install_path_finds_contracts_above_it(tmp_path):
    contracts = make_contracts(tmp_path)
    start = tmp_path / "app" / "spec"
    start.mkdir(parents=True)

    assert default_contracts_dir(start) == contracts


def test_shallow_install_path_without_contracts_raises_clear_error(tmp_path):
    start = tmp_path / "app" / "spec"
    start.mkdir(parents=True)

    with pytest.raises(ContractsNotFound, match="contracts"):
        default_contracts_dir(start)


def test_environment_variable_overrides_search(monkeypatch, tmp_path):
    monkeypatch.setenv("DIAGNOSIS_CONTRACTS_DIR", str(tmp_path / "elsewhere"))

    assert default_contracts_dir() == tmp_path / "elsewhere"


def test_missing_contracts_folder_is_rejected(tmp_path):
    with pytest.raises(ContractsNotFound, match="not found"):
        check_contracts_dir(tmp_path / "missing")
