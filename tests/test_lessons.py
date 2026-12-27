"""G9: a lesson's `run` blocks print what the lesson says, and leave nothing behind (phase 1 C14).

The lessons here are made up, each in its own temporary directory. No port is used.
"""

import json
import os
import re
import selectors
import shlex
import signal
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from labtap.frames import Frame
from labtap.show import note_keys, read_notes
from tools.lessons import ROOT, check, parse

# The longest any one wait may take before the test fails.
LIMIT_S = 30.0

# A background program: one line, then up until SIGINT; exits with its first argument.
# It relies on Python's own SIGINT handler, as most programs do. The wake-up fd, unlike
# `signal.pause`, also sees a signal that lands before the wait begins.
SERVE = """\
import os, select, signal, sys
reader, writer = os.pipe()
os.set_blocking(writer, False)
signal.set_wakeup_fd(writer)
try:
    open("pid", "w").write(str(os.getpid()))
    print("ready 1", flush=True)
    select.select([reader], [], [])
except KeyboardInterrupt:
    pass
sys.exit(int(sys.argv[1]))
"""
PYTHON = shlex.quote(sys.executable)
# G9 as the gate starts it, on the made-up lessons.
G9 = (
    "import pathlib, sys, tools.lessons as g9; "
    "g9.ROOT = pathlib.Path(sys.argv[1]); g9.main()"
)


def run(script: str, expect: str | None, marker: str = "run") -> str:
    block = f"<!-- {marker} -->\n```sh\n{script}\n```\n"
    if expect is None:
        return block
    return f"{block}\n<!-- expect -->\n```text\n{expect}```\n"


def background(script: str, expect: str = "ready …\n") -> str:
    return run(script, expect, "run: background")


