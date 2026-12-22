"""C1: `scripts/bootstrap.sh` holds the two submodules to their pins and leaves them clean.

Every test works on a temporary clone of this checkout, so the real submodules are never touched.
The full run is offline: it needs the uv cache a real bootstrap has already filled.
"""

import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

from tests.repo import clean_env, git

ROOT = Path(__file__).resolve().parents[1]
SUBMODULES = ("vendor/spec", "vendor/tck")
# Taken from the working tree, so that uncommitted changes are what gets tested.
UNDER_TEST = (
    "scripts/bootstrap.sh",
    "scripts/install-pre-push.sh",
    "pyproject.toml",
    "uv.lock",
    ".python-version",
    ".gitignore",
    "tools/tck-requirements.txt",
)


class PinTest(unittest.TestCase):
    def setUp(self) -> None:
        scratch = tempfile.TemporaryDirectory()
        self.addCleanup(scratch.cleanup)
        self.lab = Path(scratch.name) / "lab"
        git(ROOT, "clone", "--quiet", str(ROOT), str(self.lab))
        for path in SUBMODULES:
            git(
                ROOT,
                "clone",
                "--quiet",
                "--no-checkout",
                str(ROOT / path),
                str(self.lab / path),
            )
            git(
                self.lab / path,
                "checkout",
                "--quiet",
                git(ROOT, "rev-parse", f"HEAD:{path}"),
            )
        for name in UNDER_TEST:
            if (ROOT / name).exists():
                (self.lab / name).parent.mkdir(exist_ok=True)
                shutil.copy2(ROOT / name, self.lab / name)

    def bootstrap(self) -> "subprocess.CompletedProcess[str]":
        return subprocess.run(
            ["bash", str(self.lab / "scripts" / "bootstrap.sh")],
            check=False,
            env={**clean_env(), "UV_OFFLINE": "1"},
            capture_output=True,
            text=True,
            timeout=600,
        )

    def assert_stopped(
        self, done: "subprocess.CompletedProcess[str]", *fragments: str
    ) -> None:
        self.assertNotEqual(done.returncode, 0, done.stderr)
        self.assertEqual(len(done.stderr.splitlines()), 1, done.stderr)
        for fragment in fragments:
            self.assertIn(fragment, done.stderr)
        self.assertFalse((self.lab / ".venv").exists())
        self.assertFalse((self.lab / ".tck-venv").exists())

    def test_wrong_pin_stops(self) -> None:
        for path in SUBMODULES:
            with self.subTest(path):
                pin = git(self.lab / path, "rev-parse", "HEAD")
                git(
                    self.lab / path,
                    "commit",
                    "--quiet",
                    "--allow-empty",
                    "-m",
                    "off the pin",
                )
                self.assert_stopped(self.bootstrap(), path, pin[:12])
                git(self.lab / path, "checkout", "--quiet", pin)

    def test_staged_pin_hint_unstages_first(self) -> None:
        # `git submodule update` follows the index, so alone it leaves a staged move in place.
        for path in SUBMODULES:
            with self.subTest(path):
                pin = git(self.lab / path, "rev-parse", "HEAD")
                git(
                    self.lab / path,
                    "commit",
                    "--quiet",
                    "--allow-empty",
                    "-m",
                    "off the pin",
                )
                git(self.lab, "add", path)
                self.assert_stopped(
                    self.bootstrap(),
                    f"git restore --staged {path} && git submodule update --init",
                )
                git(self.lab, "restore", "--staged", path)
                git(self.lab / path, "checkout", "--quiet", pin)

    def test_missing_submodule_stops(self) -> None:
        for path in SUBMODULES:
            with self.subTest(path):
                aside = self.lab.parent / "aside"
                (self.lab / path).rename(aside)
                try:
                    # A clone without --recurse-submodules leaves an empty directory.
                    (self.lab / path).mkdir()
                    self.assert_stopped(
                        self.bootstrap(), path, "git submodule update --init"
                    )
                finally:
                    (self.lab / path).rmdir()
                    aside.rename(self.lab / path)

    def test_vendor_stays_clean_with_ignored(self) -> None:
        # Twice: a second run must work over the environments the first one left.
        for run in ("first run", "second run"):
            done = self.bootstrap()
            self.assertEqual(done.returncode, 0, f"{run}: {done.stderr}")
            self.assertEqual(
                done.stdout.splitlines()[-1:],
                ['bootstrap: done; next, see "Start the reference agent" in README.md'],
            )
        self.assertTrue((self.lab / ".tck-venv" / "bin" / "pytest").exists())
        for path in SUBMODULES:
            with self.subTest(path):
                self.assertEqual(
                    git(self.lab / path, "status", "--porcelain", "--ignored"), ""
                )


if __name__ == "__main__":
    unittest.main()
