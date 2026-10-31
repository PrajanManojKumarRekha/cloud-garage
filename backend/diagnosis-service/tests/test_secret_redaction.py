import subprocess
import sys
from pathlib import Path

import pytest

from app.api.secret_redaction import REDACTED, redact_secrets

# Fake secrets are built from parts so this file never contains something a scanner would flag.
AWS = "AK" + "IA" + "IOSFODNN7EXAMPLE"
GITHUB = "gh" + "p_" + "a" * 36
SLACK = "xox" + "b-" + "1234567890-abcdefghij"
GOOGLE = "AI" + "za" + "x" * 35
OPENAI = "sk" + "-" + "a" * 24
JWT = "eyJ" + "hbGciOiJIUzI1NiJ9" + "." + "eyJzdWIiOiIxMjM0NTY3ODkwIn0" + "." + "abcdefghijklmnop"
PRIVATE_KEY = "-----BEGIN RSA PRIVATE KEY-----\nMIIBOgIBAAJBAKj34GkxFhD90vcNLYLInFEX6Ppy1tPf\n-----END RSA PRIVATE KEY-----"


@pytest.mark.parametrize("secret", [AWS, GITHUB, SLACK, GOOGLE, OPENAI, JWT])
def test_well_known_token_formats_are_removed(secret):
    text, count = redact_secrets(f'client = connect("{secret}")')

    assert secret not in text and REDACTED in text
    assert count == 1


def test_a_private_key_block_is_removed_whole():
    text, count = redact_secrets(f"before\n{PRIVATE_KEY}\nafter")

    assert "MIIBOg" not in text and "BEGIN" not in text
    assert text.startswith("before\n") and text.endswith("\nafter")
    assert count == 1


def test_a_password_inside_a_url_is_removed_but_the_user_and_host_stay():
    text, count = redact_secrets("url = jdbc:postgresql://admin:s3cretpw@db.internal:5432/app")

    assert text == "url = jdbc:postgresql://admin:[redacted]@db.internal:5432/app"
    assert count == 1


@pytest.mark.parametrize("line, expected", [
    ('String password = "hunter22x";', 'String password = "[redacted]";'),
    ("DB_PASSWORD=hunter22x", "DB_PASSWORD=[redacted]"),
    ('{"apiKey": "abc123def456"}', '{"apiKey": "[redacted]"}'),
    ("client_secret: abc123def456", "client_secret: [redacted]"),
    ("auth.token = 'abc123def456'", "auth.token = '[redacted]'"),
    ("access-key=abc123def456", "access-key=[redacted]"),
])
def test_values_assigned_to_secret_looking_names_are_removed(line, expected):
    text, count = redact_secrets(line)

    assert text == expected
    assert count == 1


@pytest.mark.parametrize("line", [
    "token: ${API_TOKEN}",
    'password = os.environ["PASSWORD"]',
    "secret = secrets.token_hex(32)",
    'password = System.getenv("DB_PASSWORD")',
    "password = None",
    "token = 123",  # too short to be a real secret
    "password_field = <input>",
    "def total(price, tax): return price * (1 + tax)",
    "tokens = []",
    "",
])
def test_references_calls_short_values_and_ordinary_code_are_left_alone(line):
    assert redact_secrets(line) == (line, 0)


def test_several_secrets_are_all_counted_and_the_rest_of_the_text_is_unchanged():
    source = f'a = 1\npassword = "hunter22x"\nkey = "{AWS}"\nprint(a)\n'

    text, count = redact_secrets(source)

    assert count == 2
    assert text == 'a = 1\npassword = "[redacted]"\nkey = "[redacted]"\nprint(a)\n'


def test_redacting_twice_changes_nothing_more():
    once, _ = redact_secrets(f'password = "hunter22x"\nkey = "{AWS}"')

    assert redact_secrets(once) == (once, 0)


# --- private keys of any size, with or without an end marker ---------------------------------------------

KEY_START = "-----BEGIN PRIVATE KEY-----"
KEY_END = "-----END PRIVATE KEY-----"


def test_an_oversized_private_key_block_is_removed_whole_not_left_in_the_file():
    body = "\n".join(["QUJDREVGR0hJSktMTU5PUFFSU1RVVldYWVo"] * 2_000)  # about 75,000 characters
    text, count = redact_secrets(f"before\n{KEY_START}\n{body}\n{KEY_END}\nafter")

    assert len(body) > 50_000
    assert "QUJDREVG" not in text and "BEGIN" not in text and "END" not in text
    assert text == "before\n[redacted private key]\nafter" and count == 1


def test_a_private_key_with_no_end_marker_is_removed_up_to_the_end_of_the_file():
    text, count = redact_secrets(f"keep this\n{KEY_START}\nMIIEvQIBADANBgkqhkiG9w0BAQEF\nmore key material\nx = 1\n")

    assert text == "keep this\n[redacted private key]" and count == 1


