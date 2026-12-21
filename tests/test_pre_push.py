"""C10: the pre-push hook rejects commits that add a file under `runs/`."""

import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

from tests.repo import clean_env, git

ROOT = Path(__file__).resolve().parents[1]


class PrePushTest(unittest.TestCase):
    def setUp(self) -> None:
        scratch = tempfile.TemporaryDirectory()
        self.addCleanup(scratch.cleanup)
        self.repo = Path(scratch.name) / "work"
        remote = Path(scratch.name) / "remote.git"
        git(ROOT, "init", "--quiet", "--bare", str(remote))
        git(ROOT, "init", "--quiet", str(self.repo))
        for name in ("tools/no_run_output.py", "scripts/install-pre-push.sh"):
            (self.repo / name).parent.mkdir(exist_ok=True)
            shutil.copy2(ROOT / name, self.repo / name)
        git(self.repo, "add", ".")
        git(self.repo, "commit", "--quiet", "-m", "base")
        git(self.repo, "remote", "add", "origin", str(remote))
        subprocess.run(
            ["bash", "scripts/install-pre-push.sh"],
            cwd=self.repo,
            env=clean_env(),
            check=True,
        )

    def push(self) -> "subprocess.CompletedProcess[str]":
        return subprocess.run(
            ["git", "-C", str(self.repo), "push", "origin", "HEAD:refs/heads/main"],
            env=clean_env(),
            check=False,
            capture_output=True,
            text=True,
            timeout=60,
        )

    def test_runs_file_rejected(self) -> None:
        first = self.push()
        self.assertEqual(first.returncode, 0, first.stderr)
        (self.repo / "runs").mkdir()
        (self.repo / "runs" / "agent.log").write_text("x\n")
        git(self.repo, "add", "--force", "runs/agent.log")
        git(self.repo, "commit", "--quiet", "-m", "add run output")
        added = self.push()
        self.assertNotEqual(added.returncode, 0)
        self.assertIn("runs/agent.log", added.stderr)
        # Removed again, the file is still in a commit that would be pushed.
        git(self.repo, "rm", "--quiet", "runs/agent.log")
        git(self.repo, "commit", "--quiet", "-m", "remove it")
        removed = self.push()
        self.assertNotEqual(removed.returncode, 0)
        self.assertIn("runs/agent.log", removed.stderr)

    def test_shared_hooks_path_left_alone(self) -> None:
        shared = self.repo.parent / "shared-hooks"
        shared.mkdir()
        git(self.repo, "config", "core.hooksPath", str(shared))
        done = subprocess.run(
            ["bash", "scripts/install-pre-push.sh"],
            cwd=self.repo,
            env=clean_env(),
            check=False,
            capture_output=True,
            text=True,
            timeout=60,
        )
        self.assertEqual(done.returncode, 0, done.stderr)
        self.assertEqual(list(shared.iterdir()), [])
        self.assertEqual(len((done.stdout + done.stderr).splitlines()), 1)

    def test_missing_tool_fails_with_one_line(self) -> None:
        (self.repo / "tools" / "no_run_output.py").unlink()
        pushed = self.push()
        self.assertNotEqual(pushed.returncode, 0)
        ours = [line for line in pushed.stderr.splitlines() if "pre-push:" in line]
        self.assertEqual(len(ours), 1, pushed.stderr)
        self.assertIn("tools/no_run_output.py", ours[0])
        self.assertIn("--no-verify", ours[0])
        self.assertNotIn("can't open file", pushed.stderr)


if __name__ == "__main__":
    unittest.main()
