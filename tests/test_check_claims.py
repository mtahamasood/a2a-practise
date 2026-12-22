"""G7: a claim row names checks that exist (phase 0 C9); an open phase's may be pending (C15)."""

import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from tests.repo import clean_env, git
from tools.check_claims import check

ROOT = Path(__file__).resolve().parents[1]
TARGET = "class Case:\n    def test_one(self) -> None: ...\n"


class ClaimsTest(unittest.TestCase):
    def problems(self, checks: str, row: str = "C1") -> list[str]:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "tests").mkdir()
            (root / "tests" / "test_a.py").write_text(TARGET)
            phase = root / "specs" / "phases" / "00-x"
            phase.mkdir(parents=True)
            (phase / "validation.md").write_text(
                "| Row | Claim | Checks | Claim? |\n| --- | --- | --- | --- |\n"
                f"| {row} | `not/read` | {checks} | yes |\n\n- Status: closed\n"
            )
            git(root, "init", "--quiet")
            git(root, "add", ".")
            (root / "tests" / "untracked.py").write_text(TARGET)
            return check(root).problems

    def test_missing_target_fails(self) -> None:
        self.assertEqual(self.problems("`tests/test_a.py::Case::test_one`"), [])
        for name in (
            "tests/test_b.py",
            "tests/test_a.py::Other",
            "tests/test_a.py::Case::test_two",
            "tests/test_a.py::test_one",
        ):
            with self.subTest(name):
                problems = self.problems(f"`tests/test_a.py`, `{name}`")
                self.assertEqual(len(problems), 1, problems)
                self.assertIn(name, problems[0])

    def test_row_naming_nothing_fails(self) -> None:
        for checks in ("", "a test, later"):
            with self.subTest(checks):
                problems = self.problems(checks)
                self.assertEqual(len(problems), 1, problems)
                self.assertIn("C1", problems[0])

    def test_malformed_row_id_fails(self) -> None:
        for row in ("**C3**", "C4a", "C1, C2", "c3", "C 3"):
            with self.subTest(row):
                problems = self.problems("`tests/test_b.py`", row)
                # The bad row, and, with no other row in the file, no claim row.
                self.assertIn(row, problems[0])
                self.assertEqual(len(problems), 2, problems)

    def test_untracked_file_fails(self) -> None:
        for name in ("tests/untracked.py", "tests/untracked.py::Case::test_one"):
            with self.subTest(name):
                problems = self.problems(f"`{name}`")
                self.assertEqual(len(problems), 1, problems)
                self.assertIn(name, problems[0])
                self.assertIn("not tracked", problems[0])

    def test_no_rows_fails(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            self.assertEqual(len(check(Path(directory)).problems), 1)

    def test_repository_passes(self) -> None:
        self.assertEqual(check(ROOT).problems, [])


OPEN, CLOSED = "- Status: open\n", "- Status: closed\n"
HERE = "`tests/test_a.py::Case::test_one`"
MISSING = "`tests/test_a.py::Case::test_two`"


class PendingTest(unittest.TestCase):
    def setUp(self) -> None:
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.root = Path(directory.name)
        (self.root / "tests").mkdir()
        (self.root / "tests" / "test_a.py").write_text(TARGET)
        git(self.root, "init", "--quiet")
        git(self.root, "add", ".")

    def phase(self, name: str, status: str, checks: str = HERE) -> None:
        folder = self.root / "specs" / "phases" / name
        folder.mkdir(parents=True, exist_ok=True)
        (folder / "validation.md").write_text(
            f"| C1 | a claim | {checks} | yes |\n\n## Result\n\n{status}"
        )

    def assert_one_problem(self, *parts: str) -> None:
        report = check(self.root)
        self.assertEqual(len(report.problems), 1, report)
        for part in parts:
            self.assertIn(part, report.problems[0])
        self.assertEqual(report.pending, [])

    def test_open_last_phase_is_pending(self) -> None:
        # By number, not by name: "10-z" sorts before "9-y" as text.
        self.phase("9-y", CLOSED)
        self.phase("10-z", OPEN, f"{HERE}, {MISSING}, `tests/test_b.py`")
        report = check(self.root)
        self.assertEqual(report.problems, [])
        self.assertEqual(len(report.pending), 2, report)
        self.assertIn("tests/test_a.py::Case::test_two", report.pending[0])
        self.assertIn("tests/test_b.py", report.pending[1])
        self.assertEqual(report.phase, "10-z")

    def test_earlier_phase_must_be_closed(self) -> None:
        self.phase("00-x", OPEN)
        self.phase("01-y", OPEN)
        self.assert_one_problem("00-x", "closed")
        self.phase("00-x", CLOSED, MISSING)
        self.assert_one_problem("00-x", "test_two")
        # Only the last phase may wait, even while an earlier one says `open`.
        self.phase("00-x", OPEN, MISSING)
        report = check(self.root)
        self.assertEqual((len(report.problems), report.pending), (2, []), report)
        # Each phase needs a row of its own, not one in a fence or a comment.
        row = "| C1 | a claim | `tests/test_a.py` | yes |"
        for rows in ("", f"```\n{row}\n```", f"<!--\n{row}\n-->"):
            with self.subTest(rows):
                spec = self.root / "specs" / "phases" / "01-y" / "validation.md"
                spec.write_text(f"{rows}\n\n{OPEN}")
                self.phase("00-x", CLOSED)
                self.assert_one_problem("01-y", "no claim row")
        self.phase("01-y", OPEN)
        # A next phase that has a folder but no validation.md yet is still the last phase.
        self.phase("00-x", CLOSED)
        (self.root / "specs" / "phases" / "02-z").mkdir()
        problems = check(self.root).problems
        self.assertEqual(len(problems), 2, problems)
        self.assertIn("01-y", problems[0])
        self.assertIn("02-z", problems[1])

    def test_closed_or_missing_status_fails(self) -> None:
        self.phase("00-x", CLOSED, MISSING)
        self.assert_one_problem("test_two")
        for status in (
            "",
            "- Status: Open\n",
            "- Status: open, nearly\n",
            f"```text\n{CLOSED}```\n",
            f"<!--\n{CLOSED}-->\n",
        ):
            with self.subTest(status):
                self.phase("00-x", status)
                self.assert_one_problem("00-x", "Status")

    def test_two_status_lines_fail(self) -> None:
        for status in (
            OPEN + CLOSED,
            CLOSED + OPEN,
            OPEN + OPEN,
            f"{OPEN}  {CLOSED}",
            f"{OPEN}* Status: closed\n",
            f"{CLOSED}```\n{OPEN}```\n",
        ):
            with self.subTest(status):
                self.phase("00-x", status)
                self.assert_one_problem("00-x", "Status")

    def test_row_naming_nothing_fails_while_open(self) -> None:
        self.phase("00-x", OPEN, "a test, later")
        self.assert_one_problem("C1", "names no check")

    def test_gate_ends_with_the_pending_count(self) -> None:
        """The real gate.sh and G7 on this small tree; the other gates are stubs that pass."""
        for name in ("scripts/gate.sh", "tools/__init__.py", "tools/check_claims.py"):
            (self.root / name).parent.mkdir(exist_ok=True)
            shutil.copy(ROOT / name, self.root / name)
        stubs = self.root / ".venv" / "bin"
        stubs.mkdir(parents=True)
        for name in ("ruff", "mypy", "python"):
            (stubs / name).write_text(
                "#!/bin/sh\n"
                f'case "$*" in *check_claims*) exec {sys.executable} "$@" ;; esac\n'
            )
            os.chmod(stubs / name, 0o755)

        def gate() -> tuple[int, str]:
            done = subprocess.run(
                [self.root / "scripts" / "gate.sh"],
                env=clean_env(),
                check=False,
                capture_output=True,
                text=True,
            )
            return done.returncode, done.stdout

        self.phase("00-x", OPEN, f"{MISSING}, `tests/test_b.py`")
        status, output = gate()
        self.assertEqual(status, 0, output)
        self.assertIn("test_two", output)
        self.assertEqual(
            output.splitlines()[-1], "gate: all passed; 2 checks pending in 00-x"
        )
        self.phase("00-x", CLOSED)
        self.assertEqual(gate()[1].splitlines()[-1], "gate: all passed")
        self.phase("00-x", CLOSED, MISSING)
        status, output = gate()
        self.assertEqual(status, 1, output)
        self.assertIn("test_two", output)


if __name__ == "__main__":
    unittest.main()
