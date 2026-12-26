"""`python -m labtap.show <trace>`: the frames, for a learner to read (phase 1 D6, C9, C10).

A timeline, with `--full` the bytes of each frame, with `--notes` the note of each label, or of one frame of it (phase 2 D3); or with
`--mermaid` a sequence diagram. With `--by-connection` the frames are printed one connection
after the other (phase 3 D2). What came from the wire is escaped; a note is printed as written.
"""

import argparse
import json
import re
import signal
import sys
from collections import Counter
from collections.abc import Callable
from pathlib import Path
from typing import Any

from labtap.frames import Frame, NotATrace, Trace, frames, read_trace
from labtap.printable import printable

INDENT = " " * 6
# A fence, also behind quote and list marks; backticks with more after them are a code span.
FENCE = re.compile(
    r"(?P<marks>(?: {0,3}(?:>|(?:[-*+]|\d{1,9}[.)])[ \t]))*[ \t]*)"
    r"(?P<fence>`{3,}(?=[^`]*$)|~{3,})(?P<info>.*)"
)


def read_frames(program: str, path: str) -> tuple[Trace, list[Frame]]:
    """For the programs that read a trace: one line and exit 2 for a file that is none."""
    try:
        trace = read_trace(path)
    except NotATrace as error:
        print(printable(f"{program}: {path} is not a trace: {error}"), file=sys.stderr)
        raise SystemExit(2) from None
    if trace.incomplete:
        print(
            f"{program}: the last line of the trace is incomplete and was ignored",
            file=sys.stderr,
        )
    return trace, frames(trace)


def timeline(found: list[Frame]) -> list[str]:
    """One line per frame. No width depends on a time or a size: both vary between runs."""
    width = max((len(frame.label) for frame in found), default=0)
    return [
        f"{number:>3}  {frame.ms:>11.3f} ms  {frame.sender:<6}  "
        f"{frame.label:<{width}}  {len(frame.body):>7} B  conn {frame.conn}"
        for number, frame in enumerate(found, 1)
    ]


def _as_sent(number: Callable[[str], float]) -> Callable[[str], float]:
    """Refuses a number that would be printed in another way than it was sent."""

    def read(text: str) -> float:
        value = number(text)
        if repr(value) != text:
            raise ValueError(text)
        return value

    return read


