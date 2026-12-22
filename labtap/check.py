"""`python -m labtap.check <trace>`: did the recording get past the card? (phase 1 D7, C11).

It passes if a JSON-RPC request got a `result` or an `error`, no recorded card names a URL other
than the tap's, and every byte could be read.
"""

import sys
from urllib.parse import urlsplit

from labtap.frames import Frame, NotATrace, frames, read_trace


def _printable(text: str) -> str:
    """What came from the wire, with control and non-ASCII characters escaped."""
    return text.encode("unicode_escape").decode("ascii")


def _address(url: str) -> tuple[str, str, str, str]:
    """`localhost` is 127.0.0.1, and a trailing slash changes nothing."""
    try:
        parts = urlsplit(url)
    except ValueError:
        return "", url, "", ""
    host, colon, port = parts.netloc.lower().partition(":")
    host = "127.0.0.1" if host == "localhost" else host
    return (
        parts.scheme.lower(),
        host + colon + port,
        parts.path.rstrip("/"),
        parts.query,
    )


def card_urls(found: list[Frame]) -> list[str]:
    """The `url` of every interface of every recorded card."""
    urls = []
    for frame in found:
        card = frame.json() if frame.label.startswith("card reply ") else None
        interfaces = card.get("supportedInterfaces") if isinstance(card, dict) else None
        for interface in interfaces if isinstance(interfaces, list) else []:
            if isinstance(interface, dict) and isinstance(interface.get("url"), str):
                urls.append(interface["url"])
    return urls


def _answered(found: list[Frame]) -> bool:
    asked = set()
    for frame in found:
        value = frame.json()
        if not isinstance(value, dict):
            continue
        key = (frame.conn, frame.exchange)
        if frame.kind == "request":
            if value.get("jsonrpc") == "2.0" and isinstance(value.get("method"), str):
                asked.add(key)
        elif (
            frame.kind in ("reply", "event")
            and key in asked
            and ("result" in value or "error" in value)
        ):
            return True
    return False


def problem(listen: str, found: list[Frame]) -> str | None:
    """Why the trace fails, in one line; None if it passes."""
    if not found:
        return "nothing was recorded"
    for frame in found:
        if frame.kind == "unparsed":
            return (
                f"an unparsed frame on connection {frame.conn}: "
                f"{_printable(frame.detail)}"
            )
    urls = card_urls(found)
    other = [url for url in urls if _address(url) != _address(listen)]
    named = (
        f"the card sends clients to {_printable((other or urls)[0])}, "
        f"and this tap is {_printable(listen)}"
        if urls
        else ""
    )
    if all(frame.label.startswith("card ") for frame in found):
        return "only the card fetch was recorded" + (f"; {named}" if named else "")
    if other:
        return named
    if not _answered(found):
        return "no JSON-RPC request got a result or an error"
    return None


def main(argv: list[str] | None = None) -> None:
    arguments = sys.argv[1:] if argv is None else argv
    if len(arguments) != 1:
        raise SystemExit("usage: python -m labtap.check <trace>")
    try:
        trace = read_trace(arguments[0])
        why = problem(trace.listen, frames(trace))
    except NotATrace as error:
        why = _printable(f"{arguments[0]} is not a trace: {error}")
    print(f"check: {why or 'ok'}")
    if why:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
