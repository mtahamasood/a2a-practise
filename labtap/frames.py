"""Reads a trace (D3) and works out its frames and their labels (phase 1 D5).

The segments are replayed in order through two `h11` connections per trace connection. Each reads
one side and is told the other side's events. `h11` normalises what it parses, so a frame's start
line and headers are cut from the bytes themselves.
"""

import bisect
import json
import re
import sys
from collections.abc import Iterator
from dataclasses import dataclass
from pathlib import Path
from typing import Any, NamedTuple

import h11

CARD_PATH = b"/.well-known/agent-card.json"
SIDES = ("client", "agent")
# The fields of each kind of record, besides seq, ms and kind.
FIELDS: dict[str, tuple[str, ...]] = {
    "start": ("format", "time", "listen", "to"),
    "open": ("conn",),
    "data": ("conn", "from", "bytes"),
    "end": ("conn", "from"),
    "lost": ("conn", "from", "error"),
    "unreachable": ("conn", "error"),
    "stop": (),
}


# What `_record` raises for a line that is not a record.
_BAD_RECORD = (
    ValueError,
    KeyError,
    TypeError,
    AttributeError,
    ArithmeticError,
    RecursionError,
)


class NotATrace(Exception):
    """The file is not a trace; the message says why, in one line."""


@dataclass(frozen=True)
class Record:
    seq: int
    ms: float
    kind: str
    conn: int = -1
    side: str = ""  # the record's `from`
    data: bytes = b""
    error: str = ""


@dataclass(frozen=True)
class Trace:
    listen: str  # the tap's URL
    to: str  # the agent's URL
    records: list[Record]
    incomplete: bool  # an incomplete last line was ignored


@dataclass(frozen=True)
class Frame:
    seq: int  # of the record that completed it
    ms: float
    conn: int
    sender: str  # "client" or "agent"
    label: str
    # request, reply, stream start, event, stream end, cut, no reply, unreachable or unparsed
    kind: str
    exchange: int = (
        -1
    )  # counts the requests of one connection; a reply has its request's
    start_line: str = ""  # as sent, decoded as Latin-1; "" for events and the like
    headers: tuple[str, ...] = ()  # the header lines as sent
    body: bytes = b""  # without chunk framing; for an event, its data
    status: int | None = None  # the HTTP status of the reply or stream
    detail: str = ""  # why it is unparsed or unreachable

    def header(self, name: str) -> str | None:
        """The value of the first header of this name, in any case."""
        return _header(self.headers, name)

    def json(self) -> Any:
        """The body as JSON; None if it is not JSON or has a `Content-Encoding`."""
        return None if _encoded(self.headers) else _json(self.body)


def _header(lines: tuple[str, ...], name: str) -> str | None:
    for line in lines:
        key, _, value = line.partition(":")
        if key.lower() == name.lower():
            return value.strip()
    return None


def _encoded(headers: tuple[str, ...]) -> bool:
    return (_header(headers, "content-encoding") or "identity").lower() != "identity"


def _json(data: bytes) -> Any:
    try:
        return json.loads(data)
    except (ValueError, RecursionError):
        return None


def _record(line: bytes) -> Record:
    raw = json.loads(line)
    kind = raw["kind"]
    missing = [name for name in ("seq", "ms", *FIELDS[kind]) if name not in raw]
    if missing:
        raise ValueError(f"a {kind} record has no {missing[0]}")
    side = raw.get("from", "")
    if "from" in FIELDS[kind] and side not in SIDES:
        raise ValueError(f"unknown side {side!r}")
    return Record(
        seq=int(raw["seq"]),
        ms=float(raw["ms"]),
        kind=kind,
        conn=int(raw.get("conn", -1)),
        side=side,
        data=raw.get("bytes", "").encode("latin-1"),
        error=str(raw.get("error", "")),
    )


