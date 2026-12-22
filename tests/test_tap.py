"""The relay and its trace: phase 1 D1-D4 (`--to`), claim rows C1-C5.

Both ends are sockets this file holds, so every wait is for bytes, an end or an exit. The two
order claims are tested in this process, by what is called.
"""

import asyncio
import contextlib
import errno
import io
import json
import os
import select
import signal
import socket
import struct
import subprocess
import sys
import tempfile
import threading
import unittest
from pathlib import Path
from typing import Any
from unittest import mock

from labtap.__main__ import bind, tap
from labtap.frames import frames, read_trace
from labtap.relay import Relay, State, copy
from labtap.trace import Trace
from tests.launcher import LIMIT_S, Launcher

ROOT = Path(__file__).resolve().parents[1]

REQUEST = (
    b"POST /a HTTP/1.1\r\nhOsT: 127.0.0.1:1\r\nX-Odd:  one\r\nx-odd: two\r\n"
    b"Transfer-Encoding: chunked\r\n\r\n"
    b"4;name=value\r\n\xff\xfe\x00\x80\r\n0\r\nX-Trailer: T\r\n\r\n"
)
REPLY = (
    b"HTTP/1.1 200 oK\r\nSET-cookie: a\r\nSet-Cookie: b\r\n"
    b"transfer-encoding: chunked\r\n\r\n"
    b"3;Ext\r\n\xc3\x28\n\r\n0\r\nX-Sum: 9\r\n\r\n"
)


class Tap(Launcher):
    """One `python -m labtap`, waited for and stopped as the launcher is."""

    def __init__(self, trace: Path | str, to: int, port: int = 0) -> None:
        self.log = tempfile.TemporaryFile("w+")  # noqa: SIM115 (closed by stop)
        self.process = subprocess.Popen(
            command(trace, f"http://127.0.0.1:{to}", port),
            cwd=ROOT,
            stdout=subprocess.PIPE,
            stderr=self.log,
            bufsize=0,
        )
        try:
            self.ready_line = self._read_line()
            self.port = int(self.ready_line.rsplit(":", 1)[1])
        except BaseException:
            self.stop()
            raise


def command(trace: Path | str, to: str, port: int = 0) -> list[str]:
    args = ["--port", str(port), "--trace", str(trace), "--to", to]
    return [sys.executable, "-m", "labtap", *args]


def records(trace: Path) -> list[dict[str, Any]]:
    return [json.loads(line) for line in trace.read_text("ascii").splitlines()]


def said(trace: Path, side: str) -> bytes:
    return b"".join(
        record["bytes"].encode("latin-1")
        for record in records(trace)
        if record["kind"] == "data" and record["from"] == side
    )


def leavers(trace: Path) -> list[tuple[str, str]]:
    return [
        (record["kind"], record["from"])
        for record in records(trace)
        if record["kind"] in ("end", "lost")
    ]


def read(sock: socket.socket, size: int) -> bytes:
    data = b""
    while len(data) < size:
        chunk = sock.recv(size - len(data))
        if not chunk:
            break
        data += chunk
    return data


def read_to_end(sock: socket.socket) -> bytes:
    data = b""
    while chunk := sock.recv(65536):
        data += chunk
    return data


def reset(sock: socket.socket) -> None:
    """Closes with a reset in place of an end."""
    sock.setsockopt(socket.SOL_SOCKET, socket.SO_LINGER, struct.pack("ii", 1, 0))
    sock.close()


