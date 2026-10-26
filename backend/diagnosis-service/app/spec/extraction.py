"""Read the model's reply and pull out the one JSON object it should contain."""

import json
import re
from dataclasses import dataclass

from app.spec.validation import SpecProblem

MAX_REPLY_CHARS = 50_000
MAX_REASON_CHARS = 200
MAX_FAILED_DECODES = 100

_JSON_START = re.compile(r"[{\[]")
_decoder = json.JSONDecoder()


@dataclass(frozen=True)
class ExtractedSpec:
    """The reply held one JSON object, to be checked as a candidate spec."""

    spec: dict


@dataclass(frozen=True)
class VagueGoal:
    """The model said the goal is too vague to turn into a spec."""

    reason: str


@dataclass(frozen=True)
class UnreadableReply:
    """The reply could not be read as one JSON object; `problems` says why."""

    problems: list[SpecProblem]


def _unreadable(message: str) -> UnreadableReply:
    return UnreadableReply(problems=[SpecProblem("(root)", message)])


def _clean_reason(value: object) -> str:
    """Model-written text: keep it to one printable line of at most MAX_REASON_CHARS."""
    if not isinstance(value, str):
        return ""
    printable = "".join(character if character.isprintable() else " " for character in value)
    return " ".join(printable.split())[:MAX_REASON_CHARS]


def extract_reply(reply: str) -> ExtractedSpec | VagueGoal | UnreadableReply:
    """Find the single JSON object in a reply, or say why that is not possible.

    Text around the object and code fences are ignored. A reply with no object,
    a cut-off one, a list, or more than one object is rejected rather than
    guessed at, so the model is asked again instead of the wrong spec being used.
    """
    if len(reply) > MAX_REPLY_CHARS:
        return _unreadable(
            f"the reply is longer than {MAX_REPLY_CHARS} characters; send only the spec as one JSON object"
        )

    values: list[object] = []
    spans: list[tuple[int, int]] = []
    position = 0
    failed_decodes = 0
    for match in _JSON_START.finditer(reply):
        if match.start() < position:
            continue
        try:
            value, end = _decoder.raw_decode(reply, match.start())
        except (ValueError, RecursionError):
            failed_decodes += 1
            if failed_decodes > MAX_FAILED_DECODES:
                return _unreadable("the reply is too tangled to read; send the spec as one plain JSON object")
            continue
        values.append(value)
        spans.append((match.start(), end))
        position = end

    objects = [value for value in values if isinstance(value, dict)]
    if len(objects) > 1:
        return _unreadable(f"the reply has {len(objects)} JSON objects; send exactly one")
    if not objects:
        brace_outside_values = any(
            not any(start <= brace.start() < end for start, end in spans) for brace in re.finditer(r"\{", reply)
        )
        if brace_outside_values:
            return _unreadable(
                "the JSON object is incomplete (the reply may have been cut off); "
                "send the whole spec as one JSON object"
            )
        if values:
            return _unreadable("the reply is a list; send one JSON object, not a list")
        return _unreadable("no JSON object found; send the spec as one JSON object")

    candidate = objects[0]
    if candidate.get("vague") is True and set(candidate) <= {"vague", "reason"}:
        return VagueGoal(_clean_reason(candidate.get("reason")))
    return ExtractedSpec(candidate)
