"""G9: every lesson's `run` blocks print what the lesson says (phase 1 D12, C14).

`python -m tools.lessons` runs every `docs/lessons/*.md` from the repo root, top to bottom. A
lesson with a problem in its Markdown is not run, and a lesson stops at its first failing block.

A lesson's author writes:
- a marker on the line directly before every `sh`, `bash`, `shell` or `console` fence:
  `<!-- run -->`, `<!-- run: background -->` or `<!-- not run: <reason> -->`;
- after each `run` block, with at most blank lines between, `<!-- expect -->` and, on the next
  line, a `text` or `mermaid` fence with the block's whole stdout (for a background program, its
  first line only). `…` stands for any text in a line, a line of only `…` for any lines;
- each question of `<name>.answers.json` as a list item `- **<id>**: <question>`. The id has no
  space (letters, digits, `.`, `_`, `-`). The question may go on over indented lines. Every list
  item of this form is taken for a question.
"""

import ctypes
import json
import os
import queue
import re
import signal
import subprocess
import tempfile
import threading
from collections.abc import Iterator
from contextlib import contextmanager, suppress
from pathlib import Path
from typing import IO, NamedTuple

ROOT = Path(__file__).resolve().parents[1]
# The longest a block may run; for a background program, the longest wait for its first
# line, and for its exit.
LIMIT_S = 60.0
PR_SET_CHILD_SUBREAPER = 36  # <linux/prctl.h>

SHELLS = ("sh", "bash", "shell", "console")
# A quote or a list item may stand before a fence; a shell fence there needs a marker too.
FENCE = re.compile(
    r"(?P<prefix>[ \t]*(?:>[ \t]?)*(?:(?:[-*+]|\d+[.)])[ \t]+)*)"
    r"(?P<fence>`{3,}(?=[^`]*$)|~{3,})[ \t]*(?P<language>[^\s`]*)"
)
QUOTE = re.compile(r"^[ \t]*(?:>[ \t]?)*")
LIKE_MARKER = re.compile(r"<!--\s*(run|not[\s_-]*run|expect)", re.IGNORECASE)
MARKER = re.compile(r"<!-- (run|run: background|not run: \S.*|expect) -->")
QUESTION = re.compile(r"(?P<indent>[ \t]*)- \*\*(?P<id>\w[\w.-]*)\*\*:(?P<text>\s.*|)")


class Block(NamedTuple):
    line: int
    script: str
    background: bool
    expect: list[str] | None


class Lesson(NamedTuple):
    blocks: list[Block]
    questions: list[tuple[int, str, str]]  # line, id, question
    problems: list[tuple[int, str]]  # line, what is wrong


def inside(line: str, prefix: str) -> str | None:
    """The line without the quote marks and indentation of a fence that opened after
    `prefix`; None if the line has left the quote or list item, which ends the fence.
    """
    marks = re.match(rf"(?:[ \t]*>[ \t]?){{{prefix.count('>')}}}", line)
    if marks is None:
        return None
    text = line[marks.end() :]
    indent = len(text) - len(text.lstrip(" \t"))
    depth = len(re.sub(r".*>[ \t]?", "", prefix))
    return None if text.strip() and indent < depth else text[depth:]


def closes(text: str, fence: str) -> bool:
    bare = text.strip()
    indent = len(text) - len(text.lstrip(" \t"))
    return indent <= 3 and bare.startswith(fence) and not bare.strip(fence[0])


