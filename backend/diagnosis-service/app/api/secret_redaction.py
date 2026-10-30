"""Basic, best-effort removal of secrets from source text before it is sent for analysis.

It catches private key blocks, a few well-known token formats, passwords inside URLs, and values
assigned to names such as `password`, `secret`, `token` or `api_key`. It is not a guarantee: a secret
in an unusual format will get through, so files that look like credentials are never requested at all
(see repository_files.looks_like_secret_file).

A private key is removed whole whatever its length, and up to the end of the text when its end marker is
missing. The other patterns never start with an open-ended run of word characters and cap their repeats,
so no input makes them slow (they once took minutes on a 100 KB file of dotted words). Keep it that way: the
redaction runs inside the confirm request. The speed tests in test_secret_redaction.py guard this.
"""

import re

REDACTED = "[redacted]"

_KEY_START = re.compile(r"-----BEGIN [A-Z ]{0,30}PRIVATE KEY-----")
_KEY_END = re.compile(r"-----END [A-Z ]{0,30}PRIVATE KEY-----")
_REDACTED_KEY = "[redacted private key]"

_TOKEN_FORMATS = re.compile(
    r"\b(?:"
    r"(?:AKIA|ASIA)[0-9A-Z]{16}"  # AWS access key id
    r"|gh[pousr]_[A-Za-z0-9]{30,}|github_pat_[A-Za-z0-9_]{20,}"  # GitHub tokens
    r"|xox[abprs]-[A-Za-z0-9-]{10,}"  # Slack tokens
    r"|AIza[0-9A-Za-z_-]{35}"  # Google API key
    r"|sk-[A-Za-z0-9_-]{20,}"  # OpenAI-style key
    r"|eyJ[A-Za-z0-9_-]{8,}\.[A-Za-z0-9_-]{8,}\.[A-Za-z0-9_-]{8,}"  # JWT
    r")\b"
)

_URL_PASSWORD = re.compile(r"(?<=://)([^/\s:@\"']+):([^@\s/\"']+)@")

# Starts at the keyword (not at the start of the word it sits in), so each keyword costs a bounded amount of
# work. The value is possessive: it takes every character it can and never gives any back.
_ASSIGNMENT = re.compile(
    r"""((?:password|passwd|pwd|secret|token|api[_-]?key|access[_-]?key|private[_-]?key)[\w.-]{0,40}"""
    r"""["']?\s{0,20}[:=]\s{0,20})(["']?)([^\s"'#,;]{6,}+)\2""",
    re.IGNORECASE,
)

_NOT_A_LITERAL_START = ("$", "{", "<", "%", "@")
_NOT_A_LITERAL_CHARS = set("()[]{}")
_NOT_A_LITERAL_WORDS = {"none", "null", "nil", "true", "false", "undefined"}


def _looks_like_a_literal(value: str) -> bool:
    """A value typed into the file, not a reference such as ${TOKEN}, os.environ["X"] or token_hex(32)."""
    return (
        not value.startswith(_NOT_A_LITERAL_START)
        and not (_NOT_A_LITERAL_CHARS & set(value))
        and value.lower() not in _NOT_A_LITERAL_WORDS
    )


def _redact_assignment(match: re.Match) -> str:
    head, quote, value = match.groups()
    if not _looks_like_a_literal(value):
        return match.group(0)
    return f"{head}{quote}{REDACTED}{quote}"


def _redact_private_keys(text: str) -> tuple[str, int]:
    """Replace every private key block, however long. A block with no end marker is replaced up to the end
    of the text: a key whose end cannot be found must not be left in. One pass forward, so it stays linear."""
    pieces, position, found = [], 0, 0
    while (start := _KEY_START.search(text, position)) is not None:
        pieces += [text[position:start.start()], _REDACTED_KEY]
        found += 1
        end = _KEY_END.search(text, start.end())
        if end is None:
            return "".join(pieces), found
        position = end.end()
    pieces.append(text[position:])
    return "".join(pieces), found


def redact_secrets(text: str) -> tuple[str, int]:
    """Return the text with likely secrets replaced by `[redacted]`, and how many were replaced."""
    text, found = _redact_private_keys(text)
    for pattern, replacement in (
        (_TOKEN_FORMATS, REDACTED),
        (_URL_PASSWORD, rf"\1:{REDACTED}@"),
    ):
        text, count = pattern.subn(replacement, text)
        found += count

    changed = 0

    def assignment(match: re.Match) -> str:
        nonlocal changed
        result = _redact_assignment(match)
        changed += result != match.group(0)
        return result

    text = _ASSIGNMENT.sub(assignment, text)
    return text, found + changed
