"""`python -m labtap.show <trace>`: the frames, for a learner to read (phase 1 D6, C9, C10).

A timeline, with `--full` the bytes of each frame, with `--notes` the note of each label; or with
`--mermaid` a sequence diagram. What came from the wire is escaped; a note is printed as written.
"""

import argparse
import json
import re
import sys
from pathlib import Path

from labtap.frames import Frame, NotATrace, Trace, frames, read_trace
from labtap.printable import printable

INDENT = " " * 6
FENCE = re.compile(r" {0,3}(`{3,}|~{3,})(.*)")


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


def _body(frame: Frame) -> list[str]:
    """The body as indented JSON, or else line by line as it is."""
    if not frame.body:
        return []
    value = frame.json()
    if value is not None:
        try:
            return json.dumps(value, indent=2).split("\n")  # ASCII only
        except RecursionError:
            pass  # nested too deeply to indent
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
    fence = ""
    for line in text.split("\n"):
        mark = FENCE.match(line)
        if fence:
            if mark and mark[1].startswith(fence) and not mark[2].strip():
                fence = ""
        elif mark:
            fence = mark[1]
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


def _trimmed(lines: list[str]) -> list[str]:
    text = "\n".join(lines).strip("\n")
    return text.split("\n") if text else []


def _indented(lines: list[str]) -> list[str]:
    return [INDENT + line if line else "" for line in lines]


def view(
    found: list[Frame], with_full: bool, notes: dict[str, list[str]] | None
) -> list[str]:
    """The timeline, and under each line what was asked for."""
    lines: list[str] = []
    noted: set[str] = set()
    for frame, line in zip(found, timeline(found), strict=True):
        lines.append(line)
        if frame.detail:
            lines.append(f"{INDENT}why: {printable(frame.detail)}")
        if with_full:
            lines += _indented(full(frame))
        if notes and frame.label in notes and frame.label not in noted:
            noted.add(frame.label)
            if with_full:
                lines.append("")
            lines += _indented(notes[frame.label])
    return lines


def mermaid(found: list[Frame]) -> list[str]:
    """One arrow per frame. A label holds nothing that ends a Mermaid message (D5)."""
    arrows = {"client": "Client->>Agent", "agent": "Agent->>Client"}
    return ["sequenceDiagram"] + [
        f"    {arrows[frame.sender]}: {frame.label}" for frame in found
    ]


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(prog="python -m labtap.show")
    parser.add_argument("trace")
    parser.add_argument("--full", action="store_true")
    parser.add_argument("--notes", type=Path)
    parser.add_argument("--mermaid", action="store_true")
    args = parser.parse_args(argv)
    if args.mermaid and (args.full or args.notes):
        parser.error("--mermaid takes neither --full nor --notes")
    _, found = read_frames("labtap.show", args.trace)
    if args.mermaid:
        print("\n".join(mermaid(found)))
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
    labels = {frame.label for frame in found}
    without = sum(frame.label not in notes for frame in found)
    unused = ", ".join(label for label in notes if label not in labels)
    print(
        f"frames: {len(found)}; without a note: {without}; "
        f"notes not used: {unused or 'none'}"
    )
    if twice:
        print(f"labtap.show: two notes for: {', '.join(twice)}", file=sys.stderr)
    if without or twice:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