def parse(text: str) -> Lesson:
    lines = text.split("\n")
    lesson = Lesson([], [], [])
    marker: tuple[int, str] | None = None  # the marker on the line before this one
    waiting = False  # the last block is a `run` block, and its `expect` may still come
    question: tuple[int, str] | None = (
        None  # its place in the list, and its indentation
    )
    index = 0
    while index < len(lines):
        number, line = index + 1, lines[index]
        index += 1
        bare = QUOTE.sub("", line).rstrip()
        opener = FENCE.match(line)
        if opener is None:
            if marker is not None:
                lesson.problems.append((marker[0], "no code fence directly after it"))
                marker = None
            if LIKE_MARKER.match(bare):
                exact = MARKER.fullmatch(bare)
                if exact is None:
                    lesson.problems.append((number, f"not a marker: {bare}"))
                else:
                    marker = (number, exact[1])
            if bare and not (marker and marker[1] == "expect"):
                waiting = False
            item = QUESTION.fullmatch(line.rstrip())
            if item:
                question = (len(lesson.questions), item["indent"])
                words = " ".join(item["text"].split())
                lesson.questions.append((number, item["id"], words))
            elif (
                question
                and bare
                and line.startswith(question[1] + " ")
                and not re.match(r"\s*([-*+]|\d+[.)])\s|\s*<!--", line)
            ):
                first, name, words = lesson.questions[question[0]]
                words = " ".join(f"{words} {line}".split())
                lesson.questions[question[0]] = (first, name, words)
            else:
                question = None
            continue
        question = None
        fence, language = opener["fence"], opener["language"]
        body: list[str] = []
        closed = False
        while index < len(lines) and not closed:
            part = inside(lines[index], opener["prefix"])
            if part is None:
                break
            index += 1
            closed = closes(part, fence)
            if not closed:
                body.append(part)
        if not closed:
            lesson.problems.append((number, "the code fence is not closed"))
            break
        kind = marker[1] if marker else ""
        marker = None
        was_waiting, waiting = waiting, False
        if kind == "expect":
            if not was_waiting:
                lesson.problems.append(
                    (number, "an expect that is not right after a run block")
                )
            else:
                if language not in ("text", "mermaid"):
                    lesson.problems.append(
                        (number, "an expect takes a `text` or `mermaid` fence")
                    )
                lesson.blocks[-1] = lesson.blocks[-1]._replace(expect=body)
        elif kind.startswith("run"):
            if language != "sh":
                lesson.problems.append((number, "a run marker takes a `sh` fence only"))
            script = "".join(f"{each}\n" for each in body)
            background = kind == "run: background"
            lesson.blocks.append(Block(number, script, background, None))
            waiting = True
        elif not kind and language.lower() in SHELLS:
            lesson.problems.append((number, f"a `{language}` fence needs a marker"))
    if marker is not None:
        lesson.problems.append((marker[0], "no code fence directly after it"))
    for block in lesson.blocks:
        if wrong := wrong_expectation(block):
            lesson.problems.append((block.line, wrong))
    if not lesson.blocks:
        lesson.problems.append((1, "no run block"))
    return lesson


def wrong_expectation(block: Block) -> str:
    if block.expect is None:
        return "a run block with no expect"
    words = "".join(block.expect)
    if "…" in words and not words.replace("…", "").strip():
        return "an expect of only `…` checks nothing"
    if block.background and len(block.expect) != 1:
        return "a background program's expect holds one line, its first"
    return ""


def matches(expected: list[str], actual: list[str]) -> bool:
    """Whether the whole of `actual` is what `expected` says, line by line."""
    reached = {0}  # how many lines of `actual` the expected lines so far can cover
    for want in expected:
        if want.strip() == "…":
            reached = set(range(min(reached), len(actual) + 1)) if reached else set()
        else:
            pattern = ".*".join(map(re.escape, want.split("…")))
            reached = {
                at + 1
                for at in reached
                if at < len(actual) and re.fullmatch(pattern, actual[at])
            }
    return len(actual) in reached


def lines_of(output: bytes) -> list[str]:
    """The lines of a block's output. SSE ends a line with CR LF, so one CR directly before
    an LF is dropped (phase 3 D4).
    """
    text = output.decode(errors="replace").replace("\r\n", "\n")
    return text.removesuffix("\n").split("\n") if output else []


def shown(title: str, lines: list[str]) -> str:
    return f"\n  {title}:" + "".join(f"\n    {line}" for line in lines)


def read_back(file: IO[bytes]) -> list[str]:
    file.seek(0)
    return lines_of(file.read())


def status(code: int) -> str:
    return f"killed by {signal.Signals(-code).name}" if code < 0 else f"status {code}"


def signal_group(process: "subprocess.Popen[bytes]", signum: signal.Signals) -> None:
    with suppress(ProcessLookupError):
        os.killpg(process.pid, signum)


