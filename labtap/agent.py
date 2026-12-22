"""The reference agent as a child of `labtap --agent`: phase 1 D4, claim row C6."""

import asyncio
import os
import re
import sys
from pathlib import Path
from typing import Any

from labtap.trace import create

ROOT = Path(__file__).resolve().parents[1]
# The longest the tap waits for the ready line.
READY_S = 30.0
# How long the agent has to end after SIGTERM; its own graceful shutdown takes up to 5 s.
STOP_S = 10.0
# How long a signal that stopped the agent may take to reach the tap as well.
SIGNAL_S = 1.0


class AgentError(Exception):
    """The agent failed; the text is the rest of one `labtap:` line."""


async def first(*waits: Any, timeout: float | None = None) -> None:
    """Returns when one of the awaitables is done, or after `timeout`; cancels the rest."""
    tasks = [asyncio.ensure_future(wait) for wait in waits]
    await asyncio.wait(tasks, timeout=timeout, return_when=asyncio.FIRST_COMPLETED)
    for task in tasks:
        task.cancel()


class Agent:
    """`python -m labagent`, in the tap's process group, so that Ctrl-C reaches both."""

    def __init__(self, process: asyncio.subprocess.Process, log: Path) -> None:
        self._process = process
        self._log = log
        self._drain: asyncio.Task[None] | None = None

    @classmethod
    async def spawn(cls, public_url: str, trace_path: Path) -> "Agent":
        """Starts it; its stderr goes to `<trace>.agent.log`."""
        log = trace_path.with_name(f"{trace_path.name}.agent.log")
        try:
            descriptor = create(log)
        except OSError as error:
            reason = error.strerror or error
            raise AgentError(f"cannot open the agent's log {log}: {reason}") from error
        try:
            process = await asyncio.create_subprocess_exec(
                sys.executable,
                "-m",
                "labagent",
                "--port",
                "0",
                "--public-url",
                public_url,
                cwd=ROOT,
                stdout=asyncio.subprocess.PIPE,
                stderr=descriptor,
            )
        finally:
            os.close(descriptor)
        return cls(process, log)

    async def ready(self, stop: asyncio.Event) -> int | None:
        """The agent's port; None if the tap is to stop before the agent is ready."""
        assert self._process.stdout is not None
        line = asyncio.ensure_future(self._process.stdout.readline())
        await first(line, stop.wait(), timeout=READY_S)
        if stop.is_set():
            return None
        if not line.done():
            raise AgentError(
                f"the agent was not ready in {READY_S:.0f} s; see {self._log}"
            )
        found = re.fullmatch(rb"ready http://127\.0\.0\.1:([0-9]+)\n", line.result())
        if found:
            self._drain = asyncio.create_task(self._discard())
            return int(found[1])
        if line.result():
            raise AgentError(f"the agent printed no ready line; see {self._log}")
        await self.ended(stop)  # its stdout closed: it is exiting
        return None

    async def _discard(self) -> None:
        """Reads what else it prints, so that it never blocks on a full pipe."""
        assert self._process.stdout is not None
        while await self._process.stdout.read(65536):
            pass

    async def ended(self, stop: asyncio.Event) -> None:
        """Returns when the tap is to stop; raises if the agent failed.

        An agent that exits 0 was signalled, and stops the tap. Any other exit is a
        failure, unless the signal that caused it reaches the tap too.
        """
        await first(stop.wait(), self._process.wait())
        if stop.is_set() or (code := await self._process.wait()) == 0:
            return
        await first(stop.wait(), timeout=SIGNAL_S)
        if not stop.is_set():
            raise AgentError(f"the agent exited with {code}; see {self._log}")

    async def stop(self) -> None:
        """Ends it and reaps it; kills it if SIGTERM is not enough."""
        if self._process.returncode is None:
            self._process.terminate()
            await first(self._process.wait(), timeout=STOP_S)
            if self._process.returncode is None:
                self._process.kill()
                await self._process.wait()
        if self._drain is not None:
            self._drain.cancel()
