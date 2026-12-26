"""The schema check against made-up frames (phase 2 D5, C6, C7, C8)."""

import contextlib
import io
import json
import signal
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from typing import Any
from unittest import mock

from labtap.schema import PROTO, Schema, main
from tests.repo import git
from tests.traces import (
    LAST_CHUNK,
    Made,
    chunk,
    event,
    get,
    message,
    post,
    reply,
    stream_head,
)

ROOT = Path(__file__).resolve().parents[1]
SPEC = ROOT / "vendor/spec"
SCHEMA = Schema()

MESSAGE = {"messageId": "m", "role": "ROLE_USER", "parts": [{"text": "hi"}]}
SEND = {"message": MESSAGE}
TASK = {"id": "t", "status": {"state": "TASK_STATE_COMPLETED"}}
LIST = {"tasks": [], "pageSize": 50, "nextPageToken": "", "totalSize": 0}
CARD = {
    "name": "n",
    "description": "d",
    "version": "1",
    "supportedInterfaces": [
        {"url": "u", "protocolBinding": "JSONRPC", "protocolVersion": "1.0"}
    ],
    "capabilities": {},
    "defaultInputModes": ["text/plain"],
    "defaultOutputModes": ["text/plain"],
    "skills": [{"id": "i", "name": "n", "description": "d", "tags": ["t"]}],
}


def request(method: str = "SendMessage", params: Any = SEND) -> dict[str, Any]:
    return {"jsonrpc": "2.0", "id": 1, "method": method, "params": params}


def answer(result: Any) -> dict[str, Any]:
    return {"jsonrpc": "2.0", "id": 1, "result": result}


def error(**members: Any) -> dict[str, Any]:
    body = {"code": -32009, "message": "no", **members}
    return {"jsonrpc": "2.0", "id": 1, "error": body}


def called(asked: Any, answered: Any) -> Made:
    made = Made().client(post(json.dumps(asked).encode()))
    return made.agent(reply(answered))


def faults(made: Made) -> list[str]:
    return SCHEMA.check(made.frames())


def pointers(lines: list[str]) -> list[str]:
    """`<frame number> <pointer>` of each line."""
    found = []
    for line in lines:
        where, _, rest = line.partition(": ")
        number = where.removeprefix("frame ").split(",")[0]
        found.append(f"{number} {rest.split(': ')[0]}")
    return found


def sent(method: str, params: Any) -> list[str]:
    return pointers(faults(called(request(method, params), error())))


def got(method: str, params: Any, result: Any) -> list[str]:
    return pointers(faults(called(request(method, params), answer(result))))


def said(**changed: Any) -> list[str]:
    return sent("SendMessage", {"message": {**MESSAGE, **changed}})


def task(**changed: Any) -> list[str]:
    return got("GetTask", {"id": "t"}, {**TASK, **changed})


def status(**changed: Any) -> list[str]:
    return task(status={**TASK["status"], **changed})  # type: ignore[dict-item]


def nested(depth: int) -> list[Any]:
    value: list[Any] = []
    for _ in range(depth - 1):
        value = [value]
    return value


