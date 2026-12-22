"""The answers tool shows the value found in the learner's trace (phase 1 D10, C12)."""

import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from typing import Any

from tests.traces import Made, reply, rpc

ROOT = Path(__file__).resolve().parents[1]
SENT = "SendMessage request no A2A-Version"
GOT = "SendMessage reply error -32009"
ERROR = {"id": 1, "error": {"code": -32009, "message": "é\x1b", "a/b~1": [True]}}


def entry(number: int, label: str, at: str, value: Any) -> dict[str, Any]:
    return {
        "id": f"q{number}",
        "question": f"question {number}?",
        "answer": f"answer {number}",
        "evidence": {"label": label, "at": at, "value": value},
    }


def answers(written: Any) -> tuple[int, str, str]:
    made = Made().client(rpc()).agent(reply(ERROR))
    # A second frame with the same label: the first one counts.
    made.client(rpc(), 1).agent(reply({"id": 1, "error": {"code": -32009}}), 1)
    with tempfile.TemporaryDirectory() as directory:
        trace = Path(directory) / "trace.jsonl"
        trace.write_text(made.text())
        path = Path(directory) / "answers.json"
        path.write_text(written if isinstance(written, str) else json.dumps(written))
        done = subprocess.run(
            [sys.executable, "-m", "labtap.answers", str(path), str(trace)],
            cwd=ROOT,
            check=False,
            capture_output=True,
            text=True,
        )
    return done.returncode, done.stdout, done.stderr


GOOD = [
    entry(1, GOT, "status", 200),
    entry(2, GOT, "/error/code", -32009),
    entry(3, GOT, "/error/message", "é\x1b"),
    entry(4, GOT, "/error/a~1b~01/0", True),
    entry(5, SENT, "/method", "SendMessage"),
]


class AnswersTest(unittest.TestCase):
    def test_value_from_the_trace_is_shown(self) -> None:
        code, out, err = answers(GOOD)
        self.assertEqual((code, err), (0, ""), out)
        found = ["200", "-32009", r'"\u00e9\u001b"', "true", '"SendMessage"']
        for number, value in enumerate(found, 1):
            block = (
                f"q{number}: question {number}?\n"
                f"    answer: answer {number}\n"
                f"    in your trace: {value}\n"
            )
            self.assertIn(block, out)

    def test_wrong_value_exits_one(self) -> None:
        wrong = [
            ("status", "200"),
            ("/error/code", -32006),
            ("/error/a~1b~01/0", 1),  # true is not 1
            ("/error/a~1b~01", [1]),
        ]
        for at, value in wrong:
            with self.subTest(at=at, value=value):
                code, out, _ = answers([entry(1, GOT, at, value), GOOD[0]])
                self.assertEqual(code, 1, out)
                self.assertIn(f"expected {json.dumps(value)}", out)
                self.assertIn("in your trace: 200\n", out)  # the others are printed

    def test_missing_label_exits_one(self) -> None:
        missing = [
            entry(1, "card request", "status", 200),
            entry(1, SENT, "status", 200),  # a request has no status
            entry(1, GOT, "/error/data/0/reason", None),
            entry(1, GOT, "/error/a~1b~01/1", True),
            entry(1, GOT, "/error/a~1b~01/-", True),
            entry(1, GOT, "/error/code/0", -32009),
        ]
        for one in missing:
            with self.subTest(**one["evidence"]):
                code, out, err = answers([one, GOOD[0]])
                self.assertEqual((code, err), (1, ""), out)
                self.assertIn("answer: answer 1\n    in your trace: not found", out)
                self.assertIn("in your trace: 200\n", out)

    def test_malformed_answers_file_exits_two(self) -> None:
        no_value = entry(1, GOT, "status", 200)
        del no_value["evidence"]["value"]
        files: tuple[Any, ...] = (
            "{",
            {},
            [],
            [1],
            [no_value],
            [{**GOOD[0], "question": 1}],
            [entry(1, GOT, "error", 1)],
            [entry(1, GOT, "/a~2", 1)],
        )
        for written in files:
            with self.subTest(str(written)):
                code, out, err = answers(written)
                self.assertEqual((code, out, err.count("\n")), (2, "", 1), err)


if __name__ == "__main__":
    unittest.main()