def test_a_lone_start_marker_still_counts_as_a_key():
    text, count = redact_secrets(f"a = 1\n{KEY_START}")

    assert text == "a = 1\n[redacted private key]" and count == 1


def test_several_private_keys_are_each_removed_and_the_text_between_them_stays():
    text, count = redact_secrets(f"one\n{KEY_START}\nAAAA\n{KEY_END}\ntwo\n{KEY_START}\nBBBB\n{KEY_END}\nthree")

    assert text == "one\n[redacted private key]\ntwo\n[redacted private key]\nthree" and count == 2


@pytest.mark.parametrize("kind, footer", [("RSA ", "RSA "), ("EC ", "EC "), ("OPENSSH ", "OPENSSH "), ("ENCRYPTED ", "ENCRYPTED "), ("", "RSA ")])
def test_any_kind_of_private_key_block_is_recognised(kind, footer):
    text, count = redact_secrets(f"-----BEGIN {kind}PRIVATE KEY-----\nAAAA\n-----END {footer}PRIVATE KEY-----")

    assert text == "[redacted private key]" and count == 1


def test_other_pem_blocks_such_as_certificates_and_public_keys_are_left_alone():
    source = "-----BEGIN CERTIFICATE-----\nAAAA\n-----END CERTIFICATE-----\n-----BEGIN PUBLIC KEY-----\nBBBB\n-----END PUBLIC KEY-----"

    assert redact_secrets(source) == (source, 0)


def test_an_end_marker_with_no_start_marker_is_ignored():
    assert redact_secrets(f"text\n{KEY_END}\nmore") == (f"text\n{KEY_END}\nmore", 0)


# --- speed: no input may make the patterns slow ---------------------------------------------------------
# A regular expression cannot be interrupted from inside the process, so each case runs in its own process
# that is killed when the limit passes. A pattern that backtracks badly then fails the test instead of
# hanging the suite. The right answer takes milliseconds; the limit is far above that to stay steady on a
# busy machine, and far below what a bad pattern needs (minutes for 100 KB).

SERVICE = Path(__file__).resolve().parents[1]
HARD_LIMIT_SECONDS = 5
TAIL = ' password = "hunter22x"\n'  # every hostile input ends with a real secret that must still be removed

HOSTILE_INPUTS = {
    "dotted chain": '"a." * 50_000',
    "hyphen chain": '"a-" * 50_000',
    "dotted and hyphenated words": '"ab.cd-" * 16_000',
    "repeated JWT start": '"eyJ" * 33_000',
    "repeated JWT start with dots": '"eyJabcdefghi." * 8_000',
    "repeated assignment": '"token=" * 16_000',
    "repeated assignment, unclosed quote": '"token=\'\\"\'" * 14_000',
    "keyword then a huge gap": '"token" + " " * 100_000',
    "keyword then a huge value": '"token: " + "a" * 100_000',
    "repeated private key start": '"-----BEGIN RSA PRIVATE KEY-----\\n" * 3_000',
    "private key start with a huge header": '"-----BEGIN " + "A " * 50_000',
    "repeated private key start and end": '("-----BEGIN PRIVATE KEY-----\\nAAAA\\n-----END PRIVATE KEY-----\\n") * 2_500',
    "one huge private key body": '"-----BEGIN PRIVATE KEY-----\\n" + "QUJD" * 25_000 + "\\n-----END PRIVATE KEY-----\\n"',
    "repeated sk- prefix": '"sk-" * 33_000',
    "repeated ghp_ prefix": '"ghp_" * 25_000',
    "repeated URL start": '"://a:" * 20_000',
    "URL start with a huge user part": '"://" + "a" * 100_000',
    "ordinary code": '"def f(x):\\n    return x + 1  # comment\\n" * 2_500',
}


@pytest.mark.parametrize("name", HOSTILE_INPUTS)
def test_a_100_kb_hostile_input_is_handled_quickly_and_the_secret_at_its_end_is_still_removed(name):
    program = (
        "import sys\n"
        "from app.api.secret_redaction import redact_secrets\n"
        f"text = ({HOSTILE_INPUTS[name]}) + {TAIL!r}\n"
        "assert len(text) >= 90_000\n"
        "cleaned, found = redact_secrets(text)\n"
        "sys.exit(0 if 'hunter22x' not in cleaned and found >= 1 else 3)\n"
    )
    try:
        done = subprocess.run(
            [sys.executable, "-c", program], cwd=SERVICE, timeout=HARD_LIMIT_SECONDS, capture_output=True, text=True
        )
    except subprocess.TimeoutExpired:  # run() has already killed the child
        pytest.fail(f"redacting a 100 KB '{name}' input took longer than {HARD_LIMIT_SECONDS} s and was killed")
    assert done.returncode == 0, f"'{name}': exit {done.returncode}\n{done.stderr[-400:]}"