class Bed(unittest.TestCase):
    """A directory for traces, a fake agent's listener, and what gets cleaned up."""

    def setUp(self) -> None:
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.directory = Path(directory.name)
        self.trace = self.directory / "runs" / "trace.jsonl"
        self.agent = socket.create_server(("127.0.0.1", 0))
        self.agent.settimeout(LIMIT_S)
        self.addCleanup(self.agent.close)
        self.agent_port: int = self.agent.getsockname()[1]

    def start(self, trace: Path | str | None = None, to: int | None = None) -> Tap:
        running = Tap(trace or self.trace, to or self.agent_port)
        self.addCleanup(running.stop)
        return running

    def client(self, running: Tap) -> socket.socket:
        client = socket.create_connection(("127.0.0.1", running.port), LIMIT_S)
        self.addCleanup(client.close)
        return client

    def accept(self) -> socket.socket:
        server, _ = self.agent.accept()
        server.settimeout(LIMIT_S)
        self.addCleanup(server.close)
        return server

    def pair(self, running: Tap) -> tuple[socket.socket, socket.socket]:
        client = self.client(running)
        return client, self.accept()

    def exchange(self, running: Tap) -> None:
        """One request and one reply, each side ending after its own."""
        client, server = self.pair(running)
        client.sendall(REQUEST)
        client.shutdown(socket.SHUT_WR)
        self.assertEqual(read_to_end(server), REQUEST)
        server.sendall(REPLY)
        server.shutdown(socket.SHUT_WR)
        self.assertEqual(read_to_end(client), REPLY)


class ForwardTest(Bed):
    def test_both_ends_read_the_bytes_sent(self) -> None:
        self.exchange(self.start())

    def test_trace_holds_the_same_bytes(self) -> None:
        running = self.start()
        self.exchange(running)
        self.assertEqual(said(self.trace, "client"), REQUEST)
        self.assertEqual(said(self.trace, "agent"), REPLY)
        first, opened = records(self.trace)[:2]
        self.assertEqual(
            (first["kind"], first["format"], first["listen"], first["to"]),
            (
                "start",
                1,
                f"http://127.0.0.1:{running.port}",
                f"http://127.0.0.1:{self.agent_port}",
            ),
        )
        self.assertEqual((opened["kind"], opened["conn"]), ("open", 0))
        seqs = [record["seq"] for record in records(self.trace)]
        self.assertEqual(seqs, list(range(len(seqs))))

    def test_event_arrives_before_the_next_is_sent(self) -> None:
        client, server = self.pair(self.start())
        for event in (b"data: 1\r\n\r\n", b"data: 2\r\n\r\n"):
            server.sendall(event)
            self.assertEqual(read(client, len(event)), event)

    def test_segment_is_recorded_before_it_is_forwarded(self) -> None:
        calls: list[str] = []
        asyncio.run(run_copy(calls, [b"one", b"two"]))
        self.assertEqual(calls[:4], ["record", "write", "record", "write"])


class FakeReader:
    def __init__(self, segments: list[bytes]) -> None:
        self.segments = segments

    async def recv(self) -> bytes:
        return self.segments.pop(0) if self.segments else b""

    def shutdown(self) -> None: ...


class FakeWriter:
    def __init__(self, calls: list[str], broken: bool = False) -> None:
        self.calls = calls
        self.broken = broken

    async def send(self, data: bytes) -> None:
        self.calls.append("write")
        if self.broken:
            raise ConnectionResetError("gone")

    def send_eof(self) -> None: ...

    def shutdown(self) -> None: ...


class FakeTrace:
    def __init__(self, calls: list[str]) -> None:
        self.calls = calls
        self.fields: list[dict[str, object]] = []

    def record(self, kind: str, /, **fields: object) -> None:
        self.calls.append("record")
        self.fields.append({"kind": kind, **fields})


async def run_copy(
    calls: list[str], segments: list[bytes], broken: bool = False
) -> FakeTrace:
    """`copy` from the agent's side to a client's writer that may fail."""
    trace = FakeTrace(calls)
    reader, writer = FakeReader(segments), FakeWriter(calls, broken)
    await copy(reader, writer, trace, 0, "agent", State())
    return trace


