"""The viewer's timeline, diagram and notes view (phase 1 D6, C9 and C10)."""

import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from tests.traces import (
    ERROR,
    LAST_CHUNK,
    TAP,
    Made,
    card,
    chunk,
    event,
    get,
    message,
    reply,
    rpc,
    stream_head,
    task,
)

ROOT = Path(__file__).resolve().parents[1]
VERSION = "A2A-Version: 1.0"
LABELS = [
    "card request",
    "card reply HTTP 200",
    "SendMessage request A2A-Version=1.0",
    "SendMessage reply task TASK_STATE_COMPLETED",
]
ERRED = "SendMessage reply error -32009"


def show(text: str, *args: str, notes: str | None = None) -> tuple[int, str, str]:
    with tempfile.TemporaryDirectory() as directory:
        path = Path(directory) / "trace.jsonl"
        path.write_text(text)
        if notes is not None:
            written = Path(directory) / "notes.md"
            written.write_text(notes, encoding="utf-8")
            args = (*args, "--notes", str(written))
        done = subprocess.run(
            [sys.executable, "-m", "labtap.show", str(path), *args],
            cwd=ROOT,
            check=False,
            capture_output=True,
            text=True,
        )
    return done.returncode, done.stdout, done.stderr


def called() -> Made:
    """The card, then one message on a second connection."""
    made = Made().client(get()).agent(card(TAP))
    return made.client(rpc("SendMessage", VERSION), 1).agent(reply(task()), 1)


