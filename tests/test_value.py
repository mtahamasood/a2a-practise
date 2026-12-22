"""Reading one value from a trace, for a later step of a lesson (D4, C5)."""

import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from typing import Any

from tests.traces import Made, reply, rpc

ROOT = Path(__file__).resolve().parents[1]
LABEL = "SendMessage reply task TASK_STATE_INPUT_REQUIRED"


def asked(*ids: str) -> str:
    """A trace of one call per id, each answered by a task that waits."""
    made = Made()
    for conn, task_id in enumerate(ids):
        status = {"state": "TASK_STATE_INPUT_REQUIRED"}
        task: dict[str, Any] = {"id": task_id, "status": status, "history": [None, 1.5]}
        made.client(rpc(), conn).agent(reply({"result": {"task": task}}), conn)
    return made.text()


def value(text: str, label: str, pointer: str) -> tuple[int, str, str]:
    with tempfile.TemporaryDirectory() as directory:
        path = Path(directory) / "trace.jsonl"
        path.write_text(text)
        done = subprocess.run(
            [sys.executable, "-m", "labtap.value", str(path), label, pointer],
            cwd=ROOT,
            check=False,
            capture_output=True,
            text=True,
        )
    return done.returncode, done.stdout, done.stderr


class ValueTest(unittest.TestCase):
    def test_the_last_frame_with_the_label_is_read(self) -> None:
        got = value(asked("first", "second"), LABEL, "/result/task/id")
        self.assertEqual(got, (0, "second\n", ""))

    def test_string_is_printed_bare(self) -> None:
        cases = [
            ("/result/task/id", "a b"),
            ("/result/task/history", "[null, 1.5]"),
            ("/result/task/history/0", "null"),
            ("/result/task/status", '{"state": "TASK_STATE_INPUT_REQUIRED"}'),
        ]
        for pointer, printed in cases:
            with self.subTest(pointer):
                got = value(asked("a b"), LABEL, pointer)
                self.assertEqual(got, (0, printed + "\n", ""))
        # What came from the wire does not reach the terminal as it is.
        got = value(asked("\x1b[2J"), LABEL, "/result/task/id")
        self.assertEqual(got, (0, "\\x1b[2J\n", ""))

    def test_missing_value_exits_one_and_prints_nothing(self) -> None:
        for label, pointer in (
            ("GetTask reply HTTP 200", "/result/task/id"),
            (LABEL, "/result/task/contextId"),
            (LABEL, "result/task/id"),  # no JSON pointer, so it names nothing
        ):
            with self.subTest(label=label, pointer=pointer):
                code, out, err = value(asked("x"), label, pointer)
                self.assertEqual((code, out, err.count("\n")), (1, "", 1), err)

    def test_a_value_that_json_cannot_hold_exits_one(self) -> None:
        for number in (float("inf"), float("-inf"), float("nan")):
            with self.subTest(number):
                status = {"state": "TASK_STATE_INPUT_REQUIRED"}
                task = {"status": status, "history": [number]}
                made = Made().client(rpc()).agent(reply({"result": {"task": task}}))
                code, out, err = value(made.text(), LABEL, "/result/task/history")
                self.assertEqual((code, out, err.count("\n")), (1, "", 1), err)
                self.assertIn("not JSON compliant", err)

    def test_not_a_trace_exits_two(self) -> None:
        code, out, err = value("hello\n", LABEL, "/result/task/id")
        self.assertEqual((code, out, err.count("\n")), (2, "", 1), err)
        self.assertIn("is not a trace", err)


if __name__ == "__main__":
    unittest.main()