class LeaveTest(Bed):
    def test_agent_sees_the_client_leave(self) -> None:
        client, server = self.pair(self.start())
        server.sendall(b"data: 1\r\n\r\n")
        read(client, 11)
        client.close()
        self.assertEqual(server.recv(1), b"")
        self.assertEqual(leavers(self.trace)[0], ("end", "client"))

    def test_client_sees_the_agent_leave(self) -> None:
        client, server = self.pair(self.start())
        server.sendall(b"data: 1\r\n\r\n")
        server.close()
        self.assertEqual(read_to_end(client), b"data: 1\r\n\r\n")
        self.assertEqual(leavers(self.trace)[0], ("end", "agent"))

    def test_client_reset_names_the_client(self) -> None:
        client, server = self.pair(self.start())

        def stream() -> None:
            try:
                while True:
                    server.sendall(b"data: x\r\n\r\n" * 1000)
            except (ConnectionResetError, BrokenPipeError):
                pass  # the agent has seen the client leave

        agent = threading.Thread(target=stream, daemon=True)
        agent.start()
        self.assertTrue(client.recv(1))
        client.close()  # with data unread, so this resets the connection
        agent.join(LIMIT_S)
        self.assertFalse(agent.is_alive())
        self.assertEqual(leavers(self.trace), [("lost", "client")])
        # Which side of the tap notices a reset first is the kernel's choice, so the case
        # where only the write fails is made here: it names the side written to.
        trace = asyncio.run(run_copy([], [b"event"], broken=True))
        lost = trace.fields[-1]
        self.assertEqual((lost["kind"], lost["from"]), ("lost", "client"))
        self.assertIn("gone", str(lost["error"]))

    def test_reply_sent_before_leaving_survives(self) -> None:
        """An agent that refuses an upload early: its reply still reaches the client."""
        running = self.start()

        def upload(client: socket.socket) -> None:
            with contextlib.suppress(OSError):  # the tap may refuse the rest
                client.sendall(b"x" * 20_000_000)

        for attempt in range(1, 4):  # the failure this guards against is a race
            client, server = self.pair(running)
            sending = threading.Thread(target=upload, args=(client,), daemon=True)
            sending.start()
            self.assertEqual(len(read(server, 1000)), 1000)
            server.sendall(REPLY)
            server.close()  # with the upload unread, so this resets the connection
            self.assertEqual(read_to_end(client), REPLY)
            sending.join(LIMIT_S)
            self.assertFalse(sending.is_alive())
            self.assertEqual(said(self.trace, "agent"), REPLY * attempt)
            self.assertEqual(leavers(self.trace), [("lost", "agent")] * attempt)

    def test_no_length_reply_after_early_refusal(self) -> None:
        """Whole when the agent ended it before the reset, cut when it only reset."""
        head = b"POST /nope HTTP/1.1\r\nHost: a\r\nContent-Length: 20000000\r\n\r\n"
        answer = b"HTTP/1.1 413 No\r\nConnection: close\r\n\r\ntoo big"
        running = self.start()

        def upload(client: socket.socket) -> None:
            with contextlib.suppress(OSError):  # the tap may refuse the rest
                client.sendall(head + b"x" * 20_000_000)

        replies = [("reply HTTP 413", True), ("reply cut by agent", False)] * 3
        for conn, (_, ends) in enumerate(replies):
            client, server = self.pair(running)
            sending = threading.Thread(target=upload, args=(client,), daemon=True)
            sending.start()
            self.assertEqual(len(read(server, 1000)), 1000)
            server.sendall(answer)
            if ends:
                server.shutdown(socket.SHUT_WR)
            server.close()  # with the upload unread, so this resets the connection
            self.assertEqual(read_to_end(client), answer, conn)
            sending.join(LIMIT_S)
            self.assertFalse(sending.is_alive())
        self.assertEqual(running.end(signal.SIGTERM), (0, ""))
        found = frames(read_trace(self.trace))
        for conn, (reply, _) in enumerate(replies):
            with self.subTest(conn=conn, reply=reply):
                labels = [frame.label for frame in found if frame.conn == conn]
                expected = ["POST /nope request cut by agent", f"POST /nope {reply}"]
                self.assertEqual(labels, expected)

    def test_client_reset_ends_an_agent_that_does_not_read(self) -> None:
        client, server = self.pair(self.start())
        server.sendall(b"data: x\r\n\r\n")
        self.assertTrue(client.recv(1))
        client.setblocking(False)
        # Upload until no more is taken, so that the tap is held up sending to the agent.
        while select.select([], [client], [], 0.5)[1]:
            client.send(b"x" * 65536)
        reset(client)
        with self.assertRaises((ConnectionResetError, BrokenPipeError)):
            while True:  # the agent streams on, and reads nothing
                server.sendall(b"data: x\r\n\r\n" * 1000)
        self.assertEqual(leavers(self.trace), [("lost", "client")])

    def test_reset_is_recorded_as_lost_and_ends_both(self) -> None:
        running = self.start()
        for conn, leaver in enumerate(("client", "agent")):
            with self.subTest(leaver):
                client, server = self.pair(running)
                server.sendall(REPLY)
                self.assertEqual(read(client, len(REPLY)), REPLY)
                left, other = (client, server)
                if leaver == "agent":
                    left, other = server, client
                reset(left)
                self.assertEqual(other.recv(1), b"")
                lost = [r for r in records(self.trace) if r.get("conn") == conn][-1]
                self.assertEqual((lost["kind"], lost["from"]), ("lost", leaver))
                self.assertIn("ConnectionResetError", lost["error"])
        self.assertEqual(leavers(self.trace), [("lost", "client"), ("lost", "agent")])

    def test_unreachable_agent_sends_no_bytes(self) -> None:
        with socket.socket() as held:  # bound and not listening: refused
            held.bind(("127.0.0.1", 0))
            running = self.start(to=held.getsockname()[1])
            client = self.client(running)
            self.assertEqual(read_to_end(client), b"")
        kinds = [record["kind"] for record in records(self.trace)]
        self.assertEqual(kinds, ["start", "open", "unreachable"])


