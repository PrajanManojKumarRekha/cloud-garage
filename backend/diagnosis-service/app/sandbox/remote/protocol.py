"""The messages between the diagnosis service and the sandbox worker.

A Command is one SandboxBackend call (build, start, finished, stop, remove_image) with its arguments and the time
after which the worker must not run it. A Reply answers one command: its value, or the name of the sandbox error
it raised, which the diagnosis side raises again. Both travel as JSON.
"""

import dataclasses
import json
from dataclasses import dataclass
from datetime import datetime
from uuid import UUID

from app.sandbox.errors import BackendUnavailable, BuildFailed, StartFailed
from app.sandbox.runner import ExecutionSpec

OPS = frozenset({"build", "start", "finished", "stop", "remove_image"})
ERRORS: dict[str, type[Exception]] = {
    "BuildFailed": BuildFailed,
    "StartFailed": StartFailed,
    "BackendUnavailable": BackendUnavailable,
}


def _object(text: str) -> dict:
    try:
        data = json.loads(text)
    except (TypeError, json.JSONDecodeError) as error:
        raise ValueError("the message is not JSON") from error
    if not isinstance(data, dict):
        raise ValueError("the message is not a JSON object")
    return data


@dataclass(frozen=True)
class Command:
    id: str
    op: str
    args: dict
    expires_at: datetime

    def __post_init__(self) -> None:
        if self.op not in OPS:
            raise ValueError(f"unknown command {self.op!r}")
        if self.expires_at.tzinfo is None:
            raise ValueError("expires_at must include a time zone")

    def to_json(self) -> str:
        return json.dumps({"id": self.id, "op": self.op, "args": self.args,
                           "expires_at": self.expires_at.isoformat()})

    @classmethod
    def from_json(cls, text: str) -> "Command":
        data = _object(text)
        try:
            return cls(id=str(data["id"]), op=data["op"], args=dict(data["args"]),
                       expires_at=datetime.fromisoformat(data["expires_at"]))
        except (KeyError, TypeError) as error:
            raise ValueError("the command is missing a field") from error


@dataclass(frozen=True)
class Reply:
    id: str
    ok: bool
    value: object = None
    error: str | None = None
    message: str = ""

    def __post_init__(self) -> None:
        if self.error is not None and self.error not in ERRORS:
            raise ValueError(f"unknown error {self.error!r}")

    def raise_for_error(self) -> None:
        if not self.ok:
            raise ERRORS.get(self.error or "BackendUnavailable", BackendUnavailable)(self.message)

    def to_json(self) -> str:
        return json.dumps(dataclasses.asdict(self))

    @classmethod
    def from_json(cls, text: str) -> "Reply":
        data = _object(text)
        try:
            return cls(id=str(data["id"]), ok=bool(data["ok"]), value=data.get("value"), error=data.get("error"),
                       message=str(data.get("message", "")))
        except KeyError as error:
            raise ValueError("the reply is missing a field") from error


def spec_to_args(spec: ExecutionSpec) -> dict:
    """The whole spec, token included, as JSON-ready values."""
    args = dataclasses.asdict(spec)
    args["execution_id"] = str(spec.execution_id)
    return args


def spec_from_args(args: dict) -> ExecutionSpec:
    return ExecutionSpec(**{**args, "execution_id": UUID(args["execution_id"])})
