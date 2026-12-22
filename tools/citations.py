"""G8: citations resolve (phase 1 D10, D11, C13).

A citation is a backticked `root:path` and then a quoted fragment. The roots are `spec` and `tck`
(submodules), `sdk` (the installed `a2a` package) and `lab` (this repository). `python -m
tools.citations` reads README.md, the Markdown under docs/ and the strings of the answers files;
`--list` prints each citation with the line the fragment starts on now.

A `lab` file is one git tracks, other than the document that cites it.

Fenced code blocks are skipped: what they hold is code or output, not a citation. So is a code span
with double backticks, which can therefore show the form of a citation.
"""

import argparse
import importlib.util
import json
import os
import re
import subprocess
from collections.abc import Iterator, Mapping
from pathlib import Path
from typing import NamedTuple

from tools.check_claims import tracked, without_fences

ROOT = Path(__file__).resolve().parents[1]
SUBMODULES = ("spec", "tck")

# A backtick after a single backslash is a character, not the start of a span.
CODE_SPAN = re.compile(r"(?<!`)(?<!(?<!\\)\\)(`+)(?!`)(.+?)(?<!`)\1(?!`)", re.DOTALL)
TARGET = re.compile(r"([A-Za-z][\w-]*):(\S+)")
FRAGMENT = re.compile(r'\s+"([^"]*)"')
NEAR = re.compile(r"\s*(?:spec|tck|sdk|lab):\s*\S")  # meant as a citation
# Where one ends: a blank line, or the next list item.
BREAK = re.compile(r"(\n[ \t]*\n|\n(?=[ \t]*(?:>[ \t]*)*(?:[-*+]|\d{1,9}[.)])[ \t]))")


class Citation(NamedTuple):
    line: int  # in the document
    root: str
    path: str
    fragment: str | None


class Report(NamedTuple):
    problems: list[str]
    found: list[str]  # the citations that resolve, as `--list` prints them


def repository_roots(lab: Path) -> dict[str, Path]:
    spec = importlib.util.find_spec("a2a")  # does not import the SDK
    if spec is None or not spec.submodule_search_locations:
        raise SystemExit("G8 failed: the a2a package is not installed")
    return {
        "spec": lab / "vendor" / "spec",
        "tck": lab / "vendor" / "tck",
        "sdk": Path(spec.submodule_search_locations[0]),
        "lab": lab,
    }


def off_pin(lab: Path, submodule: str) -> str | None:
    """Why the submodule is not at the commit the lab pins, or None."""
    env = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}

    def commit(repo: Path, name: str) -> str | None:
        command = ["git", "-C", str(repo), "rev-parse", "--verify", "--quiet", name]
        done = subprocess.run(
            command, env=env, check=False, capture_output=True, text=True
        )
        return done.stdout.strip() if done.returncode == 0 else None

    pin = commit(lab, f"HEAD:{submodule}")
    if pin is None:
        return f"{submodule}: this repository pins no commit for it"
    # Without its own .git, git would answer for the lab's repository instead.
    if not (lab / submodule / ".git").exists():
        return f"{submodule} is not checked out; pinned at {pin[:12]}"
    head = commit(lab / submodule, "HEAD")
    if head != pin:
        return f"{submodule} is at {str(head)[:12]}, pinned at {pin[:12]}"
    return None


def citations(text: str) -> Iterator[Citation | str]:
    """Each citation in the text, or what is wrong with one."""
    start = 0
    # By paragraph, so that a stray backtick cannot pair with one further down.
    for paragraph in BREAK.split(text):
        position = 0
        while span := CODE_SPAN.search(paragraph, position):
            position = span.end()
            target = TARGET.fullmatch(span[2]) if span[1] == "`" else None
            line = text.count("\n", 0, start + span.start()) + 1
            if target is None:
                if span[1] == "`" and NEAR.match(span[2]):
                    yield f"{line}: `{span[2]}`: not a citation: check its spaces"
                continue
            root, path = target[1], target[2]
            quoted = FRAGMENT.match(paragraph, position)
            known = root in (*SUBMODULES, "sdk", "lab")
            if quoted:
                position = quoted.end()
                fragment = quoted[1]
                # In a block quote, a wrapped fragment picks up the quote marks.
                before = paragraph[: span.start()].rpartition("\n")[2]
                if depth := before[: len(before) - len(before.lstrip(" \t>"))].count(
                    ">"
                ):
                    marks = rf"\n(?:[ \t]*>[ \t]?){{1,{depth}}}"
                    fragment = re.sub(marks, "\n", fragment)
                if known and paragraph[position : position + 1].isalnum():
                    yield f"{line}: `{span[2]}`: the fragment is cut at a quote in it"
                elif known:
                    yield Citation(line, root, path, " ".join(fragment.split()))
                else:
                    yield f"{line}: `{span[2]}`: unknown root"
            elif known:
                yield Citation(line, root, path, None)
        start += len(paragraph)


