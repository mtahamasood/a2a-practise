"""G6: no run output, home-directory path or secret in what git tracks (phase 0 D4).

`python tools/no_run_output.py` checks the tracked files as staged in the index; with
`--pre-push <remote>` it reads git's pre-push lines and checks every commit being pushed. Standard
library only, because the hook runs it with the system's Python.
"""

import os
import re
import subprocess
import sys
from pathlib import Path

REPORTS = {
    "tck_report.html",
    "junitreport.xml",
    "compatibility.html",
    "compatibility.json",
}
CONTENT = [
    ("home-directory path", rb"/(?:home|Users)/[A-Za-z0-9_][A-Za-z0-9_.-]*/"),
    ("private key", rb"-----BEGIN [A-Z ]*PRIVATE KEY-----"),
    ("AWS access key", rb"\b(?:AKIA|ASIA)[0-9A-Z]{16}\b"),
    ("GitHub token", rb"\bgh[pousr]_[A-Za-z0-9]{36,}|\bgithub_pat_[A-Za-z0-9_]{50,}"),
    ("API key", rb"\bsk-(?:ant-|proj-)?[A-Za-z0-9_-]{32,}"),
    ("Slack token", rb"\bxox[abprs]-[A-Za-z0-9-]{10,}"),
    ("Google API key", rb"\bAIza[0-9A-Za-z_-]{35}"),
    ("signed token", rb"\beyJ[\w-]{10,}\.eyJ[\w-]{10,}\.[\w-]{10,}"),
]
GITLINK = "160000"
# The id of an empty file, which an index may name without storing it.
EMPTY_BLOB = b"e69de29bb2d1d6434b8b29ae775ad8c2e48c5391"


def git(root: Path, *args: str) -> bytes:
    return subprocess.run(
        ["git", "-C", str(root), *args], check=True, capture_output=True
    ).stdout


def judge(path: str, content: bytes) -> list[str]:
    """What is wrong with one file. A match is named by its kind, never repeated."""
    problems = []
    if path.startswith("runs/"):
        problems.append(f"{path}: a file under runs/")
    elif Path(path).name in REPORTS:
        problems.append(f"{path}: a TCK report")
    for kind, pattern in CONTENT:
        found = re.search(pattern, content)
        if found:
            line = content.count(b"\n", 0, found.start()) + 1
            problems.append(f"{path}:{line}: {kind}")
    return problems


def read_blobs(root: Path, blobs: list[bytes]) -> list[bytes]:
    """Their contents, in order, from one `git cat-file` for all of them."""
    out = subprocess.run(
        ["git", "-C", str(root), "cat-file", "--batch"],
        input=b"".join(blob + b"\n" for blob in blobs),
        check=True,
        capture_output=True,
    ).stdout
    contents = []
    start = 0
    for blob in blobs:
        end = out.index(b"\n", start)
        header = out[start:end].split()
        start = end + 1
        if header[1] == b"missing":
            if blob != EMPTY_BLOB:
                raise SystemExit(f"G6 failed: git has no blob {blob.decode()}")
            contents.append(b"")
            continue
        size = int(header[2])
        contents.append(out[start : start + size])
        start += size + 1
    return contents


def check_tree(root: Path) -> list[str]:
    """What is wrong with the index: what the next commit would hold."""
    paths = []
    blobs = []
    for entry in git(root, "ls-files", "-s", "-z").split(b"\0")[:-1]:
        info, name = entry.split(b"\t", 1)
        mode, blob, _ = info.split()
        if mode.decode() != GITLINK:
            paths.append(os.fsdecode(name))
            blobs.append(blob)
    problems = []
    for path, content in zip(paths, read_blobs(root, blobs), strict=True):
        problems += judge(path, content)
    return problems


def pushed_commits(root: Path, remote: str, local: str, old: str) -> list[str]:
    exclude = ["--not", f"--remotes={remote}"]
    known = subprocess.run(
        ["git", "-C", str(root), "cat-file", "-e", f"{old}^{{commit}}"],
        check=False,
        capture_output=True,
    )
    if known.returncode == 0:
        exclude.append(old)
    return git(root, "rev-list", local, *exclude).decode().split()


def check_push(root: Path, remote: str, lines: list[str]) -> list[str]:
    """Every file each pushed commit adds or changes, even if a later commit removes it."""
    problems: list[str] = []
    seen: set[tuple[str, str]] = set()
    for line in lines:
        _, local, _, old = line.split()
        if set(local) == {"0"}:
            continue  # a branch being deleted
        for commit in pushed_commits(root, remote, local, old):
            fields = git(
                root,
                "diff-tree",
                *("-r", "-m", "-z", "--root", "--no-commit-id", "--no-renames"),
                "--diff-filter=d",
                commit,
            ).split(b"\0")[:-1]
            for info, name in zip(fields[::2], fields[1::2], strict=True):
                _, mode, _, blob, _ = info.decode().split()
                path = os.fsdecode(name)
                if mode == GITLINK or (path, blob) in seen:
                    continue
                seen.add((path, blob))
                content = git(root, "cat-file", "blob", blob)
                problems += [
                    f"{p} (commit {commit[:12]})" for p in judge(path, content)
                ]
    return problems


def main() -> None:
    root = Path(git(Path.cwd(), "rev-parse", "--show-toplevel").decode().strip())
    match sys.argv[1:]:
        case []:
            problems = check_tree(root)
        case ["--pre-push", remote]:
            problems = check_push(root, remote, sys.stdin.read().splitlines())
        case _:
            raise SystemExit("usage: no_run_output.py [--pre-push <remote>]")
    for problem in problems:
        print(f"G6 problem: {problem}", file=sys.stderr)
    if problems:
        raise SystemExit("G6 failed")


if __name__ == "__main__":
    main()