@contextmanager
def bash(
    script: str, root: Path, stdout: int | IO[bytes], stderr: IO[bytes]
) -> Iterator["subprocess.Popen[bytes]"]:
    """A block in its own process group; on the way out, nothing of the group is left."""
    process = subprocess.Popen(
        ["bash", "-eo", "pipefail", "-c", script],
        cwd=root,
        stdin=subprocess.DEVNULL,
        stdout=stdout,
        stderr=stderr,
        start_new_session=True,
    )
    try:
        yield process
    finally:
        signal_group(process, signal.SIGKILL)
        process.wait()


def run_block(block: Block, root: Path, limit_s: float) -> str:
    """Runs a foreground block; returns what is wrong, or ""."""
    assert block.expect is not None
    # Files, not pipes: a child that the block leaves behind cannot hold the gate.
    with tempfile.TemporaryFile() as out, tempfile.TemporaryFile() as err:
        with bash(block.script, root, out, err) as process:
            try:
                code = process.wait(timeout=limit_s)
                wrong = f"the block failed: {status(code)}" if code else ""
            except subprocess.TimeoutExpired:
                wrong = f"the block ran longer than {limit_s:g} s"
        actual = read_back(out)
        if not wrong and not matches(block.expect, actual):
            wrong = "the output differs"
        if not wrong:
            return ""
        return (
            wrong
            + shown("expected", block.expect)
            + shown("actual", actual)
            + shown("stderr", read_back(err))
        )


def drain(stream: IO[bytes], first: "queue.Queue[bytes]") -> None:
    """Passes on the first line, then reads the rest away, so that the program never blocks."""
    first.put(stream.readline())
    while stream.read(4096):
        pass
    stream.close()


@contextmanager
def background(
    block: Block, root: Path, limit_s: float, problems: list[tuple[int, str]]
) -> Iterator[bool]:
    """Keeps a program up; yields whether its first line came as expected.

    On the way out it gets SIGINT and must exit 0.
    """
    assert block.expect is not None
    first: queue.Queue[bytes] = queue.Queue()
    with (
        tempfile.TemporaryFile() as err,
        bash(block.script, root, subprocess.PIPE, err) as process,
    ):
        assert process.stdout is not None
        threading.Thread(
            target=drain, args=(process.stdout, first), daemon=True
        ).start()
        try:
            line = first.get(timeout=limit_s)
        except queue.Empty:
            line = None
        up = line is not None and matches(block.expect, lines_of(line))
        wrong = ""
        if line is None:
            wrong = f"the background program printed no line in {limit_s:g} s"
        elif not line:
            with suppress(subprocess.TimeoutExpired):
                process.wait(timeout=limit_s)
            code = process.poll()
            ended = "is still running" if code is None else status(code)
            wrong = f"the background program printed nothing: {ended}"
        elif not up:
            wrong = "the background program's first line differs"
            wrong += shown("expected", block.expect)
            wrong += shown("actual", lines_of(line))
        try:
            yield up
        finally:
            if up:
                wrong = stop(process, limit_s)
            if wrong:
                signal_group(process, signal.SIGKILL)
                process.wait()
                wrong += shown("stderr", read_back(err))
                problems.append((block.line, wrong))


def stop(process: "subprocess.Popen[bytes]", limit_s: float) -> str:
    """SIGINT to the whole group, so that the program gets it behind bash too."""
    if process.poll() is not None:
        return "the background program ended before the end of the lesson, " + status(
            process.returncode
        )
    signal_group(process, signal.SIGINT)
    try:
        code = process.wait(timeout=limit_s)
    except subprocess.TimeoutExpired:
        return f"the background program did not exit within {limit_s:g} s of SIGINT"
    if code:
        return f"the background program must exit 0 on SIGINT: {status(code)}"
    return ""


def run_lesson(
    blocks: list[Block], root: Path, limit_s: float
) -> list[tuple[int, str]]:
    problems: list[tuple[int, str]] = []

    def run_from(index: int) -> None:
        if index == len(blocks):
            return
        block = blocks[index]
        if block.background:
            # Nested, so that programs stop in reverse order, after every later block.
            with background(block, root, limit_s, problems) as up:
                if up:
                    run_from(index + 1)
        elif wrong := run_block(block, root, limit_s):
            problems.append((block.line, wrong))
        else:
            run_from(index + 1)

    run_from(0)
    return problems