def read_trace(path: str | Path) -> Trace:
    """Raises `NotATrace`, also for a file that cannot be read."""
    try:
        lines = Path(path).read_bytes().split(b"\n")
    except OSError as error:
        raise NotATrace(error.strerror or str(error)) from error
    tail = lines.pop()  # empty when the file ends with a newline
    records: list[Record] = []
    incomplete = False
    for number, line in enumerate([*lines, tail] if tail else lines, 1):
        try:
            records.append(_record(line))
        except _BAD_RECORD as e:
            if number > len(lines):
                incomplete = True
                break
            raise NotATrace(f"line {number} is not a record") from e
    if not records or records[0].kind != "start":
        raise NotATrace("the first line is not a start record")
    start = json.loads(lines[0] if lines else tail)
    if start["format"] != 1:
        raise NotATrace("the format is not 1")
    return Trace(str(start["listen"]), str(start["to"]), records, incomplete)


def _label(text: str) -> str:
    return re.sub(r"[^A-Za-z0-9 ._=/+-]", "?", text)[:80]


def _outcome(value: Any, fallback: str) -> str:
    if isinstance(value, dict):
        error, result = value.get("error"), value.get("result")
        if isinstance(error, dict) and "code" in error:
            return f"error {error['code']}"
        if isinstance(result, dict):
            # A bare Task, as `GetTask` returns it, and a list (phase 2 D2).
            status = result.get("status")
            if isinstance(status, dict) and isinstance(status.get("state"), str):
                return f"task {status['state']}"
            if isinstance(result.get("tasks"), list):
                return f"tasks {len(result['tasks'])}"
        if isinstance(result, dict) and len(result) == 1:
            ((key, inner),) = result.items()
            status = inner.get("status") if isinstance(inner, dict) else None
            state = status.get("state") if isinstance(status, dict) else None
            return f"{key} {state}" if isinstance(state, str) else str(key)
    return fallback


class _Events:
    """Server-sent events, from a body that arrives in pieces."""

    def __init__(self) -> None:
        self.pending = bytearray()  # the event not yet ended
        self._line = bytearray()
        self._data: list[bytes] = []
        self._after_cr = False
        self._first = True

    def feed(self, data: bytes) -> Iterator[bytes | None]:
        """The data of each event that `data` completes; None for one with no data."""
        for byte in data:
            after_cr, self._after_cr = self._after_cr, byte == 13
            if after_cr and byte == 10:  # the second half of a CRLF
                if self.pending:
                    self.pending.append(byte)  # an unended event is kept as sent
                continue
            self.pending.append(byte)
            if byte not in (10, 13):
                self._line.append(byte)
                continue
            line = bytes(self._line)
            self._line.clear()
            if self._first:  # SSE skips a byte order mark at the start
                line, self._first = line.removeprefix(b"\xef\xbb\xbf"), False
            if line:
                name, _, value = line.partition(b":")
                if name == b"data":
                    self._data.append(value.removeprefix(b" "))
                continue
            if len(self.pending) > 1:  # not just one more blank line
                yield b"\n".join(self._data) if self._data else None
            self.pending.clear()
            self._data = []


class _Head(NamedTuple):
    start_line: str
    headers: tuple[str, ...]


def _head(raw: bytes) -> _Head:
    lines = [line.removesuffix(b"\r") for line in raw.split(b"\n")]
    text = [line.decode("latin-1") for line in lines[: lines.index(b"")]]
    return _Head(text[0], tuple(text[1:]))


_NO_HEAD = _Head("", ())