class MessageTest(unittest.TestCase):
    def test_each_fault_is_named_with_its_pointer(self) -> None:
        at = "1 /params/message"
        state = "2 /result/status/state"
        no_id = {key: value for key, value in MESSAGE.items() if key != "messageId"}
        cases: dict[str, tuple[list[str], list[str]]] = {
            "missing": (
                sent("SendMessage", {"message": no_id}),
                [f"{at}/messageId"],
            ),
            "missing params field": (sent("GetTask", {}), ["1 /params/id"]),
            "empty required list": (said(parts=[]), [f"{at}/parts"]),
            "unknown key": (said(colour="red"), [f"{at}/colour"]),
            "escaped key": (said(**{"a/b~": 1}), [f"{at}/a~1b~0"]),
            "snake_case": (
                sent("SendMessage", {"message": {**no_id, "message_id": "m"}}),
                [f"{at}/message_id", f"{at}/messageId"],
            ),
            "null": (said(contextId=None), [f"{at}/contextId"]),
            "null message": (task(status=None), ["2 /result/status"]),
            "null list": (said(extensions=None), [f"{at}/extensions"]),
            "null item": (said(extensions=[None]), [f"{at}/extensions/0"]),
            "null metadata": (said(metadata=None), [f"{at}/metadata"]),
            "enum number": (status(state=3), [state]),
            "enum unspecified": (status(state="TASK_STATE_UNSPECIFIED"), [state]),
            "enum unknown": (status(state="completed"), [state]),
            "oneof empty": (said(parts=[{}]), [f"{at}/parts/0"]),
            "oneof twice": (
                said(parts=[{"text": "a", "url": "u"}]),
                [f"{at}/parts/0"],
            ),
            "oneof result": (got("SendMessage", SEND, {}), ["2 /result"]),
            "offset": (
                status(timestamp="2026-01-01T00:00:00+00:00"),
                ["2 /result/status/timestamp"],
            ),
            # Only the parser sees these three, and it gives no pointer of its own.
            "no date": (status(timestamp="soonZ"), ["2 /result"]),
            "huge number": (said(metadata={"k": 10**400}), ["1 /params"]),
            "too deep to check": (said(metadata={"k": nested(900)}), ["1 /params"]),
            "out of range": (
                sent("GetTask", {"id": "t", "historyLength": 2**31}),
                ["1 /params/historyLength"],
            ),
            "out of range beside another": (
                sent("GetTask", {"id": "t", "historyLength": -(2**40), "x": 1}),
                ["1 /params/x", "1 /params/historyLength"],
            ),
            "surrogate role": (said(role="\ud800"), [f"{at}/role"]),
            "surrogate state": (status(state="\ud800"), [state]),
            "no base64": (said(parts=[{"raw": "!!!!"}]), [f"{at}/parts/0/raw"]),
            "one letter": (said(parts=[{"raw": "a"}]), [f"{at}/parts/0/raw"]),
            "both alphabets": (said(parts=[{"raw": "+/-_"}]), [f"{at}/parts/0/raw"]),
            "base64": (
                said(parts=[{"raw": raw} for raw in ("", "aGk=", "aGk", "-_-_")]),
                [],
            ),
            "string type": (task(id=7), ["2 /result/id"]),
            "integer type": (
                sent("GetTask", {"id": "t", "historyLength": "2"}),
                ["1 /params/historyLength"],
            ),
            "bool is no integer": (
                sent("GetTask", {"id": "t", "historyLength": True}),
                ["1 /params/historyLength"],
            ),
            "boolean type": (
                sent("ListTasks", {"includeArtifacts": 1}),
                ["1 /params/includeArtifacts"],
            ),
            "not a list": (said(parts={"text": "a"}), [f"{at}/parts"]),
            "not an object": (said(parts=["a"]), [f"{at}/parts/0"]),
            "metadata type": (said(metadata=[]), [f"{at}/metadata"]),
            "map not an object": (
                self.card(securitySchemes=[]),
                ["2 /securitySchemes"],
            ),
            "map value": (
                self.card(securitySchemes={"k": {"mtlsSecurityScheme": {"x": 1}}}),
                ["2 /securitySchemes/k/mtlsSecurityScheme/x"],
            ),
        }
        for name, (found, expected) in cases.items():
            with self.subTest(name):
                self.assertEqual(found, expected)

    def card(self, **changed: Any) -> list[str]:
        made = Made().client(get()).agent(reply({**CARD, **changed}))
        return pointers(faults(made))

    def test_no_matching_tasks_is_allowed(self) -> None:
        self.assertEqual(got("ListTasks", {}, LIST), [])
        without = {key: value for key, value in LIST.items() if key != "tasks"}
        self.assertEqual(got("ListTasks", {}, without), ["2 /result/tasks"])

    def test_free_json_is_allowed(self) -> None:
        free: dict[str, Any] = {"a": None, "b_c": [None, {"d e": 1.5}], "f": {}}
        values: list[Any] = [None, [], free]
        parts = [{"data": value, "metadata": free} for value in values]
        self.assertEqual(said(parts=parts, metadata=free), [])
        self.assertEqual(task(metadata=free), [])
        self.assertEqual(said(metadata={"k": nested(100)}), [])
        # The other fields of type `Struct`: `params` of an extension, `header`.
        extensions = {"extensions": [{"params": free}]}
        signatures = [{"protected": "p", "signature": "s", "header": free}]
        self.assertEqual(self.card(capabilities=extensions, signatures=signatures), [])
        # A list that is not required may be empty, and an `optional` field absent.
        self.assertEqual(said(extensions=[]), [])
        self.assertEqual(self.card(securitySchemes={}), [])


