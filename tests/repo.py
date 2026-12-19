"""git in a temporary repository, for the tests that need one."""

import os
import subprocess
from pathlib import Path


def clean_env() -> dict[str, str]:
    """The environment without what would point git or uv back at the real checkout."""
    return {
        name: value
        for name, value in os.environ.items()
        if not name.startswith("GIT_")
        and name not in ("VIRTUAL_ENV", "UV_PROJECT_ENVIRONMENT")
    }


def git(repo: Path, *args: str) -> str:
    identity = ("-c", "user.name=test", "-c", "user.email=test@example.invalid")
    done = subprocess.run(
        ["git", "-C", str(repo), *identity, "-c", "commit.gpgsign=false", *args],
        env=clean_env(),
        check=True,
        capture_output=True,
        text=True,
    )
    return done.stdout.strip()
