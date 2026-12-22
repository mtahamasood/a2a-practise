"""`labtap --agent` with the real reference agent: phase 1 D4 and D5, claim rows C6 and C8.

Each tap gets its own process group, which its agent stays in, so "no agent is left" means
that the group is empty. The agent is found through the tap, never by its name.
"""

import contextlib
import json
import os
import signal
import socket
import subprocess
import sys
import tempfile
import time
import unittest
import urllib.request
from collections.abc import Callable
from pathlib import Path

from labtap.frames import frames, read_trace
from tests.launcher import LIMIT_S, ROOT, Launcher


def members(group: int) -> dict[int, int]:
    """{pid: parent} of the live processes in the process group."""
    found = {}
    for entry in Path("/proc").iterdir():
        if not entry.name.isdigit():
            continue
        try:
            # The fields after the command: state, parent, process group.
            fields = (entry / "stat").read_text().rsplit(")", 1)[1].split()
        except OSError:
            continue  # gone since the listing
        if int(fields[2]) == group and fields[0] != "Z":
            found[int(entry.name)] = int(fields[1])
    return found


def wait_until(happened: Callable[[], bool]) -> None:
    """Looks again and again for an event that has nothing to block on."""
    deadline = time.monotonic() + LIMIT_S
    while not happened():
        if time.monotonic() > deadline:
            raise AssertionError(f"nothing happened in {LIMIT_S}s")
        os.sched_yield()


def signalled(pid: int, signum: signal.Signals) -> bool:
    """The signal waits for the process, or the process has already ended."""
    try:
        status = Path(f"/proc/{pid}/status").read_text()
    except (FileNotFoundError, ProcessLookupError):
        return True
    masks = [line.split()[1] for line in status.splitlines() if "Pnd:" in line]
    return any(int(mask, 16) & (1 << (signum - 1)) for mask in masks)


class Tap(Launcher):
    """One `python -m labtap --agent`; the launcher's waits and ends."""

    def __init__(self, trace: Path, port: int = 0) -> None:
        self.trace = trace
        self.log = tempfile.TemporaryFile("w+")  # noqa: SIM115 (closed by stop)
        args = ["--port", str(port), "--trace", str(trace), "--agent"]
        self.process = subprocess.Popen(
            [sys.executable, "-m", "labtap", *args],
            cwd=ROOT,
            stdout=subprocess.PIPE,
            stderr=self.log,
            bufsize=0,
            start_new_session=True,
        )

    def ready(self) -> str:
        """Waits for the ready line; returns the tap's URL."""
        self.ready_line = self._read_line()
        return self.ready_line.removeprefix("ready ")

    def agent(self) -> int:
        """Waits until the tap's child runs the agent's program; returns its pid."""
        found: list[int] = []

        def started() -> bool:
            self.assert_running()
            for pid, parent in members(self.process.pid).items():
                if parent != self.process.pid:
                    continue
                # Until it has replaced the tap's program, stopping it stops the tap.
                with contextlib.suppress(OSError):
                    if b"labagent" in Path(f"/proc/{pid}/cmdline").read_bytes():
                        found.append(pid)
            return bool(found)

        wait_until(started)
        return found[0]

    def assert_running(self) -> None:
        if self.process.poll() is not None:
            raise AssertionError(f"the tap exited:\n{self.errors()}")

    def result(self) -> tuple[int, str]:
        """Waits for the exit; returns the code and what was left on stdout."""
        assert self.process.stdout is not None
        code = self.process.wait(timeout=LIMIT_S)
        return code, self.process.stdout.read().decode()

    def stop(self) -> None:
        with contextlib.suppress(ProcessLookupError):
            os.killpg(self.process.pid, signal.SIGKILL)  # this test's own group
        super().stop()


class Bed(unittest.TestCase):
    def setUp(self) -> None:
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.directory = Path(directory.name)
        self.trace = self.directory / "runs" / "trace.jsonl"

    def start(self, trace: Path | None = None, port: int = 0) -> Tap:
        running = Tap(trace or self.trace, port)
        self.addCleanup(running.stop)
        return running