class EnvelopeTest(unittest.TestCase):
    def test_each_envelope_fault_is_named(self) -> None:
        good = request()
        ok = answer({"task": TASK})
        cases: dict[str, tuple[Any, Any, list[str]]] = {
            "request jsonrpc": ({**good, "jsonrpc": "1.0"}, ok, ["1 /jsonrpc"]),
            "request no id": (
                {key: value for key, value in good.items() if key != "id"},
                {**ok, "id": None},
                ["1 /id"],
            ),
            "request id type": (
                {**good, "id": True},
                {**ok, "id": True},
                ["1 /id"],
            ),
            "unknown method": (
                {**good, "method": "Send"},
                ok,
                ["1 /method", "2 /result"],
            ),
            "no params": (
                {key: value for key, value in good.items() if key != "params"},
                ok,
                ["1 /params"],
            ),
            "reply jsonrpc": (good, {"id": 1, "result": ok["result"]}, ["2 /jsonrpc"]),
            "another id": (good, {**ok, "id": 2}, ["2 /id"]),
            "id of another type": (good, {**ok, "id": "1"}, ["2 /id"]),
            "no reply id": (
                good,
                {"jsonrpc": "2.0", "result": ok["result"]},
                ["2 /id"],
            ),
            "neither": (good, {"jsonrpc": "2.0", "id": 1}, ["2 /"]),
            "both": (good, {**error(), **ok}, ["2 /"]),
            "error not an object": (good, {**error(), "error": "no"}, ["2 /error"]),
            "error code": (good, error(code="1"), ["2 /error/code"]),
            "error message": (good, error(message=None), ["2 /error/message"]),
            "error data": (good, error(data={"@type": "x"}), ["2 /error/data"]),
            "error detail": (
                good,
                error(data=[{"@type": "x"}, {}]),
                ["2 /error/data/1"],
            ),
            "not an object": (good, [ok], ["2 /"]),
            "surrogate method": (
                {**good, "method": "\ud800"},
                ok,
                ["1 /method", "2 /result"],
            ),
        }
        for name, (asked, answered, expected) in cases.items():
            with self.subTest(name):
                self.assertEqual(pointers(faults(called(asked, answered))), expected)
        with self.subTest("1.0 is 1"):
            self.assertEqual(faults(called(good, {**ok, "id": 1.0})), [])
        with self.subTest("an event that names itself no data"):
            made = Made().client(post(json.dumps(good).encode())).agent(stream_head())
            odd = {"jsonrpc": "9", "id": 77, "result": {"no data": 1}}
            found = pointers(faults(made.agent(chunk(event(odd)))))
            self.assertIn("3 /jsonrpc", found)
            self.assertIn("3 /id", found)
        with self.subTest("error with details"):
            detail = {"@type": "x", "metadata": {"errors": [None]}}
            self.assertEqual(faults(called(good, error(data=[detail]))), [])
        with self.subTest("replies out of order"):
            made = Made().client(post(json.dumps(good).encode()), 0)
            made.client(post(json.dumps({**good, "id": 2}).encode()), 1)
            made.agent(reply({**ok, "id": 2}), 1).agent(reply(ok), 0)
            self.assertEqual(faults(made), [])

    def test_unchecked_frames_are_faults(self) -> None:
        sent_ok = post(json.dumps(request()).encode())
        stream = post(json.dumps(request("SendStreamingMessage")).encode())
        unended = stream_head() + chunk(b"data: {}") + LAST_CHUNK
        gzip = ["Content-Encoding: gzip", "Content-Length: 2"]
        nan = {"message": {**MESSAGE, "parts": [{"data": float("nan")}]}}
        endless = {"message": {**MESSAGE, "metadata": {"k": float("-inf")}}}
        twice = json.dumps(answer({"task": TASK}))[:-1] + ', "result": {}}'
        method = json.dumps(request())[:-1] + ', "method": "SendMessage"}'
        half = Made().client(sent_ok[:-5]).agent(reply(error())).end("client")
        cases = {
            "NaN": (called(request(params=nan), error()), ["1 /"]),
            "-Infinity": (called(request(params=endless), error()), ["1 /"]),
            "result twice": (
                Made().client(sent_ok).agent(reply(twice.encode())),
                ["2 /"],
            ),
            "method twice": (
                Made().client(post(method.encode())).agent(reply(error())),
                ["1 /"],
            ),
            "reply to half a request": (half, ["1 /", "2 /"]),
            **{
                f"{line} is another path": (
                    Made()
                    .client(message(f"{line} HTTP/1.1", ["Host: a"]))
                    .agent(reply(b"" if line.startswith("HEAD") else answer(TASK))),
                    ["1 /", "2 /"],
                )
                for line in ("POST /v1", "PUT /", "HEAD /.well-known/agent-card.json")
            },
            "unended event": (Made().client(stream).agent(unended), ["3 /"]),
            "cut": (Made().client(sent_ok[:-5]).end("client"), ["1 /"]),
            "no reply": (Made().client(sent_ok).end("agent"), ["2 /"]),
            "no connection": (Made().add("unreachable", conn=0, error="no"), ["1 /"]),
            "unparsed": (Made().client(b"junk\r\n\r\n"), ["1 /"]),
            "not JSON": (Made().client(sent_ok).agent(reply(b"oops")), ["2 /"]),
            "encoded": (
                Made().client(sent_ok).agent(message("HTTP/1.1 200 OK", gzip, b"{}")),
                ["2 /"],
            ),
            "another path": (
                Made().client(get("/x")).agent(reply(answer(TASK))),
                ["1 /", "2 /"],
            ),
            "card that is none": (
                Made().client(get()).agent(reply(b"no", "404 Not Found")),
                ["2 /"],
            ),
        }
        for name, (made, expected) in cases.items():
            with self.subTest(name):
                self.assertEqual(pointers(faults(made)), expected)
        with self.subTest("no frames"):
            line = "schema: no frames in the trace\n"
            self.assertEqual(run(Made().text()), (1, line))

    def test_stream_the_client_left_passes(self) -> None:
        for leave in (Made.end, Made.lost):
            with self.subTest(leave.__name__):
                made = streaming(b": ping\r\n\r\n", event(answer({"task": TASK})))
                leave(made, "client")
                self.assertIn(
                    "SendStreamingMessage stream cut by client", made.labels()
                )
                self.assertEqual(faults(made), [])
        with self.subTest("before the first event"):
            self.assertEqual(faults(streaming().end("client")), [])
        with self.subTest("an unended event"):
            made = streaming(event(answer({"task": TASK})), b"data: {}\r\n")
            self.assertEqual(pointers(faults(made.end("client"))), ["4 /"])
        with self.subTest("the events are still checked"):
            made = streaming(event(answer(TASK))).end("client")
            self.assertIn("3 /result/id", pointers(faults(made)))

    def test_other_cuts_are_faults(self) -> None:
        asked = json.dumps(request()).encode()
        half = message("HTTP/1.1 200 OK", ["Content-Length: 9"])
        cases = {
            "stream cut by agent": (streaming().end("agent"), ["3 /"]),
            "stream cut by tap": (streaming().add("stop"), ["3 /"]),
            "reply cut by client": (
                Made().client(post(asked)).agent(half).end("client"),
                ["2 /"],
            ),
            "request cut by client": (
                Made().client(post(asked)[:-5]).end("client"),
                ["1 /"],
            ),
        }
        for name, (made, expected) in cases.items():
            with self.subTest(name):
                self.assertTrue(
                    made.labels()[-1].endswith(name.removeprefix("stream "))
                )
                self.assertEqual(pointers(faults(made)), expected)

    def test_frames_with_nothing_to_check_pass(self) -> None:
        made = Made().client(get()).agent(reply(CARD))
        asked = json.dumps(request("SendStreamingMessage")).encode()
        made.client(post(asked), 1).agent(stream_head(), 1)
        made.agent(chunk(b": ping\r\n\r\n") + chunk(event(answer({"task": TASK}))), 1)
        made.agent(LAST_CHUNK, 1)
        self.assertEqual(len(made.frames()), 7)
        self.assertEqual(faults(made), [])
        self.assertEqual(run(made.text()), (0, "schema: ok (7 frames)\n"))
        # An event is checked like a reply.
        made = Made().client(post(asked)).agent(stream_head())
        made.agent(chunk(event(answer(TASK))))
        self.assertIn("3 /result/id", pointers(faults(made)))

    def test_not_a_trace_exits_two(self) -> None:
        with self.subTest("no proto"), tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "trace.jsonl"
            path.write_text(called(request(), error()).text())
            gone = Path(directory) / "a2a.proto"
            said_ = io.StringIO()
            with (
                mock.patch("labtap.schema.PROTO", gone),
                contextlib.redirect_stderr(said_),
                self.assertRaises(SystemExit) as stopped,
            ):
                main([str(path)])
            self.assertEqual(stopped.exception.code, 2)
            self.assertEqual(said_.getvalue().count("\n"), 1)
            self.assertIn("scripts/bootstrap.sh", said_.getvalue())
        with self.subTest("a reader that leaves"):
            many = {"message": MESSAGE, **{f"x{n}": 1 for n in range(5000)}}
            with tempfile.TemporaryDirectory() as directory:
                path = Path(directory) / "trace.jsonl"
                path.write_text(called(request(params=many), error()).text())
                process = subprocess.Popen(
                    [sys.executable, "-m", "labtap.schema", str(path)],
                    cwd=ROOT,
                    stdout=subprocess.PIPE,
                    stderr=subprocess.PIPE,
                )
                assert process.stdout is not None and process.stderr is not None
                with process.stdout, process.stderr:
                    process.stdout.readline()
                    process.stdout.close()
                    self.assertEqual(process.stderr.read(), b"")
                self.assertEqual(process.wait(timeout=30), -signal.SIGPIPE)
        for text in ("", "not a trace\n"):
            with self.subTest(text):
                self.assertEqual(run(text), (2, ""))
        done = module()
        self.assertEqual((done.returncode, done.stdout), (2, ""))
        # A fault gives exit 1, and what came from the wire is escaped.
        made = called(request(params={"message": {**MESSAGE, "\x1b": 1}}), error())
        code, out = run(made.text())
        self.assertEqual(code, 1, out)
        self.assertEqual(
            out,
            "frame 1, SendMessage request no A2A-Version: /params/message/\\x1b: "
            "no such field in Message\n",
        )


