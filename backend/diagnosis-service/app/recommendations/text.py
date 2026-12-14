"""Untrusted text reduced to one plain line, shared by the prompt and the findings."""


def clean_line(text: str, limit: int) -> str:
    """Printable characters only, no quotes or angle brackets, whitespace collapsed, cut to `limit`."""
    printable = "".join(character if character.isprintable() else " " for character in text)
    unquoted = printable.translate({ord(character): " " for character in "<>\"'"})
    return " ".join(unquoted.split())[:limit]