def check_questions(path: Path, lesson: Lesson) -> list[tuple[int, str]]:
    """The lesson shows the ids and questions of its answers file, and no others."""
    problems = []
    shown_here: dict[str, tuple[int, str]] = {}
    for line, name, words in lesson.questions:
        if name in shown_here:
            problems.append((line, f"question {name} is there twice"))
        shown_here[name] = (line, words)
    answers = path.with_suffix(".answers.json")
    if not answers.is_file():
        if shown_here:
            line = lesson.questions[0][0]
            problems.append((line, f"questions, but no answers file {answers.name}"))
        return problems
    try:
        entries = json.loads(answers.read_text(encoding="utf-8"))
        if not isinstance(entries, list):
            raise TypeError("not a list")
        asked: dict[str, str] = {}
        for entry in entries:
            name, words = entry["id"], " ".join(entry["question"].split())
            if not isinstance(name, str):
                raise TypeError(f"id {name!r} is not text")
            if name in asked:
                raise ValueError(f"id {name} is there twice")
            asked[name] = words
    except (ValueError, TypeError, KeyError, AttributeError) as error:
        wrong = f"{answers.name} is not a list of questions: {error!r}"
        return [*problems, (1, wrong)]
    for name in sorted(asked.keys() | shown_here.keys()):
        line, words = shown_here.get(name, (1, ""))
        if name not in asked:
            problems.append((line, f"question {name} is not in {answers.name}"))
        elif name not in shown_here:
            wrong = f"question {name} of {answers.name} is not shown: {asked[name]}"
            problems.append((line, wrong))
        elif words != asked[name]:
            wrong = f"question {name} differs from {answers.name}"
            wrong += shown("expected", [asked[name]]) + shown("actual", [words])
            problems.append((line, wrong))
    return problems


def check(root: Path, limit_s: float = LIMIT_S) -> list[str]:
    paths = sorted(root.glob("docs/lessons/*.md"))
    if not paths:
        return ["docs/lessons: no lesson"]
    problems = []
    # A shell that starts us in the background leaves SIGINT ignored, and a program would
    # inherit that. A handler of our own is reset to the default in the programs.
    before = signal.getsignal(signal.SIGINT)
    if before == signal.SIG_IGN:
        signal.signal(signal.SIGINT, signal.default_int_handler)
    try:
        for path in paths:
            lesson = parse(path.read_text(encoding="utf-8"))
            found = lesson.problems + check_questions(path, lesson)
            if not lesson.problems:
                found += run_lesson(lesson.blocks, root, limit_s)
            name = path.relative_to(root)
            problems += [f"{name}:{line}: {wrong}" for line, wrong in found]
    finally:
        signal.signal(signal.SIGINT, before)
    return problems


def adopt_orphans() -> None:
    """A block's child that leaves its group, and then loses its parent, becomes ours."""
    libc = ctypes.CDLL(None, use_errno=True)
    if libc.prctl(PR_SET_CHILD_SUBREAPER, 1, 0, 0, 0):
        raise SystemExit(f"G9 failed: prctl: {os.strerror(ctypes.get_errno())}")


def kill_children() -> None:
    """Kills every child, and what each death hands on to us. Only for `main`, whose
    process starts nothing but blocks.
    """
    with suppress(ChildProcessError):  # raised once no child is left
        while True:
            for listed in Path("/proc/self/task").glob("*/children"):
                for pid in listed.read_text().split():
                    os.kill(int(pid), signal.SIGKILL)
            os.waitpid(-1, 0)


def stop_on_signal(signum: int, frame: object) -> None:
    raise SystemExit(f"G9 failed: stopped by {signal.Signals(signum).name}")


def main() -> None:
    # The blocks are in their own groups: only we can stop them, so leave by the way
    # that does. A closed terminal sends SIGHUP.
    for signum in (signal.SIGTERM, signal.SIGHUP):
        signal.signal(signum, stop_on_signal)
    adopt_orphans()
    try:
        problems = check(ROOT)
    finally:
        kill_children()
    for problem in problems:
        print(f"G9 problem: {problem}")
    if problems:
        raise SystemExit("G9 failed")


if __name__ == "__main__":
    main()