def streaming(*sent: bytes) -> Made:
    """A stream that has not ended, with one chunk for each of `sent`."""
    asked = json.dumps(request("SendStreamingMessage")).encode()
    made = Made().client(post(asked)).agent(stream_head())
    for data in sent:
        made.agent(chunk(data))
    return made


def module(*args: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [sys.executable, "-m", "labtap.schema", *args],
        cwd=ROOT,
        check=False,
        capture_output=True,
        text=True,
    )


def run(text: str) -> tuple[int, str]:
    with tempfile.TemporaryDirectory() as directory:
        path = Path(directory) / "trace.jsonl"
        path.write_text(text)
        done = module(str(path))
    return done.returncode, done.stdout


def snapshot() -> dict[Path, tuple[int, int]]:
    return {
        path: (path.stat().st_size, path.stat().st_mtime_ns) for path in SPEC.rglob("*")
    }


class SourceTest(unittest.TestCase):
    def test_changed_proto_changes_the_verdict(self) -> None:
        made = called(request(), answer({"task": TASK}))
        self.assertEqual(faults(made), [])
        old = "string context_id = 2;\n  // The current status"
        new = "string context_id = 2 [(google.api.field_behavior) = REQUIRED];\n"
        text = PROTO.read_text()
        self.assertEqual(text.count(old), 1)
        with tempfile.TemporaryDirectory() as directory:
            changed = Path(directory) / "a2a.proto"
            changed.write_text(text.replace(old, new + "  // The current status"))
            lines = Schema(changed).check(made.frames())
        self.assertEqual(pointers(lines), ["2 /result/task/contextId"])

    def test_compiling_leaves_vendor_clean(self) -> None:
        before = snapshot()
        Schema()
        self.assertEqual(snapshot(), before)
        self.assertEqual(git(SPEC, "status", "--porcelain", "--ignored"), "")


if __name__ == "__main__":
    unittest.main()