class _Side:
    """One direction: its `h11` reader and every byte fed to it."""

    def __init__(self, name: str, role: Any) -> None:
        self.name = name
        self.role = role
        self.h11 = self._parser()
        self.raw = bytearray()
        self._ends: list[int] = []
        self._when: list[tuple[int, float]] = []

    def _parser(self) -> h11.Connection:
        # The trace is finite, so a head of any size is read however it was split.
        return h11.Connection(self.role, max_incomplete_event_size=sys.maxsize)

    def restart(self) -> None:
        """A new reader, given what the old one has not used."""
        unused = self.h11.trailing_data[0]
        self.h11 = self._parser()
        if unused:  # to `h11`, no bytes mean the end
            self.h11.receive_data(unused)

    def receive(self, data: bytes, seq: int, ms: float) -> None:
        self.raw += data
        self._ends.append(len(self.raw))
        self._when.append((seq, ms))
        self.h11.receive_data(data)

    def latest(self) -> tuple[int, float]:
        return self._when[-1]

    def position(self) -> int:
        """How many bytes `h11` has used."""
        return len(self.raw) - len(self.h11.trailing_data[0])

    def when(self) -> tuple[int, float]:
        """The record that held the last byte used."""
        return self._when[bisect.bisect_left(self._ends, self.position())]


@dataclass
class _Exchange:
    number: int
    method: str
    path: str
    card: bool
    head: _Head
    body: bytearray
    request_done: bool = False
    status: int | None = None  # set once the reply's head is read
    reply_head: _Head | None = None
    reply_body: bytearray | None = None
    events: _Events | None = None
    reply_done: bool = False

    def op(self) -> str:
        if self.card:
            return "card"
        value = _json(bytes(self.body)) if self.request_done else None
        if (
            isinstance(value, dict)
            and value.get("jsonrpc") == "2.0"
            and isinstance(value.get("method"), str)
        ):
            return str(value["method"])
        return f"{self.method} {self.path}"


def _partial_op(head: bytes) -> str:
    """`<method> <path> ` of a request whose head never ended; "" without a request line."""
    first, newline, _ = head.partition(b"\n")
    words = first.split()
    if not newline or len(words) < 2:
        return ""
    method, path = words[0], words[1].split(b"?")[0]
    if method == b"GET" and path == CARD_PATH:
        return "card "
    return f"{method.decode('latin-1')} {path.decode('latin-1')} "