class AgentModeTest(Bed):
    def upstream(self) -> str:
        first: dict[str, str] = json.loads(self.trace.read_text().splitlines()[0])
        return first["to"]

    def assert_one_line(self, running: Tap) -> None:
        lines = running.errors().splitlines()
        self.assertEqual(len(lines), 1, lines)
        self.assertTrue(lines[0].startswith("labtap: "), lines)

    def wait_for_give_up(self, running: Tap, agent: int) -> None:
        wait_until(
            lambda: (
                running.process.poll() is not None or signalled(agent, signal.SIGTERM)
            )
        )

    def assert_no_agent(self, running: Tap) -> None:
        self.assertEqual(members(running.process.pid), {})

    def test_card_names_the_tap(self) -> None:
        running = self.start()
        url = running.ready()
        card_url = f"{url}/.well-known/agent-card.json"
        with urllib.request.urlopen(card_url, timeout=LIMIT_S) as reply:
            card = json.load(reply)
        self.assertEqual([i["url"] for i in card["supportedInterfaces"]], [url])
        self.assertRegex(self.upstream(), r"^http://127\.0\.0\.1:[0-9]+$")
        self.assertNotEqual(self.upstream(), url)
        log = self.trace.with_name("trace.jsonl.agent.log")
        self.assertEqual(log.stat().st_mode & 0o777, 0o600)

    def test_agent_stops_with_the_tap(self) -> None:
        def to_tap(signum: signal.Signals) -> Callable[[Tap, int], None]:
            return lambda running, agent: running.process.send_signal(signum)

        ways: dict[str, Callable[[Tap, int], None]] = {
            "SIGTERM to the tap": to_tap(signal.SIGTERM),
            "SIGINT to the tap": to_tap(signal.SIGINT),
            "Ctrl-C, which reaches both": lambda running, agent: os.killpg(
                running.process.pid, signal.SIGINT
            ),
            "the agent alone, which then exits 0": lambda running, agent: os.kill(
                agent, signal.SIGTERM
            ),
        }
        for name, end in ways.items():
            with self.subTest(name):
                running = self.start()
                running.ready()
                agent = running.agent()
                self.assertEqual(
                    members(running.process.pid)[agent], running.process.pid
                )
                port = int(self.upstream().rsplit(":", 1)[1])
                end(running, agent)
                self.assertEqual(running.result(), (0, ""))
                self.assertEqual(running.errors(), "")
                self.assert_no_agent(running)
                with self.assertRaises(ConnectionRefusedError):
                    socket.create_connection(("127.0.0.1", port), LIMIT_S).close()
                last = json.loads(self.trace.read_text().splitlines()[-1])
                self.assertEqual(last["kind"], "stop")

    def test_signal_while_the_agent_starts_leaves_no_agent(self) -> None:
        self.trace.parent.mkdir()
        for signum in (signal.SIGTERM, signal.SIGINT):
            with self.subTest(signum.name):
                self.trace.write_text("an earlier recording\n")
                running = self.start()
                agent = running.agent()
                os.kill(agent, signal.SIGSTOP)  # so it cannot become ready
                running.process.send_signal(signum)
                # The tap has given up the wait once it asks the agent to end.
                self.wait_for_give_up(running, agent)
                with contextlib.suppress(ProcessLookupError):
                    os.kill(agent, signal.SIGCONT)
                self.assertEqual(running.result(), (0, ""))
                self.assertEqual(running.errors(), "")
                self.assert_no_agent(running)
                self.assertEqual(self.trace.read_text(), "an earlier recording\n")

    def test_failed_agent_exits_one(self) -> None:
        for when in ("before it is ready", "after it is ready"):
            with self.subTest(when):
                running = self.start()
                if when == "after it is ready":
                    running.ready()
                os.kill(running.agent(), signal.SIGKILL)
                self.assertEqual(running.result(), (1, ""))
                self.assert_one_line(running)
                self.assert_no_agent(running)

    def test_trace_that_cannot_be_opened_leaves_no_agent(self) -> None:
        running = self.start(self.directory)  # a directory
        self.assertEqual(running.result(), (1, ""))
        self.assert_one_line(running)
        self.assert_no_agent(running)

    @unittest.skipIf(os.access("/dev", os.W_OK), "a log could be made in /dev")
    def test_unwritable_agent_log_is_named(self) -> None:
        running = self.start(Path("/dev/null"))
        self.assertEqual(running.result(), (1, ""))
        self.assert_one_line(running)
        self.assertIn("log /dev/null.agent.log: ", running.errors())
        self.assert_no_agent(running)

    def test_busy_listen_port_leaves_no_agent(self) -> None:
        with socket.socket() as other:
            other.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
            other.bind(("127.0.0.1", 0))  # not listening yet, so the tap can bind too
            running = self.start(port=other.getsockname()[1])
            running.agent()
            other.listen()
            self.assertEqual(running.result(), (1, ""))
        self.assert_one_line(running)
        self.assert_no_agent(running)


