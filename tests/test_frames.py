"""Frames and labels are worked out from made-up traces (phase 1 D5, C7)."""

import json
import tempfile
import unittest
from pathlib import Path

from labtap.frames import NotATrace, frames, read_trace
from tests.traces import (
    AGENT,
    ERROR,
    LAST_CHUNK,
    TAP,
    Made,
    chunk,
    event,
    get,
    message,
    post,
    reply,
    rpc,
    stream_head,
    task,
)

VERSION = "A2A-Version: 1.0"
SENT = "SendStreamingMessage request A2A-Version=1.0"


def streaming() -> Made:
    """A stream that has sent its head and one event."""
    made = Made().client(rpc("SendStreamingMessage", VERSION))
    return made.agent(stream_head() + chunk(event(task())))


STARTED = [
    SENT,
    "SendStreamingMessage stream start",
    "SendStreamingMessage event task TASK_STATE_COMPLETED",
]


def read(text: str) -> tuple[bool, int]:
    """Whether the last line was ignored, and how many records were read."""
    with tempfile.TemporaryDirectory() as directory:
        path = Path(directory) / "trace.jsonl"
        path.write_text(text)
        trace = read_trace(path)
        return trace.incomplete, len(trace.records)


class FramesTest(unittest.TestCase):
    def test_two_exchanges_on_one_connection(self) -> None:
        made = Made().client(get()).agent(reply({"name": "a"}))
        made.client(rpc()).agent(reply(ERROR))
        found = made.frames()
        self.assertEqual(
            [frame.label for frame in found],
            [
                "card request",
                "card reply HTTP 200",
                "SendMessage request no A2A-Version",
                "SendMessage reply error -32009",
            ],
        )
        self.assertEqual([f.sender for f in found], ["client", "agent"] * 2)
        self.assertEqual([f.ms for f in found], [10.0, 20.0, 30.0, 40.0])
        self.assertEqual([f.exchange for f in found], [0, 0, 1, 1])
        self.assertEqual([f.status for f in found], [None, 200, None, 200])
        # Pipelined: both requests in one segment, then both replies in one.
        stream = stream_head() + chunk(event(task())) + LAST_CHUNK
        made = Made().client(get() + rpc("SendStreamingMessage"))
        self.assertIn(
            "SendStreamingMessage stream start",
            made.agent(reply({}) + stream).labels(),
        )
        # A frame's time is that of its segment, also when it waited its turn.
        made = Made().client(rpc() + rpc()).agent(reply(task()))
        self.assertEqual([f.ms for f in made.frames()], [10.0, 10.0, 20.0])
        # A closing reply is read whole; the request behind it has none.
        closing = message(
            "HTTP/1.1 200 OK", ["Content-Length: 2", "Connection: close"], b"{}"
        )
        made = Made().client(rpc() + rpc()).agent(closing).end("agent")
        asked = "SendMessage request no A2A-Version"
        self.assertEqual(
            made.labels(),
            [asked, asked, "SendMessage reply HTTP 200", "SendMessage no reply"],
        )

    def test_bare_task_and_list_labels(self) -> None:
        working = {"id": "x", "status": {"state": "TASK_STATE_WORKING"}}
        cases = [
            ("GetTask", working, "task TASK_STATE_WORKING"),
            ("ListTasks", {"tasks": [working, working], "totalSize": 2}, "tasks 2"),
            ("ListTasks", {"tasks": []}, "tasks 0"),
            ("ListTasks", {"tasks": [working]}, "tasks 1"),
            # Phase 1's labels, and what holds no state and no list.
            ("SendMessage", {"task": working}, "task TASK_STATE_WORKING"),
            ("SendMessage", {"message": {"parts": []}}, "message"),
            ("GetTask", {"id": "x", "status": {"state": 2}}, "HTTP 200"),
            ("ListTasks", {"tasks": "two", "totalSize": 2}, "HTTP 200"),
        ]
        for method, result, outcome in cases:
            with self.subTest(outcome=outcome, result=result):
                made = Made().client(rpc(method)).agent(reply({"result": result}))
                self.assertEqual(made.labels()[1], f"{method} reply {outcome}")

    def test_event_split_between_segments(self) -> None:
        for newline in (b"\r\n", b"\n", b"\r"):
            body = event(task(), newline)
            for cut in range(1, len(body)):
                with self.subTest(newline=newline, cut=cut):
                    made = Made().client(rpc("SendStreamingMessage", VERSION))
                    made.agent(stream_head() + chunk(body[:cut]))
                    made.agent(chunk(body[cut:]) + LAST_CHUNK)
                    self.assertEqual(
                        made.labels(), [*STARTED, "SendStreamingMessage stream end"]
                    )
        # Several data lines make one event; a comment has no data.
        lines = b'data: {"result":\r\ndata:{"message":{}}}\r\n\r\n: ping\r\n\r\n'
        made = Made().client(rpc("SendStreamingMessage", VERSION))
        made.agent(stream_head() + chunk(lines))
        found = made.frames()[2:]
        self.assertEqual(
            [frame.label for frame in found],
            [
                "SendStreamingMessage event message",
                "SendStreamingMessage event no data",
            ],
        )
        self.assertEqual(found[0].body, b'{"result":\n{"message":{}}}')
        # A byte order mark is skipped; an event never ended stays in `stream end`.
        lines = b"\xef\xbb\xbf" + event(task()) + b"data: {}\r\n"
        made = Made().client(rpc("SendStreamingMessage", VERSION))
        made.agent(stream_head() + chunk(lines) + LAST_CHUNK)
        self.assertEqual(made.labels(), [*STARTED, "SendStreamingMessage stream end"])
        self.assertEqual(made.frames()[-1].body, b"data: {}\r\n")

    def test_cut_stream_names_who_left(self) -> None:
        for side in ("client", "agent"):
            other = "agent" if side == "client" else "client"
            for leave in (Made.end, Made.lost):
                with self.subTest(side=side, leave=leave.__name__):
                    made = leave(streaming(), side)
                    made.end(other).add("stop")
                    self.assertEqual(
                        made.labels(),
                        [*STARTED, f"SendStreamingMessage stream cut by {side}"],
                    )

    def test_stop_cuts_a_stream_by_the_tap(self) -> None:
        self.assertEqual(streaming().labels(), STARTED)  # still open
        self.assertEqual(
            streaming().add("stop").labels(),
            [*STARTED, "SendStreamingMessage stream cut by tap"],
        )

    def test_unfinished_exchanges_have_labels(self) -> None:
        asked = "SendMessage request no A2A-Version"
        whole, half = rpc(), reply(task())[:-5]
        cases = {
            "no reply": (
                Made().client(whole).end("agent"),
                [asked, "SendMessage no reply"],
            ),
            "stopped": (
                Made().client(whole).add("stop"),
                [asked, "SendMessage no reply"],
            ),
            "still open": (Made().client(whole), [asked]),
            "cut reply": (
                Made().client(whole).agent(half).end("agent"),
                [asked, "SendMessage reply cut by agent"],
            ),
            "cut status line": (
                Made().client(whole).agent(b"HTTP/1.1 2").lost("client"),
                [asked, "SendMessage reply cut by client"],
            ),
            "cut request body": (
                Made().client(whole[:-5]).end("client"),
                ["POST / request cut by client"],
            ),
            "cut request head": (
                Made().client(whole[:30]).end("client"),
                ["POST / request cut by client"],
            ),
            "no connection": (
                Made().add("unreachable", conn=0, error="refused").end("client"),
                ["no connection to the agent"],
            ),
            "cut card request": (
                Made().client(get()[:-4]).add("stop"),
                ["card request cut by tap"],
            ),
            "cut first line": (
                Made().client(b"GET\r\n").end("client"),
                ["request cut by client"],
            ),
            "nothing sent": (Made().add("open", conn=0).end("client"), []),
            "bytes after the reply": (
                Made().client(whole).agent(reply({}) + b', "x": 1}').end("agent"),
                [asked, "SendMessage reply HTTP 200", "unparsed"],
            ),
            "bytes with no request": (
                Made().agent(b"junk").end("agent"),
                ["unparsed"],
            ),
            "answered before the upload ended": (
                Made()
                .client(
                    message("POST /nope HTTP/1.1", ["Host: h", "Content-Length: 9"])
                )
                .lost("agent")
                .agent(reply(b"no", "404 Not Found"))
                .end("agent"),
                ["POST /nope request cut by agent", "POST /nope reply HTTP 404"],
            ),
        }
        for name, (made, labels) in cases.items():
            with self.subTest(name):
                self.assertEqual(made.labels(), labels)

    def test_incomplete_last_line_is_ignored(self) -> None:
        made = Made().client(rpc()).agent(reply(task()))
        whole = made.text()
        self.assertEqual(read(whole), (False, 3))
        self.assertEqual(read(whole[:-20]), (True, 2))

    def test_unparsed_connection_does_not_hide_others(self) -> None:
        made = Made().client(b"this is not HTTP\r\n\r\n", conn=0)
        made.client(get(), conn=1).client(get(), conn=0).end("client", conn=0)
        made.agent(reply({}), conn=1)
        found = made.frames()
        self.assertEqual(
            [(f.conn, f.label) for f in found],
            [(0, "unparsed"), (1, "card request"), (1, "card reply HTTP 200")],
        )
        self.assertIn("request line", found[0].detail)

    def test_label_characters_are_safe(self) -> None:
        body = json.dumps({"jsonrpc": "2.0", "method": "a\x1b[1m:é" + "x" * 90})
        label = Made().client(post(body.encode())).labels()[0]
        self.assertEqual(label, "a??1m??" + "x" * 73)
        made = Made().client(get("/a:b?id=7", "PUT"))
        self.assertEqual(made.labels(), ["PUT /a?b request no A2A-Version"])

    def test_start_line_and_headers_are_as_sent(self) -> None:
        headers = ["hOsT:  h ", "X-b: 2", "a2a-version:1.0", "x-B: 1"]
        made = Made().client(message("GET /x HTTP/1.1", headers))
        frame = made.frames()[0]
        self.assertEqual(frame.start_line, "GET /x HTTP/1.1")
        self.assertEqual(frame.headers, tuple(headers))
        self.assertEqual(frame.header("A2A-Version"), "1.0")
        self.assertEqual(frame.label, "GET /x request A2A-Version=1.0")

    def test_head_no_length_and_continue_read_right(self) -> None:
        head = message("HTTP/1.1 200 OK", ["Content-Length: 50"])
        made = Made().client(get("/x", "HEAD")).agent(head)
        made.client(get("/y")).agent(message("HTTP/1.1 100 Continue", []))
        made.agent(message("HTTP/1.1 200 OK", ["Connection: close"], b"abc"))
        made.end("agent")
        found = made.frames()
        self.assertEqual(
            [frame.label for frame in found],
            [
                "HEAD /x request no A2A-Version",
                "HEAD /x reply HTTP 200",
                "GET /y request no A2A-Version",
                "GET /y reply HTTP 200",
            ],
        )
        self.assertEqual((found[3].body, found[3].ms), (b"abc", 60.0))
        # A client's half-close does not hide where the agent ends such a reply.
        unsized = message("HTTP/1.1 200 OK", ["Connection: close"], b"abc")
        made = Made().client(get("/y")).end("client").agent(unsized).end("agent")
        self.assertEqual(made.labels()[1:], ["GET /y reply HTTP 200"])
        headers = ["Content-Type: text/event-stream", "Connection: close"]
        unsized_stream = message("HTTP/1.1 200 OK", headers, event(task()))
        made = Made().client(rpc("SendStreamingMessage", VERSION)).end("client")
        made.agent(unsized_stream).end("agent")
        self.assertEqual(made.labels(), [*STARTED, "SendStreamingMessage stream end"])
        # A reset is not such an end.
        made = Made().client(get("/y")).agent(unsized).lost("agent")
        self.assertEqual(made.labels()[1:], ["GET /y reply cut by agent"])
        # HTTP/1.0, with no Host.
        made = Made().client(message("GET /x HTTP/1.0", [])).agent(reply({}))
        self.assertEqual(
            made.labels(),
            ["GET /x request no A2A-Version", "GET /x reply HTTP 200"],
        )
        # An HTTP/1.0 reply, with a length or ended by the close.
        asked = "GET /x request no A2A-Version"
        for headers, ends in ((["Content-Length: 2"], False), ([], True)):
            with self.subTest(headers=headers):
                old = message("HTTP/1.0 200 OK", headers, b"{}")
                made = Made().client(get("/x")).agent(old)
                if ends:
                    made.end("agent")
                found = made.frames()
                self.assertEqual(
                    [f.label for f in found], [asked, "GET /x reply HTTP 200"]
                )
                self.assertEqual(found[1].start_line, "HTTP/1.0 200 OK")
        # A request sent after it, or behind the first, does not hide that reply.
        old = message("HTTP/1.0 200 OK", ["Content-Length: 2"], b"{}")
        answered = [asked, "GET /x reply HTTP 200"]
        for name, made in (
            ("after", Made().client(get("/x")).agent(old).client(get("/x"))),
            ("behind", Made().client(get("/x") + get("/x")).agent(old)),
        ):
            with self.subTest(name):
                self.assertEqual(
                    sorted(made.end("agent").labels()),
                    sorted([*answered, asked, "GET /x no reply"]),
                )
        # A long head reads the same however it was split.
        long = message("HTTP/1.1 200 OK", ["X: " + "a" * 20000, "Content-Length: 0"])
        made = Made().client(get("/x")).agent(long[:18000]).agent(long[18000:])
        self.assertEqual(made.labels()[1:], ["GET /x reply HTTP 200"])

    def test_encoded_body_is_not_decoded(self) -> None:
        raw = json.dumps(task()).encode()
        encoded = message(
            "HTTP/1.1 200 OK",
            ["Content-Encoding: gzip", f"Content-Length: {len(raw)}"],
            raw,
        )
        found = Made().client(rpc()).agent(encoded).frames()
        self.assertEqual(found[1].label, "SendMessage reply HTTP 200")
        self.assertIsNone(found[1].json())

    def test_what_is_not_a_trace_raises(self) -> None:
        start = Made().text()
        bad = [
            "",
            "hello\n",
            "[]\n",
            '{"seq":0,"ms":0,"kind":"stop"}\n',
            start.replace('"format": 1', '"format": 2'),
            start + '{"seq":1,"ms":1,"kind":"data","conn":0}\n',
            start + "{\n" + start,
        ]
        for text in bad:
            with self.subTest(text), self.assertRaises(NotATrace):
                read(text)
        with self.assertRaises(NotATrace):
            read_trace(Path("no-such-trace"))
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "trace.jsonl"
            path.write_text(start)
            trace = read_trace(path)
        self.assertEqual((trace.listen, trace.to), (TAP, AGENT))
        self.assertEqual(frames(trace), [])


if __name__ == "__main__":
    unittest.main()
