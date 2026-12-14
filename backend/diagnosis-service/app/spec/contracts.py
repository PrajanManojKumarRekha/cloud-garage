"""Locate and load the shared JSON Schema contracts."""

import json
import os
from pathlib import Path

from jsonschema import Draft202012Validator
from referencing import Registry, Resource

CONTRACTS_DIR_ENV = "DIAGNOSIS_CONTRACTS_DIR"
BENCHMARK_SPEC_SCHEMA = "benchmark-spec.schema.json"


class ContractsNotFound(Exception):
    """Raised when the contracts folder or a required schema file is missing."""


def default_contracts_dir(start: Path | None = None) -> Path:
    """Use DIAGNOSIS_CONTRACTS_DIR, else the nearest contracts folder above `start`."""
    configured = os.environ.get(CONTRACTS_DIR_ENV)
    if configured:
        return Path(configured)
    origin = start if start is not None else Path(__file__).resolve().parent
    for directory in (origin, *origin.parents):
        candidate = directory / "contracts"
        if (candidate / BENCHMARK_SPEC_SCHEMA).is_file():
            return candidate
    raise ContractsNotFound(f"No contracts folder found above {origin}; set {CONTRACTS_DIR_ENV}")


def check_contracts_dir(contracts_dir: Path | None = None) -> Path:
    """Return the contracts folder, failing clearly if it or the spec schema is missing."""
    directory = contracts_dir if contracts_dir is not None else default_contracts_dir()
    if not directory.is_dir():
        raise ContractsNotFound(f"Contracts folder not found: {directory}")
    if not (directory / BENCHMARK_SPEC_SCHEMA).is_file():
        raise ContractsNotFound(f"{BENCHMARK_SPEC_SCHEMA} not found in {directory}")
    return directory


def load_metric_names(contracts_dir: Path | None = None) -> list[str]:
    """Return the metric names the contract allows, from common.schema.json."""
    directory = check_contracts_dir(contracts_dir)
    common = json.loads((directory / "common.schema.json").read_text(encoding="utf-8"))
    return common["$defs"]["metric"]["enum"]


def load_benchmark_spec_schema(contracts_dir: Path | None = None) -> dict:
    """Return benchmark-spec.schema.json as a dict, for showing to the model."""
    directory = check_contracts_dir(contracts_dir)
    return json.loads((directory / BENCHMARK_SPEC_SCHEMA).read_text(encoding="utf-8"))


def load_validator(schema_file: str, contracts_dir: Path | None = None) -> Draft202012Validator:
    """Build a validator for one contract whose relative $refs resolve to the sibling schema files."""
    directory = check_contracts_dir(contracts_dir)
    schemas = [json.loads(path.read_text(encoding="utf-8")) for path in sorted(directory.glob("*.schema.json"))]
    registry = Registry().with_resources((schema["$id"], Resource.from_contents(schema)) for schema in schemas)
    schema = json.loads((directory / schema_file).read_text(encoding="utf-8"))
    return Draft202012Validator(schema, registry=registry)


def load_benchmark_spec_validator(contracts_dir: Path | None = None) -> Draft202012Validator:
    """Build a validator for benchmark-spec.schema.json."""
    return load_validator(BENCHMARK_SPEC_SCHEMA, contracts_dir)
