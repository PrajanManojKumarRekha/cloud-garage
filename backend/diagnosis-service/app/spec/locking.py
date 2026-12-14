"""Lock a confirmed benchmark spec so later edits can be detected."""

import copy
import hashlib
from collections.abc import Callable
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path

import rfc8785

from app.spec.validation import require_valid_spec


def utc_now() -> datetime:
    """The current time as an aware UTC datetime."""
    return datetime.now(timezone.utc)


@dataclass(frozen=True)
class LockedSpec:
    """A confirmed spec plus the proof it was locked."""

    spec: dict
    spec_hash: str
    locked_at: str

    def to_dict(self) -> dict:
        """The JSON form that matches locked-benchmark-spec.schema.json."""
        return {"spec": copy.deepcopy(self.spec), "specHash": self.spec_hash, "lockedAt": self.locked_at}

    @classmethod
    def from_dict(cls, data: dict) -> "LockedSpec":
        """Rebuild a record read back from storage."""
        return cls(spec=copy.deepcopy(data["spec"]), spec_hash=data["specHash"], locked_at=data["lockedAt"])


class SpecHashMismatch(Exception):
    """Raised when a locked spec no longer matches its hash."""


def hash_spec(spec: dict) -> str:
    """SHA-256 of the RFC 8785 form of the spec, as `sha256:` plus lowercase hex."""
    return "sha256:" + hashlib.sha256(rfc8785.dumps(spec)).hexdigest()


def lock_spec(spec: dict, clock: Callable[[], datetime] = utc_now, contracts_dir: Path | None = None) -> LockedSpec:
    """Validate the spec, then return a copy of it with its hash and lock time.

    `clock` is a parameter so tests can fix the time; it defaults to the real one.
    """
    require_valid_spec(spec, contracts_dir)
    moment = clock()
    if moment.tzinfo is None:
        raise ValueError("The clock must return a datetime with a timezone")
    frozen_copy = copy.deepcopy(spec)
    locked_at = moment.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    return LockedSpec(spec=frozen_copy, spec_hash=hash_spec(frozen_copy), locked_at=locked_at)


def verify_lock(locked: LockedSpec) -> None:
    """Raise SpecHashMismatch if the spec was edited after it was locked."""
    recomputed = hash_spec(locked.spec)
    if recomputed != locked.spec_hash:
        raise SpecHashMismatch(
            "Benchmark spec was edited after it was locked: "
            f"the stored hash {locked.spec_hash} does not match "
            f"the hash recomputed from the spec, {recomputed}"
        )
