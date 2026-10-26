"""Pulling one JSON object out of the model's reply."""

import json
import time

import pytest

from app.spec.extraction import (
    MAX_REASON_CHARS,
    MAX_REPLY_CHARS,
    ExtractedSpec,
    UnreadableReply,
    VagueGoal,
    extract_reply,
)
from app.spec.validation import SpecProblem

CANDIDATE = {"name": "Checkout latency", "runs": 3, "weights": {"latencyP95": 1}}
CANDIDATE_TEXT = json.dumps(CANDIDATE)


def unreadable(message: str) -> UnreadableReply:
    return UnreadableReply(problems=[SpecProblem("(root)", message)])


def test_bare_json_object_is_extracted():
    assert extract_reply(CANDIDATE_TEXT) == ExtractedSpec(CANDIDATE)


def test_chatter_before_and_after_is_ignored():
    reply = f"Sure! Here is the spec you asked for:\n\n{CANDIDATE_TEXT}\n\nLet me know if you want changes."

    assert extract_reply(reply) == ExtractedSpec(CANDIDATE)


@pytest.mark.parametrize("fence", ["```json", "```JSON", "```"])
def test_fenced_json_is_extracted(fence):
    reply = f"{fence}\n{json.dumps(CANDIDATE, indent=2)}\n```"

    assert extract_reply(reply) == ExtractedSpec(CANDIDATE)


def test_chatter_with_braces_and_brackets_does_not_confuse_it():
    reply = f"Use {{curly}} words and a footnote [1] if you like.\n{CANDIDATE_TEXT}\n[1] see docs"

    assert extract_reply(reply) == ExtractedSpec(CANDIDATE)


def test_braces_inside_strings_are_part_of_the_value():
    candidate = {"name": "a } b { c", "runs": 3}

    assert extract_reply(f"Here: {json.dumps(candidate)}") == ExtractedSpec(candidate)


def test_reply_cut_off_part_way_is_reported_as_incomplete():
    result = extract_reply(CANDIDATE_TEXT[:-12])

    assert result == unreadable(
        "the JSON object is incomplete (the reply may have been cut off); send the whole spec as one JSON object"
    )


def test_reply_with_no_json_is_reported():
    assert extract_reply("I cannot help with that.") == unreadable(
        "no JSON object found; send the spec as one JSON object"
    )


def test_empty_reply_is_reported():
    assert extract_reply("") == unreadable("no JSON object found; send the spec as one JSON object")


@pytest.mark.parametrize("wrapped", [[CANDIDATE], [CANDIDATE, CANDIDATE], [1, 2]])
def test_array_is_rejected(wrapped):
    assert extract_reply(json.dumps(wrapped)) == unreadable(
        "the reply is a list; send one JSON object, not a list"
    )


def test_two_objects_are_rejected_not_guessed():
    other = {"name": "Other", "runs": 5}
    reply = f"First option:\n{CANDIDATE_TEXT}\nSecond option:\n{json.dumps(other)}"

    assert extract_reply(reply) == unreadable("the reply has 2 JSON objects; send exactly one")


def test_reply_longer_than_the_limit_is_rejected():
    reply = CANDIDATE_TEXT + " " * MAX_REPLY_CHARS

    assert extract_reply(reply) == unreadable(
        f"the reply is longer than {MAX_REPLY_CHARS} characters; send only the spec as one JSON object"
    )


def test_deeply_nested_reply_is_handled_quickly_without_crashing():
    started = time.monotonic()

    result = extract_reply("[" * (MAX_REPLY_CHARS - 1))

    assert result == unreadable("the reply is too tangled to read; send the spec as one plain JSON object")
    assert time.monotonic() - started < 1


def test_vague_sentinel_is_recognised():
    reply = json.dumps({"vague": True, "reason": "no measurable goal"})

    assert extract_reply(f"```json\n{reply}\n```") == VagueGoal("no measurable goal")


def test_vague_sentinel_without_a_reason_has_an_empty_reason():
    assert extract_reply('{"vague": true}') == VagueGoal("")


def test_vague_reason_is_capped_and_cleaned():
    messy = "line one\nline two\t\x00\x07 " + "x" * 1000
    result = extract_reply(json.dumps({"vague": True, "reason": messy}))

    assert isinstance(result, VagueGoal)
    assert len(result.reason) <= MAX_REASON_CHARS
    assert result.reason.startswith("line one line two x")
    assert all(character.isprintable() for character in result.reason)


def test_vague_reason_that_is_not_text_is_dropped():
    assert extract_reply('{"vague": true, "reason": {"a": 1}}') == VagueGoal("")


@pytest.mark.parametrize(
    "candidate",
    [{"vague": True, "name": "x"}, {"vague": False}, {"vague": "yes"}],
)
def test_vague_key_in_a_real_spec_is_left_for_validation(candidate):
    assert extract_reply(json.dumps(candidate)) == ExtractedSpec(candidate)
