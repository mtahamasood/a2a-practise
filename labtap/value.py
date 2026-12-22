"""`python -m labtap.value <trace> <label> <pointer>`: one value from the last frame with that
label, for a later step of a lesson to use (phase 2 D4, C5).
"""

import argparse
import json
import sys

from labtap.answers import AT, Missing, found_value
from labtap.printable import printable
from labtap.show import read_frames


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(prog="python -m labtap.value")
    parser.add_argument("trace")
    parser.add_argument("label")
    parser.add_argument("pointer", help="a JSON pointer, as in the answers file")
    args = parser.parse_args(argv)
    _, found = read_frames("labtap.value", args.trace)
    try:
        if not AT.fullmatch(args.pointer):
            raise Missing(f"not a JSON pointer: {args.pointer}")
        # `found_value` takes the first frame with the label; here the newest counts.
        value = found_value(found[::-1], args.label, args.pointer)
        # `1e999` is read as infinity, and JSON has no word for it.
        text = (
            printable(value)
            if isinstance(value, str)
            else json.dumps(value, allow_nan=False)
        )
    except (Missing, ValueError) as error:
        print(printable(f"labtap.value: {error}"), file=sys.stderr)
        raise SystemExit(1) from None
    print(text)


if __name__ == "__main__":
    main()
