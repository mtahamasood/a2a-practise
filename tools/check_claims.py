"""G7: every check a validation row names exists in the tree (phase 0 D4, R15).

`python -m tools.check_claims` reads the C rows of every `specs/phases/*/validation.md`. A check
is a backticked `path`, `path::Class` or `path::Class::method` in the row's Checks column; the
path is one git tracks.
"""

import ast
import re
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def tracked(root: Path, path: str) -> bool:
    command = [
        "git",
        "-C",
        str(root),
        "--literal-pathspecs",
        "ls-files",
        "--error-unmatch",
    ]
    return (
        subprocess.run(
            [*command, "--", path], check=False, capture_output=True
        ).returncode
        == 0
    )


def exists(root: Path, check_name: str) -> bool:
    path, *names = check_name.split("::")
    file = root / path
    if not file.is_file():
        return False
    if not names:
        return True
    body = ast.parse(file.read_text()).body
    for name in names:
        for node in body:
            if (
                isinstance(node, ast.ClassDef | ast.FunctionDef | ast.AsyncFunctionDef)
                and node.name == name
            ):
                body = node.body
                break
        else:
            return False
    return True


def check(root: Path) -> list[str]:
    problems = []
    rows = 0
    for spec in sorted(root.glob("specs/phases/*/validation.md")):
        for line in spec.read_text().splitlines():
            cells = [cell.strip() for cell in re.split(r"(?<!\\)\|", line)[1:-1]]
            if not cells or not re.search(r"C\d", cells[0]):
                continue
            row = f"{spec.relative_to(root)} {cells[0]}"
            if not re.fullmatch(r"C\d+", cells[0]):
                problems.append(f"{row}: a row ID must be C<number> and nothing else")
                continue
            rows += 1
            names = re.findall(r"`([^`]+)`", cells[2]) if len(cells) > 2 else []
            if not names:
                problems.append(f"{row}: names no check")
            for name in names:
                if not exists(root, name):
                    problems.append(f"{row}: {name} does not exist")
                elif not tracked(root, name.split("::")[0]):
                    problems.append(f"{row}: {name} is not tracked by git")
    if not rows:
        problems.append("no claim row found in any specs/phases/*/validation.md")
    return problems


def main() -> None:
    problems = check(ROOT)
    for problem in problems:
        print(f"G7 problem: {problem}")
    if problems:
        raise SystemExit("G7 failed")


if __name__ == "__main__":
    main()
