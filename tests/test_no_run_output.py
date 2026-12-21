"""C8: G6 fails on run output, a home-directory path or a secret in a tracked file."""

import tempfile
import unittest
from pathlib import Path

from tests.repo import git
from tools.no_run_output import check_tree

ROOT = Path(__file__).resolve().parents[1]
# Put together here, so that this file does not itself trip G6.
HOME_PATHS = ["/ho" + "me/someone/notes", "see /Us" + "ers/some.one/x"]
SECRETS = [
    "-----BEGIN " + "OPENSSH PRIVATE KEY-----",
    "AK" + "IA" + "A1B2" * 4,
    "gh" + "p_" + "a1" * 18,
    "github_" + "pat_" + "a1_" * 20,
    "sk-" + "ant-api03-" + "a1" * 20,
    "sk-" + "proj-" + "a1" * 20,
    "xox" + "b-1234567890-abcdef",
    "AI" + "za" + "a1" * 17 + "b",
    "ey" + "J" + "a" * 12 + ".ey" + "J" + "b" * 12 + "." + "c" * 12,
]


class NoRunOutputTest(unittest.TestCase):
    def problems(self, name: str, text: str) -> list[str]:
        with tempfile.TemporaryDirectory() as directory:
            repo = Path(directory)
            git(repo, "init", "--quiet")
            (repo / name).parent.mkdir(parents=True, exist_ok=True)
            (repo / name).write_text(text)
            git(repo, "add", "--force", name)
            return check_tree(repo)

    def assert_found(self, name: str, text: str) -> None:
        problems = self.problems(name, text)
        self.assertEqual(len(problems), 1, problems)
        self.assertIn(name, problems[0])

    def test_tracked_run_file_fails(self) -> None:
        for name in ("runs/a/agent.log", "out/tck_report.html", "junitreport.xml"):
            with self.subTest(name):
                self.assert_found(name, "x\n")

    def test_home_path_fails(self) -> None:
        for text in HOME_PATHS:
            with self.subTest(text):
                self.assert_found("note.md", text)
        self.assertEqual(self.problems("note.md", "~/x and /home/<name>/\n"), [])

    def test_secret_shape_fails(self) -> None:
        for secret in SECRETS:
            with self.subTest(secret[:8]):
                self.assert_found("conf.txt", f"key = {secret}\n")
                # The report must not repeat the secret.
                self.assertNotIn(secret, self.problems("conf.txt", secret)[0])

    def test_staged_content_is_judged(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            repo = Path(directory)
            git(repo, "init", "--quiet")
            (repo / "runs").mkdir()
            (repo / "runs" / "agent.log").write_text("x\n")
            (repo / "conf.txt").write_text(f"key = {SECRETS[1]}\n")
            git(repo, "add", "--force", ".")
            # Both are still staged, whatever the working tree says now.
            (repo / "runs" / "agent.log").unlink()
            (repo / "conf.txt").write_text("key = none\n")
            self.assertEqual(
                check_tree(repo),
                ["conf.txt:1: AWS access key", "runs/agent.log: a file under runs/"],
            )

    def test_repository_passes(self) -> None:
        self.assertEqual(check_tree(ROOT), [])


if __name__ == "__main__":
    unittest.main()