class LifecycleTest(Bed):
    def test_socket_local_address_is_loopback(self) -> None:
        with bind(0) as listener:
            self.assertEqual(listener.getsockname()[0], "127.0.0.1")

    def test_other_upstream_host_refused(self) -> None:
        for to in (
            "http://localhost:9999",
            "http://0.0.0.0:9999",
            "http://127.0.0.1.example.invalid:9999",
            "http://127.0.0.1:9999@example.invalid:80",
            "https://127.0.0.1:9999",
            "http://127.0.0.1",
            "http://127.0.0.1:99999",
        ):
            with self.subTest(to):
                done = subprocess.run(
                    command(self.trace, to),
                    cwd=ROOT,
                    check=False,
                    capture_output=True,
                    text=True,
                    timeout=LIMIT_S,
                )
                self.assertEqual((done.returncode, done.stdout), (2, ""))
                self.assertIn("--to", done.stderr)
        self.assertFalse(self.trace.exists())

    def test_own_port_as_upstream_refused(self) -> None:
        with bind(0) as free:
            port = free.getsockname()[1]
        done = subprocess.run(
            command(self.trace, f"http://127.0.0.1:{port}", port),
            cwd=ROOT,
            check=False,
            capture_output=True,
            text=True,
            timeout=LIMIT_S,
        )
        self.assertEqual((done.returncode, done.stdout), (1, ""))
        self.assertEqual(len(done.stderr.splitlines()), 1, done.stderr)
        self.assertTrue(done.stderr.startswith("labtap: "), done.stderr)
        self.assertFalse(self.trace.exists())

    def test_failed_accept_is_said_and_retried(self) -> None:
        class Full(socket.socket):
            """A listener whose first accept finds too many open files."""

            failures = 1

            def accept(self) -> tuple[socket.socket, Any]:
                if self.failures:
                    self.failures -= 1
                    raise OSError(errno.EMFILE, os.strerror(errno.EMFILE))
                return super().accept()

        async def run(listener: socket.socket) -> None:
            relay = Relay(listener, ("127.0.0.1", self.agent_port), FakeTrace([]))
            await relay.start()
            try:
                address = listener.getsockname()
                with socket.create_connection(address, LIMIT_S) as client:
                    client.sendall(b"hello")
                    server = await asyncio.to_thread(self.accept)
                    self.assertEqual(await asyncio.to_thread(read, server, 5), b"hello")
            finally:
                await relay.close()

        errors = io.StringIO()
        with Full() as listener, contextlib.redirect_stderr(errors):
            listener.bind(("127.0.0.1", 0))
            asyncio.run(run(listener))
        lines = errors.getvalue().splitlines()
        self.assertEqual(len(lines), 1, lines)
        self.assertTrue(lines[0].startswith("labtap: "), lines)

    def test_ready_line_after_accept(self) -> None:
        running = self.start()
        self.assertEqual(running.ready_line, f"ready http://127.0.0.1:{running.port}")
        self.exchange(running)
        self.assertEqual(running.end(signal.SIGTERM), (0, ""))

    def test_ready_line_waits_for_listen(self) -> None:
        stop = asyncio.Event()
        lines: list[str] = []

        class Stdout(io.StringIO):
            def write(self, text: str) -> int:
                lines.append(text)
                port = int(text.rsplit(":", 1)[1])
                socket.create_connection(("127.0.0.1", port), LIMIT_S).close()
                stop.set()
                return len(text)

        code = asyncio.run(tap(0, self.trace, self.agent_port, Stdout(), stop))
        self.assertEqual((code, len(lines)), (0, 1))

    def test_busy_port_leaves_an_existing_trace_alone(self) -> None:
        self.trace.parent.mkdir()
        self.trace.write_text("an earlier recording\n")
        done = subprocess.run(
            command(self.trace, "http://127.0.0.1:1", self.agent_port),
            cwd=ROOT,
            check=False,
            capture_output=True,
            text=True,
            timeout=LIMIT_S,
        )
        self.assertEqual((done.returncode, done.stdout), (1, ""))
        self.assertEqual(len(done.stderr.splitlines()), 1, done.stderr)
        self.assertTrue(done.stderr.startswith("labtap: "), done.stderr)
        self.assertEqual(self.trace.read_text(), "an earlier recording\n")

    def test_signals_exit_zero_with_an_open_stream(self) -> None:
        for signum in (signal.SIGINT, signal.SIGTERM):
            with self.subTest(signum.name):
                running = self.start()
                client, server = self.pair(running)
                server.sendall(b"data: 1\r\n\r\n")
                read(client, 11)
                self.assertEqual(running.end(signum), (0, ""))
                self.assertEqual(client.recv(1), b"")
                self.assertEqual(server.recv(1), b"")
                self.assertEqual(records(self.trace)[-1]["kind"], "stop")
                self.assertEqual(leavers(self.trace), [])
                self.assertEqual(running.errors(), "")


