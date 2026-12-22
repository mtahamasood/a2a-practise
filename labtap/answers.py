"""`python -m labtap.answers <answers> <trace>`: each question, its answer and what the learner's
own trace holds (phase 1 D10, C12).
"""

import argparse
import json
import re
import sys
from pathlib import Path
from typing import Any, NamedTuple

from labtap.frames import Frame
from labtap.printable import printable
from labtap.show import read_frames

# `status`, or a JSON pointer (RFC 6901).
AT = re.compile(r"status|(/([^~/]|~[01])*)*")


class Entry(NamedTuple):
    id: str
    question: str
    answer: str
    label: str
    at: str
    value: Any


class Missing(Exception):
    """The trace does not hold what the evidence names."""


def _entry(raw: Any) -> Entry:
    """Raises `KeyError`, `TypeError` or `ValueError` for what is not an entry."""
    evidence = raw["evidence"]
    entry = Entry(
        raw["id"],
        raw["question"],
        raw["answer"],
        evidence["label"],
        evidence["at"],
        evidence["value"],
    )
    if not all(isinstance(text, str) for text in entry[:5]):
        raise ValueError("id, question, answer, label and at are strings")
    if not AT.fullmatch(entry.at):
        raise ValueError(f"at is neither status nor a JSON pointer: {entry.at}")
    return entry


def read_answers(path: Path) -> list[Entry]:
    """Raises `ValueError`, in one line, for a file that is not an answers file."""
    try:
        raw = json.loads(path.read_text(encoding="utf-8"))
        if not isinstance(raw, list) or not raw:
            raise ValueError("not a list of questions")
        return [_entry(one) for one in raw]
    except OSError as error:
        raise ValueError(error.strerror or str(error)) from error
    except KeyError as error:
        raise ValueError(f"an entry has no {error}") from error
    except (TypeError, RecursionError) as error:
        raise ValueError(str(error)) from error


def _child(value: Any, token: str) -> Any:
    token = token.replace("~1", "/").replace("~0", "~")
    if isinstance(value, dict) and token in value:
        return value[token]
    index = re.fullmatch(r"0|[1-9][0-9]{0,8}", token)
    if isinstance(value, list) and index and int(token) < len(value):
        return value[int(token)]
    raise Missing("nothing at that pointer")


def found_value(found: list[Frame], label: str, at: str) -> Any:
    """The value in the first frame with this label; raises `Missing`."""
    frame = next((frame for frame in found if frame.label == label), None)
    if frame is None:
        raise Missing(f"no frame has the label {label}")
    if at == "status":
        if frame.status is None:
            raise Missing("that frame has no HTTP status")
        return frame.status
    value = frame.json()
    if value is None and frame.body.strip() != b"null":
        raise Missing("that frame's body is not JSON")
    for token in at.split("/")[1:]:
        value = _child(value, token)
    return value


def same(one: Any, other: Any) -> bool:
    """Equal by JSON type and value: `true` is not 1, and 1 is 1.0."""
    if isinstance(one, bool) or isinstance(other, bool):
        return one is other
    if isinstance(one, list) and isinstance(other, list):
        return len(one) == len(other) and all(map(same, one, other))
    if isinstance(one, dict) and isinstance(other, dict):
        return one.keys() == other.keys() and all(same(one[k], other[k]) for k in one)
    return bool(one == other)


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(prog="python -m labtap.answers")
    parser.add_argument("answers", type=Path)
    parser.add_argument("trace")
    args = parser.parse_args(argv)
    try:
        entries = read_answers(args.answers)
    except ValueError as error:
        print(
            printable(f"labtap.answers: {args.answers}: {error}"),
            file=sys.stderr,
        )
        raise SystemExit(2) from None
    _, found = read_frames("labtap.answers", args.trace)
    wrong = False
    for entry in entries:
        print(f"{entry.id}: {entry.question}\n    answer: {entry.answer}")
        try:
            value = found_value(found, entry.label, entry.at)
        except Missing as error:
            print(f"    in your trace: not found: {error}")
            wrong = True
            continue
        shown = json.dumps(value)  # ASCII only
        if not same(value, entry.value):
            shown += f"  (differs: expected {json.dumps(entry.value)})"
            wrong = True
        print(f"    in your trace: {shown}")
    if wrong:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
