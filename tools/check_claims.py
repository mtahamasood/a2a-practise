"""G7: every check a validation row names exists in the tree (phase 0 D4, R15; phase 1 D13, R26).

`python -m tools.check_claims` reads the C rows of every `specs/phases/*/validation.md`. A check
is a backticked `path`, `path::Class` or `path::Class::method` in the row's Checks column; the
path is one git tracks.

Every phase's Result says `- Status: open` or `- Status: closed`, once. While the highest-numbered
phase is open, a check of its own that does not exist yet is pending, not a problem. Every earlier
phase must be closed.
"""

import ast
import re
import subprocess
from pathlib import Path
from typing import NamedTuple

ROOT = Path(__file__).resolve().parents[1]

# A fence, after any quote and list marks. A backtick fence's line holds no more backticks.
FENCE = re.compile(
    r"(?P<prefix>[ \t]*(?:(?:>|(?:[-*+]|\d{1,9}[.)])(?=[ \t]))[ \t]*)*)"
    r"(?P<fence>`{3,}(?=[^`]*$)|~{3,})"
)


def without_fences(text: str) -> str:
    """The text with fenced blocks blanked, line for line."""
    lines = []
    fence = ""
    quotes = column = 0  # the quote marks around the fence, and where it starts
    item = False  # whether it opened on a list item's line
    for line in text.split("\n"):
        if fence:
            marks = re.match(rf"(?:[ \t]*>[ \t]?){{0,{quotes}}}", line)
            assert marks is not None  # it can match nothing
            rest = line[marks.end() :]
            body = rest.lstrip()
            indent = len(rest) - len(body)
            # The quote or the list item that holds the fence ends it too.
            if marks[0].count(">") < quotes or (item and body and indent < column):
                fence = ""
            else:
                closes = body.startswith(fence) and not body.rstrip().strip(fence[0])
                if closes and indent < column + 4:
                    fence = ""
                lines.append("")
                continue
        if opening := FENCE.match(line):
            fence = opening["fence"]
            quotes = opening["prefix"].count(">")
            inner = opening["prefix"].rpartition(">")[2]
            if quotes:
                inner = inner.removeprefix(" ")
            column, item = len(inner), bool(inner.strip())
            line = ""
        lines.append(line)
    return "\n".join(lines)


def visible(text: str) -> str:
    """The text without fenced blocks and HTML comments, line for line."""
    return re.sub(
        r"<!--.*?(?:-->|\Z)",
        lambda comment: "\n" * comment[0].count("\n"),
        without_fences(text),
        flags=re.DOTALL,
    )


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


class Report(NamedTuple):
    problems: list[str]
    pending: list[str]
    phase: str  # the highest-numbered one, which the pending checks belong to


def number(phase: Path) -> int:
    digits = re.match(r"\d+", phase.name)
    return int(digits[0]) if digits else -1


def check(root: Path) -> Report:
    problems = []
    pending: list[str] = []
    folders = [path for path in root.glob("specs/phases/*") if path.is_dir()]
    phases = sorted(folders, key=lambda path: (number(path), path.name))
    for phase in phases:
        spec = phase / "validation.md"
        if not spec.is_file():
            problems.append(f"{phase.relative_to(root)}: has no validation.md")
            continue
        text = spec.read_text()
        lines = text.split("\n")
        shown = visible(text).split("\n")
        # One line that looks like a Status, wherever it is, and a reader must see it.
        status = [line for line in lines if re.match(r"\s*[-*+]\s+Status:", line)]
        seen = [line for line in shown if line in status]
        is_open = status == seen == ["- Status: open"]
        if not is_open and not status == seen == ["- Status: closed"]:
            problems.append(
                f"{spec.relative_to(root)}: needs exactly one Status line, "
                f"`- Status: open` or `- Status: closed`; found {status}"
            )
        elif is_open and phase != phases[-1]:
            problems.append(
                f"{spec.relative_to(root)}: must be closed, because {phases[-1].name} exists"
            )
        may_wait = is_open and phase == phases[-1]
        rows = 0
        for line, seen_line in zip(lines, shown, strict=True):
            cells = [cell.strip() for cell in re.split(r"(?<!\\)\|", line)[1:-1]]
            if not cells or not re.search(r"C\d|(?i:\bc\W*\d)", cells[0]):
                continue
            row = f"{spec.relative_to(root)} {cells[0]}"
            if not re.fullmatch(r"C\d+", cells[0]):
                problems.append(f"{row}: a row ID must be C<number> and nothing else")
                continue
            rows += seen_line.lstrip().startswith("|")
            names = re.findall(r"`([^`]+)`", cells[2]) if len(cells) > 2 else []
            if not names:
                problems.append(f"{row}: names no check")
            for name in names:
                if not exists(root, name):
                    missing = pending if may_wait else problems
                    missing.append(f"{row}: {name} does not exist")
                elif not tracked(root, name.split("::")[0]):
                    problems.append(f"{row}: {name} is not tracked by git")
        if not rows:
            problems.append(f"{spec.relative_to(root)}: no claim row found")
    if not folders:
        problems.append("no claim row found in any specs/phases/*/validation.md")
    return Report(problems, pending, phases[-1].name if phases else "")


def main() -> None:
    report = check(ROOT)
    for line in report.pending:
        print(f"G7 pending: {line}")
    for problem in report.problems:
        print(f"G7 problem: {problem}")
    if report.problems:
        raise SystemExit("G7 failed")
    if report.pending:
        # scripts/gate.sh ends with this line.
        print(f"{len(report.pending)} checks pending in {report.phase}")


if __name__ == "__main__":
    main()