class _Connection:
    def __init__(self, number: int, found: list[Frame]) -> None:
        self.number = number
        self.found = found
        self.client = _Side("client", h11.SERVER)  # reads what the client sent
        self.agent = _Side("agent", h11.CLIENT)
        self.exchange: _Exchange | None = None
        self.count = 0
        self.left = ""  # the side that left first
        self.left_at = (0, 0.0)
        self.dead = False  # unparsed, or no agent: nothing more is expected
        self.closing: tuple[int, float] | None = None  # while the agent's EOF is read

    def emit(
        self,
        side: _Side,
        label: str,
        kind: str,
        at: tuple[int, float],
        head: _Head = _NO_HEAD,
        body: bytes | bytearray = b"",
        detail: str = "",
    ) -> None:
        exchange = self.exchange
        self.found.append(
            Frame(
                seq=at[0],
                ms=at[1],
                conn=self.number,
                sender=side.name,
                label=_label(label),
                kind=kind,
                exchange=self.count if exchange is None else exchange.number,
                start_line=head.start_line,
                headers=head.headers,
                body=bytes(body),
                status=exchange.status if exchange and side is self.agent else None,
                detail=detail,
            )
        )

    def data(self, record: Record) -> None:
        side = self.client if record.side == "client" else self.agent
        if not self.dead:
            side.receive(record.data, record.seq, record.ms)
            self._read()

    def leave(self, record: Record) -> None:
        at = (record.seq, record.ms)
        if not self.left:
            self.left, self.left_at = record.side, at
        # A reply with no length ends where the agent ends it.
        if (
            record.kind == "end"
            and record.side == "agent"
            and not self.dead
            and self.agent.h11.their_state is h11.SEND_BODY
        ):
            self.closing = at
            self.agent.h11.receive_data(b"")
            self._read(eof=True)

    def _read(self, eof: bool = False) -> None:
        side = self.client
        try:
            moved = True
            while moved and not self.dead:
                # The client first, to the end: a reply is named by its whole request.
                side, moved = self.client, False
                while self._step(side):
                    moved = True
                side = self.agent
                moved = self._step(side) or moved
                states = (
                    *self.client.h11.states.values(),
                    *self.agent.h11.states.values(),
                )
                if all(state is h11.DONE for state in states):
                    self.client.h11.start_next_cycle()
                    self.agent.h11.start_next_cycle()
                    self.exchange = None
                    moved = True
                elif (
                    self.exchange is not None
                    and self.exchange.reply_done
                    and self.client.h11.their_state is not h11.SEND_BODY
                    and self.client.h11.trailing_data[0]
                ):
                    # A request sent behind one whose reply closed the connection.
                    self.client.restart()
                    self.agent.restart()
                    self.exchange = None
                    moved = True
        except h11.ProtocolError as error:
            if eof:
                return  # the body is short: an early end is a cut, not unparsed
            self.emit(side, "unparsed", "unparsed", side.latest(), detail=str(error))
            self.dead = True

    def _step(self, side: _Side) -> bool:
        """Takes one event from one side; False when there is none."""
        # `h11` rejects a pipelined request once a reply says it will close.
        if side is self.client and side.h11.their_state is h11.MUST_CLOSE:
            return False
        before = side.position()
        event = side.h11.next_event()
        if event is h11.NEED_DATA or event is h11.PAUSED:
            return False
        if isinstance(event, h11.ConnectionClosed):
            return False
        at = self.closing or side.when()
        raw = bytes(side.raw[before : side.position()])
        if side is self.client:
            self._request(event, raw, at)
        else:
            self._reply(event, raw, at)
        return True

    def _request(self, event: Any, raw: bytes, at: tuple[int, float]) -> None:
        if isinstance(event, h11.Request):
            path = event.target.split(b"?")[0]
            self.exchange = _Exchange(
                number=self.count,
                method=event.method.decode("latin-1"),
                path=path.decode("latin-1"),
                card=event.method == b"GET" and path == CARD_PATH,
                head=_head(raw),
                body=bytearray(),
            )
            self.count += 1
            # `h11` sends only HTTP/1.1, which needs a `Host`.
            if event.http_version != b"1.1":
                headers = list(event.headers)
                if not any(name == b"host" for name, _ in headers):
                    headers.append((b"host", b""))
                event = h11.Request(
                    method=event.method, target=event.target, headers=headers
                )
        self.agent.h11.send(event)
        exchange = self.exchange
        assert exchange is not None
        if isinstance(event, h11.Data):
            exchange.body += event.data
        elif isinstance(event, h11.EndOfMessage):
            exchange.request_done = True
            label = f"{exchange.op()} request"
            if not exchange.card:
                version = _header(exchange.head.headers, "a2a-version")
                label += (
                    " no A2A-Version" if version is None else f" A2A-Version={version}"
                )
            self.emit(self.client, label, "request", at, exchange.head, exchange.body)

    def _reply(self, event: Any, raw: bytes, at: tuple[int, float]) -> None:
        exchange = self.exchange
        if exchange is None:
            raise h11.RemoteProtocolError("a reply with no request")
        heads = (h11.InformationalResponse, h11.Response)
        if isinstance(event, heads) and event.http_version != b"1.1":
            # As for the request: the other parser is told of an HTTP/1.1 reply.
            self.client.h11.send(
                type(event)(
                    status_code=event.status_code,
                    headers=list(event.headers),
                    reason=event.reason,
                )
            )
        else:
            self.client.h11.send(event)
        if isinstance(event, h11.Response):
            exchange.status = event.status_code
            exchange.reply_head = _head(raw)
            exchange.reply_body = bytearray()
            content_type = dict(event.headers).get(b"content-type", b"").lower()
            stream = content_type.startswith(b"text/event-stream")
            if stream and not _encoded(_head(raw).headers):
                exchange.events = _Events()
                self._message(exchange, "stream start", at)
        elif isinstance(event, h11.Data):
            assert exchange.reply_body is not None
            if exchange.events is None:
                exchange.reply_body += event.data
                return
            for data in exchange.events.feed(bytes(event.data)):
                outcome = (
                    "no data" if data is None else _outcome(_json(data), "other data")
                )
                self.emit(
                    self.agent,
                    f"{exchange.op()} event {outcome}",
                    "event",
                    at,
                    body=data or b"",
                )
        elif isinstance(event, h11.EndOfMessage):
            exchange.reply_done = True
            if exchange.events is not None:
                label = f"{exchange.op()} stream end"
                unended = exchange.events.pending
                self.emit(self.agent, label, "stream end", at, body=unended)
            else:
                self._message(exchange, "reply", at)

    def _message(self, exchange: _Exchange, kind: str, at: tuple[int, float]) -> None:
        """The reply, or the head of a stream."""
        head, body = exchange.reply_head, bytes(exchange.reply_body or b"")
        assert head is not None
        label = f"{exchange.op()} {kind}"
        if kind == "reply":
            status = f"HTTP {exchange.status}"
            if not exchange.card and not _encoded(head.headers):
                status = _outcome(_json(body), status)
            label += f" {status}"
        self.emit(self.agent, label, kind, at, head, body)

    def finish(self, by: str, at: tuple[int, float]) -> None:
        """What the end of the connection, or of the tap, left unfinished."""
        if self.dead:
            return
        exchange = self.exchange
        unused = self.agent.h11.trailing_data[0]
        if exchange is None:
            partial = self.client.h11.trailing_data[0]
            if partial:
                label = f"{_partial_op(partial)}request cut by {by}"
                self.emit(self.client, label, "cut", at, body=partial)
            if unused:
                detail, last = "bytes after the reply", self.agent.latest()
                self.emit(
                    self.agent, "unparsed", "unparsed", last, body=unused, detail=detail
                )
            return
        op = exchange.op()
        if not exchange.request_done:
            label = f"{op} request cut by {by}"
            self.emit(self.client, label, "cut", at, exchange.head, exchange.body)
        if exchange.reply_done:
            return
        if exchange.reply_head is not None:
            what, body = "reply", exchange.reply_body or b""
            if exchange.events is not None:
                what, body = "stream", exchange.events.pending
            label = f"{op} {what} cut by {by}"
            self.emit(self.agent, label, "cut", at, exchange.reply_head, body)
        elif unused:
            label = f"{op} reply cut by {by}"
            self.emit(self.agent, label, "cut", at, body=unused)
        elif exchange.request_done:
            self.emit(self.agent, f"{op} no reply", "no reply", at)


def frames(trace: Trace) -> list[Frame]:
    """The frames of a trace, in the order in which they were completed."""
    found: list[Frame] = []
    connections: dict[int, _Connection] = {}
    stopped: tuple[int, float] | None = None
    for record in trace.records:
        if record.kind == "stop":
            stopped = (record.seq, record.ms)
            break
        if record.kind == "start":
            continue
        connection = connections.get(record.conn)
        if connection is None:
            connection = _Connection(record.conn, found)
            connections[record.conn] = connection
        if record.kind == "data":
            connection.data(record)
        elif record.kind in ("end", "lost"):
            connection.leave(record)
        elif record.kind == "unreachable":
            connection.emit(
                connection.agent,
                "no connection to the agent",
                "unreachable",
                (record.seq, record.ms),
                detail=record.error,
            )
            connection.dead = True
    for connection in connections.values():
        if connection.left:
            connection.finish(connection.left, connection.left_at)
        elif stopped:
            connection.finish("tap", stopped)
    return sorted(found, key=lambda frame: frame.seq)
