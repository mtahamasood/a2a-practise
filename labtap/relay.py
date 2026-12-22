"""Copies raw bytes between each client and the agent: phase 1 D1-D3, claim rows C1-C3.

Nothing here reads HTTP. Each segment is recorded, then passed on, before the next is read.
"""

import asyncio
import socket
from typing import Protocol

SEGMENT = 65536
# How long a stop waits for the connections to finish before it cancels them.
CLOSE_S = 1.0


class Reader(Protocol):
    async def read(self, n: int, /) -> bytes: ...


class Writer(Protocol):
    def write(self, data: bytes, /) -> None: ...
    async def drain(self) -> None: ...
    def write_eof(self) -> None: ...
    def close(self) -> None: ...


class Recorder(Protocol):
    def record(self, kind: str, /, **fields: object) -> None: ...


async def copy(
    reader: Reader,
    writer: Writer,
    back: Writer,
    trace: Recorder,
    conn: int,
    source: str,
    broken: asyncio.Event,
) -> None:
    """One direction: from `source`, read through `reader`, to the other side's `writer`.

    `back` writes to `source`. An end is passed on, and the other direction goes on. A failure
    breaks the whole connection: it is recorded once, naming the side whose read or write
    failed, and both sides are closed.
    """
    target = "agent" if source == "client" else "client"
    side = source
    try:
        while True:
            side = source
            segment = await reader.read(SEGMENT)
            if broken.is_set():
                return  # what is seen now is this tap closing, not what a side did
            if not segment:
                trace.record("end", conn=conn, **{"from": source})
                side = target
                writer.write_eof()
                return
            data = segment.decode("latin-1")
            trace.record("data", conn=conn, **{"from": source}, bytes=data)
            side = target
            writer.write(segment)
            await writer.drain()
    except OSError as error:
        if broken.is_set():
            return
        broken.set()
        reason = f"{type(error).__name__}: {error}"
        trace.record("lost", conn=conn, **{"from": side}, error=reason)
        writer.close()
        back.close()


class Relay:
    """Relays what arrives at a bound socket to `upstream`, and records it."""

    def __init__(
        self, listener: socket.socket, upstream: tuple[str, int], trace: Recorder
    ) -> None:
        self._listener = listener
        self._upstream = upstream
        self._trace = trace
        self._conns = 0
        self._tasks: set[asyncio.Task[None]] = set()
        self._writers: set[asyncio.StreamWriter] = set()
        self._server: asyncio.Server | None = None

    async def start(self) -> None:
        """Listens; an `OSError` means the port cannot be listened on."""
        self._server = await asyncio.start_server(self._accept, sock=self._listener)

    def _accept(
        self, reader: asyncio.StreamReader, writer: asyncio.StreamWriter
    ) -> None:
        conn = self._conns
        self._conns += 1
        self._trace.record("open", conn=conn)
        self._writers.add(writer)
        task = asyncio.get_running_loop().create_task(self._join(conn, reader, writer))
        self._tasks.add(task)
        task.add_done_callback(self._tasks.discard)

    async def _join(
        self,
        conn: int,
        client_reader: asyncio.StreamReader,
        client: asyncio.StreamWriter,
    ) -> None:
        opened = [client]
        try:
            try:
                agent_reader, agent = await asyncio.open_connection(*self._upstream)
            except OSError as error:
                reason = f"{type(error).__name__}: {error}"
                self._trace.record("unreachable", conn=conn, error=reason)
                return
            opened.append(agent)
            self._writers.add(agent)
            broken = asyncio.Event()
            trace = self._trace
            await asyncio.gather(
                copy(client_reader, agent, client, trace, conn, "client", broken),
                copy(agent_reader, client, agent, trace, conn, "agent", broken),
            )
        finally:
            for writer in opened:
                writer.close()
                self._writers.discard(writer)

    async def close(self) -> None:
        """Stops accepting and drops every connection, without waiting for a peer."""
        if self._server is not None:
            self._server.close()
        for writer in self._writers:
            writer.transport.abort()
        if self._tasks:
            _, late = await asyncio.wait(self._tasks, timeout=CLOSE_S)
            for task in late:
                task.cancel()
            await asyncio.gather(*late, return_exceptions=True)