class RecordTest(Bed):
    def test_full_disk_keeps_forwarding(self) -> None:
        running = self.start("/dev/full")
        self.exchange(running)
        self.exchange(running)
        self.assertEqual(running.end(signal.SIGTERM), (1, ""))
        errors = running.errors().splitlines()
        self.assertEqual(len(errors), 1, errors)
        self.assertTrue(errors[0].startswith("labtap: "), errors)

    def test_short_write_keeps_every_byte(self) -> None:
        write = os.write
        trace = Trace(self.trace)
        with mock.patch("os.write", lambda fd, data: write(fd, data[:7])):
            trace.record("data", conn=0, bytes="x" * 100)
            trace.stop()
        trace.close()
        first, last = records(self.trace)
        self.assertEqual((first["bytes"], last["kind"]), ("x" * 100, "stop"))

    def test_trace_mode_is_0600(self) -> None:
        old = self.directory / "old.jsonl"
        old.write_text("an earlier recording\n")
        old.chmod(0o644)
        kept = self.directory / "kept.jsonl"
        os.link(old, kept)
        # The second makes the missing parent folder.
        masks = (
            (old, 0o022),
            (self.trace, 0o022),
            (self.trace, 0o277),
            (self.trace, 0),
        )
        for path, mask in masks:
            with self.subTest(path=path.name, mask=oct(mask)):
                before = os.umask(mask)
                try:
                    Trace(path).close()
                finally:
                    os.umask(before)
                self.assertEqual(path.stat().st_mode & 0o777, 0o600)
        # The old file was removed, not rewritten.
        self.assertEqual(kept.read_text(), "an earlier recording\n")


if __name__ == "__main__":
    unittest.main()