def _once(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    value = dict(pairs)
    if len(value) != len(pairs):
        raise ValueError("a repeated key")
    return value


def _body(frame: Frame) -> list[str]:
    """The body as indented JSON if that shows all of it as sent, or else as it is."""
    if not frame.body:
        return []
    if frame.json() is not None:
        try:
            value = json.loads(
                frame.body,
                object_pairs_hook=_once,
                parse_float=_as_sent(float),
                parse_int=_as_sent(int),
            )
            return json.dumps(value, indent=2).split("\n")  # ASCII only
        except (ValueError, RecursionError):
            pass  # indenting would change it, or it is nested too deeply
    lines = frame.body.decode("latin-1").removesuffix("\n").split("\n")
    return [printable(line.removesuffix("\r")) for line in lines]


def full(frame: Frame) -> list[str]:
    """The start line and headers as sent, then the body."""
    head = [frame.start_line, *frame.headers] if frame.start_line else []
    lines = [printable(line) for line in head]
    body = _body(frame)
    if lines and body:
        lines.append("")
    return lines + body


def read_notes(text: str) -> tuple[dict[str, list[str]], list[str]]:
    """The note under each `## <label>` heading, and the labels that have two."""
    notes: dict[str, list[str]] = {}
    twice: list[str] = []
    note: list[str] | None = None  # what comes before the first heading is no note
    fence: re.Match[str] | None = None  # the line that opened the fence we are in
    for line in text.split("\n"):
        mark = FENCE.match(line)
        if fence and fence["marks"].strip() and line.startswith("## "):
            fence = None  # the quote or list item has ended, and its fence with it
        if fence:
            if mark and _closes(mark, fence):
                fence = None
        elif mark:
            fence = mark
        elif line.startswith("## "):
            label = line[3:].strip()
            if label in notes:
                twice.append(label)
                note = []  # the first one stays
            else:
                note = notes[label] = []
            continue
        if note is not None:
            note.append(line.rstrip())
    return {label: _trimmed(note) for label, note in notes.items()}, twice


def _closes(mark: re.Match[str], opened: re.Match[str]) -> bool:
    quote = ">" if ">" in opened["marks"] else ""
    return (
        mark["fence"].startswith(opened["fence"])
        and not mark["info"].strip()
        and not mark["marks"].strip(" \t" + quote)
        and mark.start("fence") < opened.start("fence") + 4
    )


def _trimmed(lines: list[str]) -> list[str]:
    text = "\n".join(lines).strip("\n")
    return text.split("\n") if text else []


def _indented(lines: list[str]) -> list[str]:
    return [INDENT + line if line else "" for line in lines]


def note_keys(found: list[Frame], notes: dict[str, list[str]]) -> list[str | None]:
    """The heading of the note each frame takes (phase 2 D3): `<label> #<n>` for the
    n-th frame with the label, or else `<label>`; None if it has neither.
    """
    seen: Counter[str] = Counter()
    keys: list[str | None] = []
    for frame in found:
        seen[frame.label] += 1
        own = f"{frame.label} #{seen[frame.label]}"
        key = own if own in notes else frame.label
        keys.append(key if key in notes else None)
    return keys


def view(
    found: list[Frame], with_full: bool, notes: dict[str, list[str]] | None
) -> list[str]:
    """The timeline, and under each line what was asked for."""
    lines: list[str] = []
    keys = note_keys(found, notes or {})
    printed: set[str] = set()  # a plain note is printed once
    for frame, key, line in zip(found, keys, timeline(found), strict=True):
        lines.append(line)
        if frame.detail:
            lines.append(f"{INDENT}why: {printable(frame.detail)}")
        if with_full:
            lines += _indented(full(frame))
        if notes and key is not None and key not in printed:
            printed.add(key)
            if with_full:
                lines.append("")
            lines += _indented(notes[key])
    return lines


def mermaid(found: list[Frame], by_connection: bool = False) -> list[str]:
    """One arrow per frame. A label holds nothing that ends a Mermaid message (D5).

    With `by_connection` the frames are in the order of their connections, and a line
    before the first arrow of each names it.
    """
    arrows = {"client": "Client->>Agent", "agent": "Agent->>Client"}
    lines = ["sequenceDiagram"]
    conn: int | None = None
    for frame in found:
        if by_connection and frame.conn != conn:
            conn = frame.conn
            lines.append(f"    Note over Client,Agent: connection {conn}")
        lines.append(f"    {arrows[frame.sender]}: {frame.label}")
    return lines


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(prog="python -m labtap.show")
    parser.add_argument("trace")
    parser.add_argument("--full", action="store_true")
    parser.add_argument("--notes", type=Path)
    parser.add_argument("--mermaid", action="store_true")
    parser.add_argument(
        "--by-connection",
        action="store_true",
        help="one connection after the other; the frame numbers then differ from "
        "those of labtap.schema",
    )
    args = parser.parse_args(argv)
    if args.mermaid and (args.full or args.notes):
        parser.error("--mermaid takes neither --full nor --notes")
    _, found = read_frames("labtap.show", args.trace)
    if args.by_connection:  # stable: inside a connection the order stays
        found = sorted(found, key=lambda frame: frame.conn)
    if args.mermaid:
        print("\n".join(mermaid(found, args.by_connection)))
        return
    notes: dict[str, list[str]] | None = None
    twice: list[str] = []
    if args.notes:
        try:
            notes, twice = read_notes(args.notes.read_text(encoding="utf-8"))
        except (OSError, UnicodeError) as error:
            print(
                printable(f"labtap.show: cannot read {args.notes}: {error}"),
                file=sys.stderr,
            )
            raise SystemExit(2) from None
    for line in view(found, args.full, notes):
        print(line)
    if notes is None:
        return
    keys = note_keys(found, notes)
    without = keys.count(None)
    unused = ", ".join(heading for heading in notes if heading not in set(keys))
    print(
        f"frames: {len(found)}; without a note: {without}; "
        f"notes not used: {unused or 'none'}"
    )
    if twice:
        print(f"labtap.show: two notes for: {', '.join(twice)}", file=sys.stderr)
    if without or twice:
        raise SystemExit(1)


if __name__ == "__main__":
    signal.signal(signal.SIGPIPE, signal.SIG_DFL)  # `| head` ends it without a word
    main()