def resolve(citation: Citation, folder: Path, document: Path) -> int | str:
    """The line the fragment starts on, or why it does not resolve."""
    if citation.fragment is None:
        return "no fragment in quotes after it"
    if not citation.fragment:
        return "the fragment is empty"
    file = (folder / citation.path).resolve()
    if not file.is_relative_to(folder.resolve()):
        return "the path lies outside its root"
    if not file.is_file():
        return "no such file"
    if citation.root == "lab":
        if file == document.resolve():
            return "a document cannot cite itself"
        if not tracked(folder, file.relative_to(folder.resolve()).as_posix()):
            return "git does not track it"
    source = file.read_text(errors="replace")
    words = list(re.finditer(r"\S+", source))
    flat = " ".join(word[0] for word in words)
    at = flat.find(citation.fragment)
    if at < 0:
        return f'"{citation.fragment}" is not found'
    if flat.find(citation.fragment, at + 1) >= 0:
        return f'"{citation.fragment}" is found more than once'
    return source.count("\n", 0, words[flat.count(" ", 0, at)].start()) + 1


def strings(value: object) -> Iterator[str]:
    if isinstance(value, str):
        yield value
    elif isinstance(value, dict | list):
        for item in value.values() if isinstance(value, dict) else value:
            yield from strings(item)


def sections(text: str) -> Iterator[tuple[str, int, int]]:
    """Each `##` section: its heading, first line and the line after its last."""
    lines = text.split("\n")
    heading, first = "", 0
    for number, line in enumerate([*lines, "# end"], 1):
        if re.match(r"##? ", line):
            if heading:
                yield heading, first, number
            heading, first = (line.strip(), number) if line[1] == "#" else ("", 0)


def check(lab: Path, roots: Mapping[str, Path]) -> Report:
    problems: list[str] = []
    found: list[str] = []
    pins: dict[str, str | None] = {}
    total = 0
    documents = [lab / "README.md", *sorted(lab.glob("docs/**/*.md"))]
    answers = sorted(lab.glob("docs/**/*.answers.json"))
    for document in [*documents, *answers]:
        if not document.is_file():
            continue
        name = document.relative_to(lab).as_posix()
        if document in answers:
            try:
                texts = list(strings(json.loads(document.read_text())))
            except json.JSONDecodeError as error:
                problems.append(f"{name}: not JSON: {error}")
                continue
        else:
            texts = [without_fences(document.read_text())]
        cited: list[int] = []
        for text in texts:
            for citation in citations(text):
                total += 1
                if isinstance(citation, str):
                    # A line inside a JSON string is not a line of the file.
                    where = (
                        citation.split(":", 1)[1] if document in answers else citation
                    )
                    problems.append(f"{name}:{where}")
                    continue
                at = name if document in answers else f"{name}:{citation.line}"
                if citation.fragment is not None:
                    cited.append(citation.line)
                root = citation.root
                # Only a vendor/ folder is a submodule with a pin.
                if root in SUBMODULES and roots[root] == lab / "vendor" / root:
                    if root not in pins:
                        pins[root] = off_pin(lab, f"vendor/{root}")
                        if pins[root]:
                            problems.append(f"{pins[root]}")
                    if pins[root]:
                        continue
                line = resolve(citation, roots[root], document)
                target = f"{root}:{citation.path}"
                if isinstance(line, str):
                    problems.append(f"{at}: `{target}`: {line}")
                else:
                    found.append(f'{name}: {target}:{line} "{citation.fragment}"')
        if name.startswith("docs/walkthrough/") and document not in answers:
            for heading, first, after in sections(texts[0]):
                if not any(first <= line < after for line in cited):
                    problems.append(f"{name}:{first}: `{heading}` has no citation")
    if not total:
        problems.append("no citation in README.md, docs/ or the answers files")
    return Report(problems, found)


def main(
    argv: list[str] | None = None,
    lab: Path = ROOT,
    roots: Mapping[str, Path] | None = None,
) -> None:
    parser = argparse.ArgumentParser(prog="python -m tools.citations")
    parser.add_argument("--list", action="store_true", help="print each citation")
    args = parser.parse_args(argv)
    report = check(lab, repository_roots(lab) if roots is None else roots)
    if args.list:
        for line in report.found:
            print(line)
    for problem in report.problems:
        print(f"G8 problem: {problem}")
    if report.problems:
        raise SystemExit("G8 failed")


if __name__ == "__main__":
    main()
