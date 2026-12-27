"""The viewer's timeline, diagram and notes view (phase 1 D6, C9 and C10)."""

import json
import re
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


def said(state: str) -> bytes:
    """One event of a stream, as a chunk."""
    body = {"id": 1, "result": {"statusUpdate": {"status": {"state": state}}}}
    return chunk(event(body))


def piece() -> bytes:
    return chunk(event({"id": 1, "result": {"artifactUpdate": {}}}))


def two_connections(order: str) -> Made:
    """A stream on connection 2 and two calls on connection 10. Each letter of `order`
    takes the next record of one of them: `s` of the stream, `c` of the calls.
    """
    asked = rpc("SendMessage", VERSION)
    records = {
        "s": [
            ("client", rpc("SendStreamingMessage", VERSION)),
            ("agent", stream_head()),
            # Two events of one record.
            ("agent", said("TASK_STATE_WORKING") + piece()),
            ("agent", said("TASK_STATE_COMPLETED") + LAST_CHUNK),
        ],
        "c": [
            ("client", asked),
            ("agent", reply(ERROR)),
            ("client", asked),
            ("agent", reply(ERROR)),
        ],
    }
    conns = {"s": 2, "c": 10}
    made = Made()
    taken = {key: iter(value) for key, value in records.items()}
    for key in order:
        side, data = next(taken[key])
        made.data(side, data, conns[key])
    return made


# The calls begin first, and their last reply comes before the stream's end.
ONE, OTHER = "cssscccs", "sscccssc"
STREAM = "SendStreamingMessage"
OF_THE_STREAM = [
    f"{STREAM} request A2A-Version=1.0",
    f"{STREAM} stream start",
    f"{STREAM} event statusUpdate TASK_STATE_WORKING",
    f"{STREAM} event artifactUpdate",
    f"{STREAM} event statusUpdate TASK_STATE_COMPLETED",
    f"{STREAM} stream end",
]
OF_THE_CALLS = [LABELS[2], ERRED] * 2
ROW = re.compile(r" *(\d+) +[\d.]+ ms +(?:client|agent) +(.*?) +\d+ B +conn (\d+)")


def rows(out: str) -> list[tuple[int, str, int]]:
    """The number, label and connection of each line of the timeline."""
    found = [ROW.fullmatch(line) for line in out.splitlines()]
    return [(int(row[1]), row[2], int(row[3])) for row in found if row]


def without_time(out: str) -> str:
    """The `ms` column is the only one that may differ between two interleavings."""
    return re.sub(r" +[\d.]+ ms ", " ", out)


class ByConnectionTest(unittest.TestCase):
    def shown(self, made: Made, *args: str, notes: str | None = None) -> str:
        code, out, err = show(made.text(), *args, notes=notes)
        self.assertEqual((code, err), (0, ""), out)
        return out

    def test_two_interleavings_print_the_same(self) -> None:
        one, other = two_connections(ONE), two_connections(OTHER)
        self.assertNotEqual(one.labels(), other.labels())
        labels = [*OF_THE_STREAM, *OF_THE_CALLS]
        notes = notes_for(*dict.fromkeys(labels), f"{ERRED} #2")
        for args, text in ((("--full",), None), ((), notes), (("--mermaid",), None)):
            with self.subTest(args, notes=bool(text)):
                first, second = [
                    self.shown(made, "--by-connection", *args, notes=text)
                    for made in (one, other)
                ]
                self.assertEqual(without_time(first), without_time(second))
        out = self.shown(one, "--by-connection", notes=notes)
        self.assertEqual([row[:2] for row in rows(out)], list(enumerate(labels, 1)))
        # The numbered note counts in the printed order.
        self.assertIn((10, f"{ERRED} #2"), noted(out))

    def test_order_inside_a_connection_stays(self) -> None:
        for order in (ONE, OTHER):
            with self.subTest(order):
                out = self.shown(two_connections(order), "--by-connection")
                self.assertEqual(
                    [row[1:] for row in rows(out)],
                    [(label, 2) for label in OF_THE_STREAM]
                    + [(label, 10) for label in OF_THE_CALLS],
                )

    def test_diagram_names_each_connection(self) -> None:
        out = self.shown(two_connections(ONE), "--by-connection", "--mermaid")
        arrows = {True: "Client->>Agent", False: "Agent->>Client"}
        expected = ["sequenceDiagram"]
        for conn, labels in ((2, OF_THE_STREAM), (10, OF_THE_CALLS)):
            expected.append(f"    Note over Client,Agent: connection {conn}")
            expected += [
                f"    {arrows[' request' in label]}: {label}" for label in labels
            ]
        self.assertEqual(out.splitlines(), expected)

    def test_plain_view_keeps_the_order_of_the_trace(self) -> None:
        made = two_connections(ONE)
        out = self.shown(made)
        self.assertEqual(
            [row[1:] for row in rows(out)],
            [(frame.label, frame.conn) for frame in made.frames()],
        )
        self.assertEqual(rows(out)[0][1:], (LABELS[2], 10))
        diagram = self.shown(made, "--mermaid")
        self.assertNotIn("Note over", diagram)
        self.assertEqual(
            [line.split(": ", 1)[1] for line in diagram.splitlines()[1:]],
            made.labels(),
        )


if __name__ == "__main__":
    unittest.main()
