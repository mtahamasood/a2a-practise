"""C9: G7 fails on a claim row whose named check does not exist."""

import tempfile
import unittest
from pathlib import Path

from tests.repo import git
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
                f"| {row} | `not/read` | {checks} | yes |\n"
            )
            git(root, "init", "--quiet")
            git(root, "add", ".")
            (root / "tests" / "untracked.py").write_text(TARGET)
            return check(root)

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
        for row in ("**C3**", "C4a", "C1, C2"):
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
            self.assertEqual(len(check(Path(directory))), 1)

    def test_repository_passes(self) -> None:
        self.assertEqual(check(ROOT), [])


if __name__ == "__main__":
    unittest.main()