def request(line: str, *headers: str, body: bytes = b"") -> bytes:
    """One request on a connection of its own, which the agent ends."""
    lines = [line, "Host: 127.0.0.1", "Connection: close", *headers]
    lines.append(f"Content-Length: {len(body)}")
    return "\r\n".join([*lines, "", ""]).encode() + body


def call(method: str, message_id: str, *headers: str) -> bytes:
    message = {
        "messageId": message_id,
        "role": "ROLE_USER",
        "parts": [{"text": "hello"}],
    }
    params = {"message": message}
    body = {"jsonrpc": "2.0", "id": 1, "method": method, "params": params}
    headers = ("Content-Type: application/json", *headers)
    return request("POST / HTTP/1.1", *headers, body=json.dumps(body).encode())


# The lesson's three calls, then a stream.
CALLS = (
    request("GET /.well-known/agent-card.json HTTP/1.1"),
    call("SendMessage", "tck-complete-task-1"),
    call("SendMessage", "tck-complete-task-1", "A2A-Version: 1.0"),
    call("SendStreamingMessage", "tck-stream-001-1", "A2A-Version: 1.0"),
)
LABELS = [
    "card request",
    "card reply HTTP 200",
    "SendMessage request no A2A-Version",
    "SendMessage reply error -32009",
    "SendMessage request A2A-Version=1.0",
    "SendMessage reply task TASK_STATE_COMPLETED",
    # What the executor does for `tck-stream-001`, in its order.
    "SendStreamingMessage request A2A-Version=1.0",
    "SendStreamingMessage stream start",
    "SendStreamingMessage event task TASK_STATE_SUBMITTED",
    "SendStreamingMessage event statusUpdate TASK_STATE_WORKING",
    "SendStreamingMessage event artifactUpdate",
    "SendStreamingMessage event statusUpdate TASK_STATE_COMPLETED",
    "SendStreamingMessage stream end",
]


class RecordingTest(Bed):
    def record(self) -> list[str]:
        """The labels of one recording of `CALLS`; its bytes are what this client saw."""
        running = self.start()
        port = int(running.ready().rsplit(":", 1)[1])
        seen = []
        for sent in CALLS:
            with socket.create_connection(("127.0.0.1", port), LIMIT_S) as client:
                client.sendall(sent)
                received = b""
                while segment := client.recv(65536):
                    received += segment
            seen.append({"client": sent, "agent": received})
        self.assertEqual(running.end(signal.SIGTERM), (0, ""))
        trace = read_trace(self.trace)
        for conn, sides in enumerate(seen):
            for side, data in sides.items():
                segments = [
                    record.data
                    for record in trace.records
                    if (record.kind, record.conn, record.side) == ("data", conn, side)
                ]
                self.assertEqual(b"".join(segments), data)
        return [frame.label for frame in frames(trace)]

    def test_labels_of_the_lesson_calls_and_a_stream(self) -> None:
        self.assertEqual(self.record(), LABELS)

    def test_second_recording_has_the_same_labels(self) -> None:
        self.assertEqual(self.record(), self.record())


if __name__ == "__main__":
    unittest.main()
