"""Made-up traces for the frames and trace check tests: D3's records, and HTTP by hand."""

import json
import tempfile
from pathlib import Path
from typing import Any

from labtap.frames import Frame, frames, read_trace

TAP, AGENT = "http://127.0.0.1:9998", "http://127.0.0.1:41000"
CARD_PATH = "/.well-known/agent-card.json"


class Made:
    """A trace being written. `ms` of a record is ten times its `seq`."""

    def __init__(self) -> None:
        self.lines: list[str] = []
        self.add("start", format=1, time="t", listen=TAP, to=AGENT)

    def add(self, kind: str, **fields: Any) -> "Made":
        seq = len(self.lines)
        record = {"seq": seq, "ms": seq * 10.0, "kind": kind, **fields}
        self.lines.append(json.dumps(record) + "\n")
        return self

    def data(self, side: str, data: bytes, conn: int) -> "Made":
        text = data.decode("latin-1")
        return self.add("data", conn=conn, **{"from": side}, bytes=text)

    def client(self, data: bytes, conn: int = 0) -> "Made":
        return self.data("client", data, conn)

    def agent(self, data: bytes, conn: int = 0) -> "Made":
        return self.data("agent", data, conn)

    def end(self, side: str, conn: int = 0) -> "Made":
        return self.add("end", conn=conn, **{"from": side})

    def lost(self, side: str, conn: int = 0) -> "Made":
        return self.add("lost", conn=conn, **{"from": side}, error="reset")

    def text(self) -> str:
        return "".join(self.lines)

    def frames(self) -> list[Frame]:
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "trace.jsonl"
            path.write_text(self.text())
            return frames(read_trace(path))

    def labels(self) -> list[str]:
        return [frame.label for frame in self.frames()]


def message(start: str, headers: list[str], body: bytes = b"") -> bytes:
    head = "".join(f"{line}\r\n" for line in [start, *headers])
    return head.encode("latin-1") + b"\r\n" + body


def get(path: str = CARD_PATH, method: str = "GET") -> bytes:
    return message(f"{method} {path} HTTP/1.1", ["Host: 127.0.0.1:9998"])


def post(body: bytes, *headers: str) -> bytes:
    return message(
        "POST / HTTP/1.1",
        ["Host: 127.0.0.1:9998", f"Content-Length: {len(body)}", *headers],
        body,
    )


def rpc(method: str = "SendMessage", *headers: str) -> bytes:
    body = json.dumps({"jsonrpc": "2.0", "id": 1, "method": method}).encode()
    return post(body, *headers)


def reply(body: Any, status: str = "200 OK") -> bytes:
    raw = body if isinstance(body, bytes) else json.dumps(body).encode()
    return message(f"HTTP/1.1 {status}", [f"Content-Length: {len(raw)}"], raw)


def card(*urls: str) -> bytes:
    return reply({"supportedInterfaces": [{"url": url} for url in urls]})


def task(state: str = "TASK_STATE_COMPLETED") -> dict[str, Any]:
    return {"id": 1, "result": {"task": {"id": "x", "status": {"state": state}}}}


ERROR = {"id": 1, "error": {"code": -32009, "message": "no"}}


def stream_head() -> bytes:
    return message(
        "HTTP/1.1 200 OK",
        ["Content-Type: text/event-stream", "Transfer-Encoding: chunked"],
    )


def chunk(data: bytes) -> bytes:
    return f"{len(data):x}\r\n".encode() + data + b"\r\n"


LAST_CHUNK = b"0\r\n\r\n"


def event(body: Any, newline: bytes = b"\r\n") -> bytes:
    return b"data: " + json.dumps(body).encode() + newline + newline