class LessonsTest(unittest.TestCase):
    def setUp(self) -> None:
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.root = Path(directory.name)
        self.lessons = self.root / "docs" / "lessons"
        self.lessons.mkdir(parents=True)
        (self.root / "serve.py").write_text(SERVE)

    def problems(self, text: str, limit_s: float = LIMIT_S) -> list[str]:
        (self.lessons / "01-x.md").write_text(text)
        return check(self.root, limit_s)

    def assert_passes(self, text: str) -> None:
        self.assertEqual(self.problems(text), [])

    def assert_fails(self, text: str, *parts: str, limit_s: float = LIMIT_S) -> None:
        problems = self.problems(text, limit_s)
        self.assertEqual(len(problems), 1, problems)
        self.assertIn("docs/lessons/01-x.md:", problems[0])
        for part in parts:
            self.assertIn(part, problems[0])

    def test_lesson_01_shows_notes_check_and_answers(self) -> None:
        for name in (
            "lessons/01-first-message.answers.json",
            "walkthrough/01-first-message.md",
        ):
            self.assertTrue((ROOT / "docs" / name).is_file(), name)
        lesson = parse((ROOT / "docs/lessons/01-first-message.md").read_text("utf-8"))
        self.assertEqual(lesson.problems, [])
        for command in (
            "show --notes docs/walkthrough/01-first-message.md runs/lesson-01.jsonl",
            "show --mermaid runs/lesson-01.jsonl",
            "check runs/lesson-01.jsonl",
            "answers docs/lessons/01-first-message.answers.json runs/lesson-01.jsonl",
        ):
            wanted = f"labtap.{command}\n"
            self.assertTrue(
                any(wanted in block.script for block in lesson.blocks),
                f"no run block holds {wanted}",
            )

    def test_lesson_02_shows_notes_check_schema_and_answers(self) -> None:
        for name in (
            "lessons/02-task-lifecycle.answers.json",
            "walkthrough/02-task-lifecycle.md",
        ):
            self.assertTrue((ROOT / "docs" / name).is_file(), name)
        lesson = parse((ROOT / "docs/lessons/02-task-lifecycle.md").read_text("utf-8"))
        self.assertEqual(lesson.problems, [])
        for command in (
            "show --notes docs/walkthrough/02-task-lifecycle.md runs/lesson-02.jsonl",
            "show --mermaid runs/lesson-02.jsonl",
            "check runs/lesson-02.jsonl",
            "schema runs/lesson-02.jsonl",
            "answers docs/lessons/02-task-lifecycle.answers.json runs/lesson-02.jsonl",
        ):
            wanted = f"labtap.{command}\n"
            self.assertTrue(
                any(wanted in block.script for block in lesson.blocks),
                f"no run block holds {wanted}",
            )
        # Every frame of the lesson has a note; G9 ties this line to a real run.
        last = "frames: 20; without a note: 0; notes not used: none"
        ends = [
            (block.expect or [""])[-1]
            for block in lesson.blocks
            if "show --notes " in block.script
        ]
        self.assertEqual(ends, [last])

    def test_lesson_02_shows_every_step(self) -> None:
        """The replies in the diagram, which G9 ties to a real run, are D6's ten."""
        lesson = parse((ROOT / "docs/lessons/02-task-lifecycle.md").read_text("utf-8"))
        command = "labtap.show --mermaid runs/lesson-02.jsonl\n"
        replies = [
            line.partition("Agent->>Client: ")[2]
            for block in lesson.blocks
            if command in block.script
            for line in block.expect or []
            if "Agent->>Client: " in line
        ]
        self.assertEqual(
            replies,
            [
                "SendMessage reply message",
                "SendMessage reply task TASK_STATE_REJECTED",
                "SendMessage reply task TASK_STATE_INPUT_REQUIRED",
                "SendMessage reply task TASK_STATE_COMPLETED",
                "GetTask reply task TASK_STATE_COMPLETED",
                "SendMessage reply task TASK_STATE_WORKING",
                "GetTask reply task TASK_STATE_WORKING",
                "CancelTask reply task TASK_STATE_CANCELED",
                "ListTasks reply tasks 2",
                "SendMessage reply error -32004",
            ],
        )

    def test_lesson_03_shows_notes_check_schema_and_answers(self) -> None:
        for name in (
            "lessons/03-streaming.answers.json",
            "walkthrough/03-streaming.md",
        ):
            self.assertTrue((ROOT / "docs" / name).is_file(), name)
        lesson = parse((ROOT / "docs/lessons/03-streaming.md").read_text("utf-8"))
        self.assertEqual(lesson.problems, [])
        notes = "show --by-connection --notes docs/walkthrough/03-streaming.md"
        for command in (
            f"{notes} runs/lesson-03.jsonl",
            "show --by-connection --mermaid runs/lesson-03.jsonl",
            "show runs/lesson-03.jsonl | tail -n 10",
            "check runs/lesson-03.jsonl",
            "schema runs/lesson-03.jsonl",
            "answers docs/lessons/03-streaming.answers.json runs/lesson-03.jsonl",
        ):
            wanted = f"labtap.{command}\n"
            self.assertTrue(
                any(wanted in block.script for block in lesson.blocks),
                f"no run block holds {wanted}",
            )
        # Every frame of the lesson has a note; G9 ties this line to a real run.
        last = "frames: 27; without a note: 0; notes not used: none"
        ends = [
            (block.expect or [""])[-1]
            for block in lesson.blocks
            if "show --by-connection --notes " in block.script
        ]
        self.assertEqual(ends, [last])
        # And the walkthrough has one for each frame of the diagram, and no other.
        walkthrough = ROOT / "docs/walkthrough/03-streaming.md"
        found, twice = read_notes(walkthrough.read_text("utf-8"))
        self.assertEqual(twice, [])
        labels = [
            line.partition(": ")[2]
            for block in lesson.blocks
            if "show --by-connection --mermaid " in block.script
            for line in block.expect or []
            if "->>" in line
        ]
        keys = note_keys(
            [Frame(0, 0.0, 0, "client", label, "event") for label in labels], found
        )
        without = [label for label, key in zip(labels, keys, strict=True) if not key]
        self.assertEqual((len(keys), without), (27, []))
        self.assertEqual(set(found) - set(keys), set())
        answers = ROOT / "docs/lessons/03-streaming.answers.json"
        self.assertEqual(
            [entry["id"] for entry in json.loads(answers.read_text("utf-8"))],
            [
                *("predict-first", "predict-leave", "predict-missed"),
                *("predict-parts", "predict-again", "check-finished", "check-whole"),
            ],
        )
        # The three experiments, at their own tap.
        self.assertEqual(
            [
                name
                for block in lesson.blocks
                if "http://127.0.0.1:9997/" in block.script
                for name in re.findall(r'"messageId":"([^"]+)"', block.script)
            ],
            ["lab-message-1", "lab-ask-1", "tck-stream-artifact-chunked-1"],
        )

    def test_lesson_03_shows_every_step(self) -> None:
        """D5's six steps are sent, and the diagram, which G9 ties to a real run, shows
        their frames under their connections.
        """
        lesson = parse((ROOT / "docs/lessons/03-streaming.md").read_text("utf-8"))
        sent = [
            name
            for block in lesson.blocks
            if "http://127.0.0.1:9998/" in block.script
            for name in re.findall(r'"(?:method|messageId)":"([^"]+)"', block.script)
        ]
        self.assertEqual(
            sent,
            [
                *("SendStreamingMessage", "tck-stream-artifact-text-1"),
                *("SendStreamingMessage", "lab-stream-1"),
                *("SendMessage", "lab-next-1"),
                *("SubscribeToTask", "SendMessage", "lab-next-2"),
                "GetTask",
                "SubscribeToTask",
            ],
        )
        command = "labtap.show --by-connection --mermaid runs/lesson-03.jsonl\n"
        arrows = [
            line.strip()
            for block in lesson.blocks
            if command in block.script
            for line in block.expect or []
        ]
        out, back = "Client->>Agent: ", "Agent->>Client: "
        send = "SendStreamingMessage"
        sub = "SubscribeToTask"
        expected = ["sequenceDiagram"]
        for conn, frames in enumerate(
            (
                (
                    f"{out}{send} request A2A-Version=1.0",
                    f"{back}{send} stream start",
                    f"{back}{send} event task TASK_STATE_SUBMITTED",
                    f"{back}{send} event statusUpdate TASK_STATE_WORKING",
                    f"{back}{send} event artifactUpdate",
                    f"{back}{send} event statusUpdate TASK_STATE_COMPLETED",
                    f"{back}{send} stream end",
                ),
                (
                    f"{out}{send} request A2A-Version=1.0",
                    f"{back}{send} stream start",
                    f"{back}{send} event task TASK_STATE_SUBMITTED",
                    f"{back}{send} event statusUpdate TASK_STATE_WORKING",
                    f"{back}{send} event artifactUpdate",
                    f"{back}{send} stream cut by client",
                ),
                (
                    f"{out}SendMessage request A2A-Version=1.0",
                    f"{back}SendMessage reply message",
                ),
                (
                    f"{out}{sub} request A2A-Version=1.0",
                    f"{back}{sub} stream start",
                    f"{back}{sub} event task TASK_STATE_WORKING",
                    f"{back}{sub} event artifactUpdate",
                    f"{back}{sub} event statusUpdate TASK_STATE_COMPLETED",
                    f"{back}{sub} stream end",
                ),
                (
                    f"{out}SendMessage request A2A-Version=1.0",
                    f"{back}SendMessage reply message",
                ),
                (
                    f"{out}GetTask request A2A-Version=1.0",
                    f"{back}GetTask reply task TASK_STATE_COMPLETED",
                ),
                (
                    f"{out}{sub} request A2A-Version=1.0",
                    f"{back}{sub} reply error -32004",
                ),
            )
        ):
            expected += [f"Note over Client,Agent: connection {conn}", *frames]
        self.assertEqual(arrows, expected)

    def test_wrong_or_extra_output_fails(self) -> None:
        script = "printf 'one\\ntwo (3 ms)\\nthree\\n'; echo noise >&2; ls serve.py"
        for expect in (
            "one\ntwo (3 ms)\nthree\nserve.py\n",
            "one\ntwo (… ms)\nthree\n…\n",
            "…\nserve.py\n",
            "one\n…\ntwo…\n…\nthree\n…\nserve.py\n…\n",
        ):
            with self.subTest(expect):
                self.assert_passes(run(script, expect))
        for expect in (
            "one\ntwo (4 ms)\nthree\nserve.py\n",
            "one\ntwo\nthree\nserve.py\n",
            "one\ntwo (3 ms)\nthree\n",
            "two (3 ms)\nthree\nserve.py\n",
            "one\nthree\nserve.py\n",
            "one\ntwo (3 ms)\nthree\nserve.py\nfour\n",
            "one…three\n…\n",
            "one\ntwo (3 ms)\nthree\nserve.py\n\n",
        ):
            with self.subTest(expect):
                self.assert_fails(run(script, expect), ":2:", "two (3 ms)", "noise")
        self.assert_passes(run("true", ""))
        self.assert_fails(run("echo a.c", "abc\n"), "a.c")

    def test_carriage_return_at_a_line_end_is_not_compared(self) -> None:
        self.assert_passes(run("printf 'one\\r\\ntwo\\r\\n'", "one\ntwo\n"))
        # A background program's first line is compared too.
        crlf = SERVE.replace('print("ready 1"', 'print("ready 1\\r"')
        (self.root / "crlf.py").write_text(crlf)
        self.assert_passes(background(f"{PYTHON} crlf.py 0", "ready 1\n"))
        # Any other CR counts: inside a line, a second one, and one with no LF after it.
        for output in ("o\\rne\\n", "one\\r\\r\\n", "one\\r"):
            with self.subTest(output):
                self.assert_fails(run(f"printf '{output}'", "one\n"), "differs")

    def test_failing_command_in_the_middle_fails(self) -> None:
        for script in ("false\necho done", "false | cat\necho done"):
            with self.subTest(script):
                self.assert_fails(run(script, "…done\n"), "status 1")
        # The next block would fail too; the lesson stops at the first one that does.
        two = run("echo oops >&2; exit 3", "x\n") + run("touch ran", "")
        self.assert_fails(two, "status 3", "oops")
        self.assertFalse((self.root / "ran").exists())
        self.assert_fails(run("sleep 100", ""), "longer than 0.2 s", limit_s=0.2)

    def test_unmarked_block_fails(self) -> None:
        good = run("echo hi", "hi\n")
        self.assert_passes(
            good + "<!-- not run: needs a browser -->\n```bash\nx\n```\n"
        )
        self.assert_passes(good + "```text\nx\n```\n````md\n```sh\nx\n```\n````\n")
        for fence in (
            "```sh\nx\n```",
            "```bash\nx\n```",
            "```shell\nx\n```",
            "```console\n$ x\n```",
            "~~~ sh\nx\n~~~",
            "1. Step:\n\n   ```sh\n   x\n   ```",
            "- ```sh\n  x\n  ```",
            "> ```sh\n> x\n> ```",
            "1. - ```sh\n     x\n     ```\n\n```text\ny\n```",
            "<!-- not run: far off -->\n\n```sh\nx\n```",
        ):
            with self.subTest(fence):
                problems = self.problems(f"{good}{fence}\n")
                self.assertTrue(any("marker" in p for p in problems), problems)
        # For a reader, the first fence ends with its quote or list item.
        for first in ("> ```text", "- ```text", "- a\n\n  ```text"):
            with self.subTest(first):
                self.assert_fails(f"{good}{first}\n```sh\nx\n```\n", "not closed")
        # Neither line closes the fence that it is in.
        for line in ("      ```", "> ```"):
            with self.subTest(line):
                self.assert_passes(run(f"echo '{line}'", f"{line}\n"))
        for marker in (
            "<!-- Run -->",
            "<!--run-->",
            "<!-- run: foreground -->",
            "<!-- run -->.",
            "<!-- not run -->",
            "<!-- not run:  -->",
            "<!-- expected -->",
        ):
            with self.subTest(marker):
                problems = self.problems(f"{good}\n{marker}\n")
                self.assertEqual(len(problems), 1, problems)
                self.assertIn("not a marker", problems[0])
        self.assert_fails(good + "\n<!-- run -->\ntext\n", "no code fence")
        bash = good.replace("```sh", "```bash")
        self.assert_fails(bash, "`sh` fence")
        self.assert_fails(good + "```sh\n", "not closed")

    def test_block_without_a_real_expectation_fails(self) -> None:
        self.assert_fails(run("echo hi", None), "no expect")
        for expect in ("…\n", "…\n\n…\n", "  …\n", "……\n", "… …\n", "…\n……\n"):
            with self.subTest(expect):
                self.assert_fails(run("echo hi", expect), "only `…`")
        good = run("echo hi", "hi\n")
        stray = "\n<!-- expect -->\n```text\nhi\n```\n"
        self.assert_fails(good + stray, "right after a run block")
        apart = good.replace("\n<!-- expect -->", "Some words.\n<!-- expect -->")
        problems = self.problems(apart)
        self.assertEqual(len(problems), 2, problems)
        self.assert_fails(good.replace("```text", "```json"), "`text` or `mermaid`")
        self.assert_passes(good.replace("```text", "```mermaid"))
        for text in ("# Words only\n", "<!-- not run: no -->\n```sh\nx\n```\n"):
            with self.subTest(text):
                self.assert_fails(text, "no run block")
        self.assert_fails(background("true", "a\nb\n"), "one line")

    def test_background_program_must_exit_zero(self) -> None:
        serve = f"{PYTHON} serve.py"
        later = run("cat pid >/dev/null; echo next", "next\n")
        # With one command, bash execs it; with two, bash stays in front of it.
        for script in (f"{serve} 0", f"{serve} 0\n:"):
            with self.subTest(script):
                self.assert_passes(background(script) + later)
        for script in (f"{serve} 3", f"{serve} 3\n:"):
            with self.subTest(script):
                self.assert_fails(background(script) + later, "status 3")
        # Stopped, and its status checked, when a later block failed too.
        problems = self.problems(background(f"{serve} 3") + run("false", ""))
        self.assertEqual(len(problems), 2, problems)
        self.assertIn("status 3", problems[1])
        # It dies before its line, as a tap does on a busy port: no later block runs.
        busy = background("echo port busy >&2; exit 1") + run("touch ran", "")
        self.assert_fails(busy, "printed nothing", "status 1", "port busy")
        self.assertFalse((self.root / "ran").exists())
        wrong = background(f"{serve} 0", "steady\n") + run("touch ran", "")
        self.assert_fails(wrong, "steady", "ready 1")
        self.assertFalse((self.root / "ran").exists())
        # It ends after its line, before the lesson does.
        early = background("echo $$ >pid; echo ready 1; echo gone >&2")
        wait = "import os, select; fd = os.pidfd_open(int(open('pid').read()))"
        gone = run(f'{PYTHON} -c "{wait}; select.select([fd], [], [])"', "")
        self.assert_fails(early + gone, "before the end", "gone")
        deaf = background("trap '' INT; echo ready 1; sleep 100")
        self.assert_fails(deaf, "did not exit", limit_s=2)
        closed = background("echo closed >&2; exec >&-; sleep 100")
        self.assert_fails(closed, "still running", "closed", limit_s=0.2)
        silent = background("echo waiting >&2; sleep 100")
        self.assert_fails(silent, "no line", "waiting", limit_s=0.2)
        # A shell that starts G9 in the background leaves SIGINT ignored.
        before = signal.signal(signal.SIGINT, signal.SIG_IGN)
        self.addCleanup(signal.signal, signal.SIGINT, before)
        self.assertEqual(self.problems(background(f"{serve} 0"), limit_s=5), [])
        self.assertEqual(signal.getsignal(signal.SIGINT), signal.SIG_IGN)

    def test_questions_must_match_the_answers(self) -> None:
        good = run("echo hi", "hi\n")
        asked = (
            "- **q1**: Where does the\n  client post?\n- **q-2**: Why?\n\n"
            "- **Not a question.** Nor is **this**: one.\n\n```text\n- **q9**: No?\n```\n"
        )
        answers = [
            {"id": "q-2", "question": "Why?", "answer": "a", "evidence": {}},
            {"id": "q1", "question": "Where does the client post?"},
        ]
        file = self.lessons / "01-x.answers.json"
        file.write_text(json.dumps(answers))
        self.assert_passes(good + asked)
        for text, part in (
            (asked.replace("Why?", "Why not?"), "q-2"),
            (asked.replace("- **q-2**: Why?\n", ""), "q-2"),
            (asked + "\n- **q3**: And?\n", "q3"),
            (asked + "\n- **q1**: Where does the client post?\n", "twice"),
            ("", "q1"),
        ):
            with self.subTest(part=part, text=text):
                problems = self.problems(good + text)
                self.assertTrue(problems)
                self.assertIn(part, "\n".join(problems))
        number = '[{"id": 1, "question": "Why?"}]'
        for content in ("{}", "[1]", "not json", '[{"id": "q1"}]', number):
            with self.subTest(content):
                file.write_text(content)
                self.assert_fails(good, "answers.json")
        file.write_text(json.dumps([*answers, answers[0]]))
        self.assert_fails(good + asked, "twice")
        file.unlink()
        self.assert_fails(good + asked, "no answers file")

    def test_no_lessons_fails(self) -> None:
        problems = check(self.root)
        self.assertEqual(len(problems), 1, problems)
        self.assertIn("docs/lessons", problems[0])

    def test_nothing_is_left_running(self) -> None:
        # Each left-behind child holds the write end of a FIFO, and stdout: end of file
        # on the FIFO says that it is gone, and G9 must not wait for stdout's.
        leave = "exec 3>fifo; echo up >&3; sleep 100 &"
        for text, passes in (
            (run(leave, ""), True),
            (run(f"{leave}\nfalse", ""), False),
            (run(f"{leave}\nwait", ""), False),
            (background(f"{leave}\necho ready 1\nwait"), False),
            (background(f"{leave}\n{PYTHON} serve.py 0"), True),
        ):
            with self.subTest(text):
                fifo = self.root / "fifo"
                os.mkfifo(fifo)
                reader = os.open(fifo, os.O_RDONLY | os.O_NONBLOCK)
                try:
                    problems = self.problems(text, limit_s=2)
                    self.assertEqual(problems == [], passes, problems)
                    self.assertEqual(self.read_to_the_end(reader), b"up\n")
                finally:
                    os.close(reader)
                    fifo.unlink()
        # G9 itself, for children that left the block's group, and for signals.
        session = "mkfifo r; setsid sh -c 'echo >r; exec sleep 100' & read _ <r; rm r"
        for script, signum in (
            (f"exec 3>fifo; echo up >&3; {session}", None),
            ("exec 3>fifo; echo up >&3; set -m; sleep 100 &", None),
            (f"exec 3>fifo; {session}; echo up >&3; sleep 100", signal.SIGTERM),
            (f"exec 3>fifo; {session}; echo up >&3; sleep 100", signal.SIGHUP),
        ):
            with self.subTest(script=script, signum=signum):
                (self.lessons / "01-x.md").write_text(run(script, ""))
                fifo = self.root / "fifo"
                os.mkfifo(fifo)
                reader = os.open(fifo, os.O_RDONLY | os.O_NONBLOCK)
                try:
                    with subprocess.Popen(
                        [sys.executable, "-c", G9, str(self.root)],
                        cwd=ROOT,
                        stderr=subprocess.PIPE,
                        text=True,
                    ) as g9:
                        self.addCleanup(g9.kill)
                        if signum:
                            with selectors.DefaultSelector() as selector:
                                selector.register(reader, selectors.EVENT_READ)
                                self.assertTrue(selector.select(LIMIT_S))
                            g9.send_signal(signum)
                        error = g9.communicate(timeout=LIMIT_S)[1]
                    self.assertEqual(g9.returncode, 1 if signum else 0, error)
                    if signum:
                        self.assertIn(f"stopped by {signum.name}", error)
                    self.assertEqual(self.read_to_the_end(reader), b"up\n")
                finally:
                    os.close(reader)
                    fifo.unlink()

    def read_to_the_end(self, reader: int) -> bytes:
        data = b""
        with selectors.DefaultSelector() as selector:
            selector.register(reader, selectors.EVENT_READ)
            while True:
                self.assertTrue(selector.select(LIMIT_S), "a child is still running")
                chunk = os.read(reader, 100)
                if not chunk:
                    return data
                data += chunk


if __name__ == "__main__":
    unittest.main()
