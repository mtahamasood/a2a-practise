"""Makes text from the wire safe to print (phase 1 D6, C9)."""


def printable(text: str) -> str:
    """`text` with control and non-ASCII characters escaped."""
    return text.encode("unicode_escape").decode("ascii")
