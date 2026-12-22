"""Runs `python -m labagent` for the tests, and waits on events only: never for a time."""

import json
import os
import selectors
import signal
import subprocess
import sys
import tempfile
import time
import urllib.request
import uuid
from pathlib import Path
from typing import IO, Any

ROOT = Path(__file__).resolve().parents[1]
# The longest any one wait may take before the test fails.
LIMIT_S = 30.0


class Launcher:
    """One running reference agent. `stop` is safe to call more than once."""

    def __init__(self, *args: str, env: dict[str, str] | None = None) -> None:
        # A file, so that a chatty agent never blocks on a pipe nobody reads.
        self.log: IO[str] = tempfile.TemporaryFile("w+")  # noqa: SIM115 (closed by stop)
        self.process = subprocess.Popen(
            [sys.executable, "-m", "labagent", *(args or ("--port", "0"))],
            cwd=ROOT,
            env=env,
            stdout=subprocess.PIPE,
            stderr=self.log,
            bufsize=0,
        )
        try:
            self.ready_line = self._read_line()
            self.url = self.ready_line.removeprefix("ready ")
            self.port = int(self.url.rsplit(":", 1)[1])
        except BaseException:
            self.stop()
            raise

    def _read_line(self) -> str:
        assert self.process.stdout is not None
        deadline = time.monotonic() + LIMIT_S
        line = b""
        with selectors.DefaultSelector() as selector:
            selector.register(self.process.stdout, selectors.EVENT_READ)
            while not line.endswith(b"\n"):
                left = deadline - time.monotonic()
                if left <= 0 or not selector.select(left):
                    raise AssertionError(
                        f"no ready line in {LIMIT_S}s:\n{self.errors()}"
                    )
                chunk = os.read(self.process.stdout.fileno(), 1)
                if not chunk:
                    raise AssertionError(f"the launcher exited:\n{self.errors()}")
                line += chunk
        return line.decode().rstrip("\n")

    def errors(self) -> str:
        self.log.seek(0)
        return self.log.read()

    def card(self) -> Any:
        url = f"{self.url}/.well-known/agent-card.json"
        with urllib.request.urlopen(url, timeout=LIMIT_S) as reply:
            return json.load(reply)

    def end(self, signum: signal.Signals) -> tuple[int, str]:
        """Sends `signum`, waits for the exit, returns its code and the rest of stdout."""
        assert self.process.stdout is not None
        self.process.send_signal(signum)
        code = self.process.wait(timeout=LIMIT_S)
        return code, self.process.stdout.read().decode()

    def stop(self) -> None:
        if self.process.poll() is None:
            self.process.kill()
            self.process.wait(timeout=LIMIT_S)
        if self.process.stdout is not None:
            self.process.stdout.close()
        self.log.close()


def call(url: str, method: str, params: dict[str, Any]) -> Any:
    """One JSON-RPC call at version 1.0; returns the whole reply."""
    request = {
        "jsonrpc": "2.0",
        "id": str(uuid.uuid4()),
        "method": method,
        "params": params,
    }
    post = urllib.request.Request(
        url,
        data=json.dumps(request).encode(),
        headers={"Content-Type": "application/json", "A2A-Version": "1.0"},
    )
    with urllib.request.urlopen(post, timeout=LIMIT_S) as reply:
        return json.load(reply)


def send_message(url: str, message_id: str, **fields: Any) -> Any:
    """One blocking `SendMessage`; `fields`, such as `taskId`, join the message."""
    message = {
        "messageId": message_id,
        "role": "ROLE_USER",
        "parts": [{"text": "hello"}],
        **fields,
    }
    return call(url, "SendMessage", {"message": message})
