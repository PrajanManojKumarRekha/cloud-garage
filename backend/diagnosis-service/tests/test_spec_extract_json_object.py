"""Finding one JSON object in a reply, without the spec compiler's vague-goal handling."""

import json

import pytest

from app.spec.extraction import (
    MAX_REPLY_CHARS,
    ExtractedSpec,
    UnreadableReply,
    extract_json_object,
    extract_reply,
)
from app.spec.validation import SpecProblem

CANDIDATE = {"recommendations": [{"rank": 1}], "note": "x"}
CANDIDATE_TEXT = json.dumps(CANDIDATE)
WHAT = "recommendation list"

# Replies that cannot be read, with the message each gets when the object is "the spec".
UNREADABLE = {
    "too long": CANDIDATE_TEXT + " " * MAX_REPLY_CHARS,
    "too tangled": "[" * (MAX_REPLY_CHARS - 1),
    "cut off": CANDIDATE_TEXT[:-8],
    "no json": "I cannot help with that.",
    "two objects": f"{CANDIDATE_TEXT}\n{CANDIDATE_TEXT}",
    "a list": json.dumps([CANDIDATE]),
}


def unreadable(message: str) -> UnreadableReply:
    return UnreadableReply(problems=[SpecProblem("(root)", message)])


def test_bare_object_is_returned_as_a_dict():
    assert extract_json_object(CANDIDATE_TEXT) == CANDIDATE


def test_chatter_and_code_fences_are_ignored():
    reply = f"Here you go:\n```json\n{json.dumps(CANDIDATE, indent=2)}\n```\nAnything else?"

    assert extract_json_object(reply) == CANDIDATE


@pytest.mark.parametrize("candidate", [{"vague": True, "reason": "unclear"}, {"vague": True}])
def test_the_vague_sentinel_is_just_an_object_here(candidate):
    assert extract_json_object(json.dumps(candidate)) == candidate


@pytest.mark.parametrize("case", UNREADABLE)
def test_unreadable_replies_get_the_same_answer_as_extract_reply(case):
    reply = UNREADABLE[case]

    assert isinstance(extract_json_object(reply), UnreadableReply)
    assert extract_json_object(reply) == extract_reply(reply)


def test_extract_reply_wraps_the_object_the_same_way():
    assert extract_reply(CANDIDATE_TEXT) == ExtractedSpec(extract_json_object(CANDIDATE_TEXT))


def test_the_default_noun_is_spec():
    assert extract_json_object("nothing here") == unreadable("no JSON object found; send the spec as one JSON object")


@pytest.mark.parametrize(
    ("case", "message"),
    [
        (
            "too long",
            f"the reply is longer than {MAX_REPLY_CHARS} characters; send only the {WHAT} as one JSON object",
        ),
        ("too tangled", f"the reply is too tangled to read; send the {WHAT} as one plain JSON object"),
        (
            "cut off",
            "the JSON object is incomplete (the reply may have been cut off); "
            f"send the whole {WHAT} as one JSON object",
        ),
        ("no json", f"no JSON object found; send the {WHAT} as one JSON object"),
        ("two objects", "the reply has 2 JSON objects; send exactly one"),
        ("a list", "the reply is a list; send one JSON object, not a list"),
    ],
)
def test_the_noun_in_every_message_can_be_named(case, message):
    assert extract_json_object(UNREADABLE[case], WHAT) == unreadable(message)


@pytest.mark.parametrize("case", UNREADABLE)
def test_a_named_noun_leaves_no_mention_of_the_spec(case):
    result = extract_json_object(UNREADABLE[case], WHAT)

    assert all("spec" not in problem.message for problem in result.problems)
