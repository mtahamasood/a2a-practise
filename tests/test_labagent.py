"""C2-C4: the reference-agent launcher's bind address, card, ready line and signals."""

import contextlib
import io
import os
import signal
import socket
import subprocess
import sys
import unittest
from pathlib import Path

import uvicorn
from starlette.applications import Starlette

from labagent.__main__ import Server
from tests.launcher import LIMIT_S, ROOT, Launcher, call
from tests.repo import git

LISTEN = "0A"


def listening_addresses(pid: int) -> list[tuple[str, int]]:
    """(hex local address, port) of every TCP socket `pid` listens on, IPv4 and IPv6."""
    inodes = set()
    for descriptor in Path(f"/proc/{pid}/fd").iterdir():
        target = os.readlink(descriptor)
        if target.startswith("socket:["):
            inodes.add(target.removeprefix("socket:[").removesuffix("]"))
    found = []
    for table in ("/proc/net/tcp", "/proc/net/tcp6"):
        for row in Path(table).read_text().splitlines()[1:]:
            fields = row.split()
            if fields[3] == LISTEN and fields[9] in inodes:
                address, port = fields[1].split(":")
                found.append((address, int(port, 16)))
    return found


def non_loopback_address() -> str | None:
    """The IPv4 address this machine would send from. Nothing is sent to find it."""
    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as probe:
        try:
            probe.connect(("192.0.2.1", 9))  # TEST-NET-1, RFC 5737
        except OSError:
            return None
        address: str = probe.getsockname()[0]
    return None if address.startswith("127.") else address


class LauncherTest(unittest.TestCase):
    def launch(self, *args: str) -> Launcher:
        launcher = Launcher(*args)
        self.addCleanup(launcher.stop)
        return launcher


class BindTest(LauncherTest):
    def test_socket_local_address_is_loopback(self) -> None:
        launcher = self.launch()
        # /proc prints 127.0.0.1 in the machine's byte order.
        loopback = "0100007F"
        self.assertEqual(
            listening_addresses(launcher.process.pid), [(loopback, launcher.port)]
        )

    def test_non_loopback_address_refused(self) -> None:
        address = non_loopback_address()
        if address is None:
            self.skipTest("this machine has no non-loopback IPv4 address")
        launcher = self.launch()
        with self.assertRaises(ConnectionRefusedError):
            socket.create_connection((address, launcher.port), timeout=LIMIT_S).close()


class CardTest(LauncherTest):
    def test_interface_url_is_public_url(self) -> None:
        public = "http://127.0.0.1:1/through-a-tap"
        card = self.launch("--port", "0", "--public-url", public).card()
        self.assertEqual(
            card["supportedInterfaces"],
            [{"url": public, "protocolBinding": "JSONRPC", "protocolVersion": "1.0"}],
        )

    def test_default_url_is_bound_address(self) -> None:
        launcher = self.launch()
        self.assertEqual(
            launcher.card()["supportedInterfaces"],
            [
                {
                    "url": launcher.url,
                    "protocolBinding": "JSONRPC",
                    "protocolVersion": "1.0",
                }
            ],
        )

    def test_modes_and_capabilities(self) -> None:
        card = self.launch().card()
        self.assertIn("a2a-practise", card["name"])
        self.assertEqual(card["defaultInputModes"], ["text/plain"])
        self.assertEqual(card["defaultOutputModes"], ["text/plain"])
        self.assertIs(card["capabilities"]["streaming"], True)
        self.assertIs(card["capabilities"]["pushNotifications"], False)


class OneTick(Server):
    """Stops at its first tick, so `run` returns once it has started."""

    async def on_tick(self, counter: int) -> bool:
        return True


class ConnectOnReady(io.StringIO):
    """A stdout that connects to the listener when the ready line arrives."""

    def __init__(self, port: int) -> None:
        super().__init__()
        self.port = port
        self.connected: list[bool] = []

    def write(self, text: str) -> int:
        if text.startswith("ready "):
            try:
                # A socket that is bound but not listening refuses at once.
                socket.create_connection(
                    ("127.0.0.1", self.port), timeout=LIMIT_S
                ).close()
                self.connected.append(True)
            except ConnectionRefusedError:
                self.connected.append(False)
        return super().write(text)


class LifecycleTest(LauncherTest):
    def test_ready_line_waits_for_listen(self) -> None:
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as listener:
            listener.bind(("127.0.0.1", 0))
            stdout = ConnectOnReady(listener.getsockname()[1])
            server = OneTick(uvicorn.Config(Starlette(), log_config=None))
            with contextlib.redirect_stdout(stdout):
                server.run(sockets=[listener])
        self.assertEqual(stdout.connected, [True])

    def test_port_in_use_is_one_line(self) -> None:
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as other:
            other.bind(("127.0.0.1", 0))
            other.listen()
            port = str(other.getsockname()[1])
            done = subprocess.run(
                [sys.executable, "-m", "labagent", "--port", port],
                cwd=ROOT,
                check=False,
                capture_output=True,
                text=True,
                timeout=LIMIT_S,
            )
        self.assertNotEqual(done.returncode, 0)
        self.assertEqual(done.stdout, "")
        self.assertEqual(len(done.stderr.splitlines()), 1, done.stderr)
        self.assertIn(port, done.stderr)

    def test_vendor_stays_clean_without_env(self) -> None:
        # The gate sets these, which would hide a launcher that writes into vendor/.
        env = dict(os.environ)
        env.pop("PYTHONDONTWRITEBYTECODE", None)
        env.pop("PYTHONPYCACHEPREFIX", None)
        launcher = Launcher(env=env)
        self.addCleanup(launcher.stop)
        launcher.card()
        status = git(ROOT / "vendor" / "tck", "status", "--porcelain", "--ignored")
        self.assertEqual(status, "")

    def test_ready_line_after_accept(self) -> None:
        launcher = self.launch()
        # No retry: the line promises that the socket accepts now.
        socket.create_connection(("127.0.0.1", launcher.port), timeout=LIMIT_S).close()
        self.assertEqual(launcher.ready_line, f"ready http://127.0.0.1:{launcher.port}")
        self.assertNotEqual(launcher.port, 0)
        launcher.card()
        # Logs, the access log included, belong on stderr.
        _, rest = launcher.end(signal.SIGTERM)
        self.assertEqual(rest, "")

    def assert_exits_zero(self, signum: signal.Signals) -> None:
        launcher = self.launch()
        launcher.card()
        code, _ = launcher.end(signum)
        self.assertEqual(code, 0, launcher.errors())

    def test_sigterm_exits_zero(self) -> None:
        self.assert_exits_zero(signal.SIGTERM)

    def test_sigint_exits_zero(self) -> None:
        self.assert_exits_zero(signal.SIGINT)

    def test_signals_exit_zero_with_a_working_task(self) -> None:
        """C2: a `lab-work` task that is still open does not hold the agent."""
        message = {
            "messageId": "lab-work-1",
            "role": "ROLE_USER",
            "parts": [{"text": "hello"}],
        }
        params = {"message": message, "configuration": {"returnImmediately": True}}
        for signum in (signal.SIGINT, signal.SIGTERM):
            with self.subTest(signum.name):
                launcher = self.launch()
                task = call(launcher.url, "SendMessage", params)["result"]["task"]
                self.assertEqual(task["status"]["state"], "TASK_STATE_WORKING")
                code, _ = launcher.end(signum)
                self.assertEqual(code, 0, launcher.errors())


if __name__ == "__main__":
    unittest.main()