class ShowTest(unittest.TestCase):
    def shown(self, made: Made, *args: str) -> str:
        code, out, err = show(made.text(), *args)
        self.assertEqual((code, err), (0, ""), out)
        return out

    def test_timeline_has_one_line_per_frame(self) -> None:
        made = called()
        lines = self.shown(made).splitlines()
        frames = made.frames()
        self.assertEqual(len(lines), len(frames))
        for number, (line, frame) in enumerate(zip(lines, frames, strict=True), 1):
            words = line.split()
            self.assertEqual(
                words[:4], [str(number), f"{frame.ms:.3f}", "ms", frame.sender]
            )
            self.assertIn(f"  {LABELS[number - 1]}  ", line)
            self.assertEqual(
                words[-4:], [str(len(frame.body)), "B", "conn", str(frame.conn)]
            )
            self.assertEqual(line, line.rstrip())
        # For the same labels, a later time and a longer reply move no column.
        soon = Made().client(get()).agent(card(TAP))
        late = Made()
        for _ in range(500):
            late.add("open", conn=9)
        late.client(get()).agent(card(TAP, TAP, TAP))
        columns = [
            [line.index("conn") for line in self.shown(one).splitlines()]
            for one in (soon, late)
        ]
        self.assertEqual(columns[0], columns[1])

    def test_full_shows_headers_and_body(self) -> None:
        made = called().client(rpc("SendStreamingMessage", VERSION), 2)
        made.agent(stream_head() + chunk(event(task())) + LAST_CHUNK, 2)
        out = self.shown(made, "--full")
        for text in (
            "GET /.well-known/agent-card.json HTTP/1.1",
            "Host: 127.0.0.1:9998",
            "POST / HTTP/1.1",
            "A2A-Version: 1.0",
            "HTTP/1.1 200 OK",
            "Content-Type: text/event-stream",
            '"method": "SendMessage"',
            '"state": "TASK_STATE_COMPLETED"',
        ):
            self.assertIn(text, out)
        plain = self.shown(made).splitlines()
        self.assertEqual([line for line in out.splitlines() if line in plain], plain)
        event_line = next(line for line in plain if " event " in line)
        after = out.split(event_line + "\n")[1].split("\n")
        self.assertEqual(after[0].strip(), "{")  # an event's data, indented
        plain_text = message("HTTP/1.1 500 No", ["Content-Length: 9"], b"one\r\ntwo\n")
        out = self.shown(Made().client(get()).agent(plain_text), "--full")
        self.assertEqual(
            [line.strip() for line in out.splitlines()][-2:], ["one", "two"]
        )
        # A body that indenting would change is printed as it was sent.
        for body in (
            b'{"result": {"a": 1}, "result": {"b": 2}}',
            b"[1e999, 1.0e2, 1.10, -0]",
        ):
            with self.subTest(body):
                out = self.shown(Made().client(get()).agent(reply(body)), "--full")
                self.assertEqual(out.splitlines()[-1].strip(), body.decode())

    def test_closed_pipe_ends_quietly(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "trace.jsonl"
            path.write_text(Made().client(get()).agent(card(*[TAP] * 5000)).text())
            with subprocess.Popen(
                [sys.executable, "-m", "labtap.show", str(path), "--full"],
                cwd=ROOT,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
            ) as done:
                assert done.stdout and done.stderr
                done.stdout.readline()
                done.stdout.close()
                self.assertEqual(done.stderr.read(), b"")

    def test_mermaid_arrows_match_the_frames(self) -> None:
        made = called()
        self.assertEqual(
            self.shown(made, "--mermaid").splitlines(),
            [
                "sequenceDiagram",
                f"    Client->>Agent: {LABELS[0]}",
                f"    Agent->>Client: {LABELS[1]}",
                f"    Client->>Agent: {LABELS[2]}",
                f"    Agent->>Client: {LABELS[3]}",
            ],
        )
        for other in ("--full", "--notes=x"):
            code, out, _ = show(made.text(), "--mermaid", other)
            self.assertEqual((code, out), (2, ""))

    def test_wire_characters_are_escaped(self) -> None:
        esc = "\x1b[2J"
        request = message(
            f"POST /{esc} HTTP/1.1",
            ["Host: h", "X-Odd: caf\xe9\x07", "Content-Length: 0"],
        )
        made = Made().client(get()).agent(reply({"name": "é\x7f\x1b"}))
        made.client(rpc(f"Send{esc}é"), 1).agent(reply(task()), 1)
        body = b"raw \x1b\x00 bytes\r\n\x9b"
        made.client(get(), 2).agent(
            message(
                "HTTP/1.1 200 \x9bOK",
                ["X-Odd: caf\xe9", f"Content-Length: {len(body)}"],
                body,
            ),
            2,
        )
        made.add("unreachable", conn=3, error=f"no {esc} \xe9")
        made.client(request, 4)
        notes = "## card request\n\nA note.\n"
        outputs = [
            show(made.text(), *args)[1] for args in ((), ("--full",), ("--mermaid",))
        ]
        outputs.append(show(made.text(), "--full", notes=notes)[1])
        outputs.append("".join(show(f"{esc}\xe9\n", "--full")[1:]))
        for out in outputs:
            self.assertTrue(out)
            odd = {c for c in out if c != "\n" and not " " <= c <= "~"}
            self.assertEqual(odd, set())
        full = outputs[1]
        self.assertIn(r"no \x1b[2J \xe9", outputs[0])
        self.assertIn(r"HTTP/1.1 200 \x9bOK", full)
        self.assertIn(r"X-Odd: caf\xe9", full)
        self.assertIn(r"raw \x1b\x00 bytes", full)
        self.assertIn(r"\u00e9\u007f\u001b", full)

    def test_not_a_trace_exits_two(self) -> None:
        for text in ("", "hello\n", json.dumps({"seq": 0}) + "\n"):
            with self.subTest(text):
                code, out, err = show(text)
                self.assertEqual((code, out, err.count("\n")), (2, "", 1), err)
                self.assertIn("is not a trace", err)

    def test_incomplete_last_line_is_reported(self) -> None:
        code, out, err = show(called().text() + '{"seq": ')
        self.assertEqual((code, out.count("\n"), err.count("\n")), (0, 4, 1), err)
        self.assertIn("incomplete", err)


def notes_for(*labels: str) -> str:
    return "".join(f"## {label}\n\nAbout: {label}\n\n" for label in labels)


def erred(times: int) -> Made:
    """The card, then `times` calls that all get the same labels."""
    made = Made().client(get()).agent(card(TAP))
    for conn in range(1, times + 1):
        made.client(rpc("SendMessage", VERSION), conn).agent(reply(ERROR), conn)
    return made


def noted(out: str) -> list[tuple[int, str]]:
    """Each note that was printed, with the number of the frame it is under."""
    found, number = [], 0
    for line in out.splitlines():
        if " ms " in line:
            number = int(line.split()[0])
        elif line.strip().startswith("About: "):
            found.append((number, line.strip().removeprefix("About: ")))
    return found


class NotesTest(unittest.TestCase):
    def test_note_follows_the_first_frame_with_its_label(self) -> None:
        made = called().client(rpc("SendMessage", VERSION), 2).agent(reply(task()), 2)
        notes = "# Title\n\nNot a note.\n\n" + notes_for(*LABELS)
        notes += "```md\n## not a heading\n```\n\n### part of the last\n"
        code, out, err = show(made.text(), notes=notes)
        self.assertEqual((code, err), (0, ""), out)
        lines = [line.strip() for line in out.splitlines() if line.strip()]
        for label in LABELS:
            self.assertEqual(lines.count(f"About: {label}"), 1)
            at = lines.index(f"About: {label}")
            self.assertIn(label, lines[at - 1])
        self.assertIn("## not a heading", lines)
        self.assertIn("### part of the last", lines)
        self.assertNotIn("Not a note.", out)
        self.assertEqual(
            out.splitlines()[-1],
            "frames: 6; without a note: 0; notes not used: none",
        )

    def test_numbered_note_goes_to_that_frame(self) -> None:
        notes = notes_for(*LABELS[:3], ERRED, f"{ERRED} #2", f"{ERRED} #3")
        code, out, err = show(erred(3).text(), notes=notes)
        self.assertEqual((code, err), (0, ""), out)
        # The plain note, then each numbered one under the frame it counts to.
        under = [note for note in noted(out) if ERRED in note[1]]
        self.assertEqual(
            under, [(4, ERRED), (6, f"{ERRED} #2"), (8, f"{ERRED} #3")], out
        )
        self.assertEqual(
            out.splitlines()[-1],
            "frames: 8; without a note: 0; notes not used: none",
        )

    def test_plain_note_goes_to_the_first_frame_without_its_own(self) -> None:
        others = LABELS[:3]
        code, out, _ = show(
            erred(3).text(), notes=notes_for(*others, f"{ERRED} #1", ERRED)
        )
        self.assertEqual(code, 0, out)
        under = [note for note in noted(out) if ERRED in note[1]]
        self.assertEqual(under, [(4, f"{ERRED} #1"), (6, ERRED)], out)
        self.assertEqual(
            out.splitlines()[-1],
            "frames: 8; without a note: 0; notes not used: none",
        )
        # Every frame has its own, so no frame takes the plain one.
        all_own = notes_for(*others, ERRED, f"{ERRED} #1", f"{ERRED} #2")
        code, out, _ = show(erred(2).text(), notes=all_own)
        self.assertEqual(code, 0, out)
        self.assertEqual(
            out.splitlines()[-1],
            f"frames: 6; without a note: 0; notes not used: {ERRED}",
        )

    def test_numbered_note_without_a_frame_is_unused(self) -> None:
        absent = [f"{ERRED} #0", f"{ERRED} #3", "no such label #1"]
        notes = notes_for(*LABELS[:3], f"{ERRED} #2", *absent)
        code, out, err = show(erred(2).text(), notes=notes)
        self.assertEqual((code, err), (1, ""), out)  # the first one has no note
        self.assertEqual(
            out.splitlines()[-1],
            f"frames: 6; without a note: 1; notes not used: {', '.join(absent)}",
        )

    def test_fences_do_not_hide_the_next_heading(self) -> None:
        first, *rest = LABELS
        for note in (
            "- ```sh\n  x\n  ```",
            "1. ```sh\n   x\n   ```",
            "> ```sh\n> x\n> ```",
            "- ```sh\n  never closed",
            "```a``` in a line",
            "```\n      ```\n```",
        ):
            with self.subTest(note):
                notes = f"## {first}\n\n{note}\n\n" + notes_for(*rest)
                code, out, _ = show(called().text(), notes=notes)
                self.assertEqual(code, 0, out)
        # A shorter, a labelled or a listed fence line closes nothing.
        for note in (
            "````\n```\n## x\n````",
            "```\n```py\n## x\n```",
            "```\n- ```\n## x\n```",
        ):
            with self.subTest(note):
                notes = notes_for(*LABELS) + note
                code, out, _ = show(called().text(), notes=notes)
                self.assertTrue(out.endswith("notes not used: none\n"), out)

    def test_frame_without_a_note_exits_one(self) -> None:
        made = called().client(rpc("SendMessage", VERSION), 2).agent(reply(ERROR), 2)
        made.client(rpc("SendMessage", VERSION), 3).agent(reply(ERROR), 3)
        code, out, _ = show(made.text(), notes=notes_for(*LABELS))
        self.assertEqual(code, 1, out)
        self.assertEqual(
            out.splitlines()[-1],
            "frames: 8; without a note: 2; notes not used: none",
        )

    def test_duplicate_heading_exits_one(self) -> None:
        notes = notes_for(*LABELS, LABELS[0])
        code, out, err = show(called().text(), notes=notes)
        self.assertEqual((code, err.count("\n")), (1, 1), out)
        self.assertIn("card request", err)
        self.assertEqual(
            out.splitlines()[-1],
            "frames: 4; without a note: 0; notes not used: none",
        )

    def test_unused_notes_are_named(self) -> None:
        notes = notes_for("one reply", *LABELS, "another request")
        code, out, err = show(called().text(), notes=notes)
        self.assertEqual((code, err), (0, ""), out)
        self.assertEqual(
            out.splitlines()[-1],
            "frames: 4; without a note: 0; notes not used: one reply, another request",
        )


if __name__ == "__main__":
    unittest.main()
