"""Copies raw bytes between each client and the agent: phase 1 D1-D3, claim rows C1-C3.

Nothing here reads HTTP. Each segment is recorded, then passed on, before the next is read.
The sockets are used directly: an `asyncio` stream drops what it has received when a write
fails, and that would lose the reply of an agent that refused an upload and closed.
"""

import asyncio
import contextlib
import socket
import sys
from dataclasses import dataclass, field
from typing import Protocol

SEGMENT = 65536
BACKLOG = 100
# How long connections have to finish: at a stop, and once their client is gone.
CLOSE_S = 1.0
# How long after a failed accept, such as with too many open files, until the next.
RETRY_S = 1.0


class Source(Protocol):
    async def recv(self) -> bytes: ...
    def shutdown(self) -> None: ...


class Target(Protocol):
    async def send(self, data: bytes, /) -> None: ...
    def send_eof(self) -> None: ...
    def shutdown(self) -> None: ...


class Recorder(Protocol):
    def record(self, kind: str, /, **fields: object) -> None: ...


class Side:
    """The socket to the client or to the agent, as `copy` uses it."""

    def __init__(self, sock: socket.socket) -> None:
        self._sock = sock

    async def recv(self) -> bytes:
        return await asyncio.get_running_loop().sock_recv(self._sock, SEGMENT)

    async def send(self, data: bytes) -> None:
        await asyncio.get_running_loop().sock_sendall(self._sock, data)

    def send_eof(self) -> None:
        self._sock.shutdown(socket.SHUT_WR)

    def shutdown(self) -> None:
        """Ends both ways, and wakes whatever waits on the socket."""
        with contextlib.suppress(OSError):
            self._sock.shutdown(socket.SHUT_RDWR)


@dataclass
class State:
    """What the two directions of one connection share."""

    # The sides a write failed on; True for one that was reset without having ended.
    lost: dict[str, bool] = field(default_factory=dict)
    over: bool = False  # a read failed, which ends both directions


def _lost(trace: Recorder, conn: int, side: str, error: OSError) -> None:
    reason = f"{type(error).__name__}: {error}"
    trace.record("lost", conn=conn, **{"from": side}, error=reason)


async def copy(
    source: Source,
    target: Target,
    trace: Recorder,
    conn: int,
    name: str,
    state: State,
) -> None:
    """One direction: from the side `name`, read through `source`, to the other's `target`.

    An end is passed on, and the other direction goes on. A failed write names the side
    written to and ends this direction only: what that side had sent is still read and
    forwarded by the other one, and its end is recorded if it had one before the reset.
    But nobody waits for the rest once the client is gone, so the other direction then
    has `CLOSE_S` to finish. A failed read names the side read and ends both.
    """
    other = "agent" if name == "client" else "client"

    def drop() -> None:
        state.over = True
        source.shutdown()
        target.shutdown()

    while True:
        try:
            segment = await source.recv()
        except OSError as error:
            if not state.over and name not in state.lost:
                _lost(trace, conn, name, error)
            drop()
            return
        if state.over:
            return  # what is seen now is this tap closing, not what a side did
        try:
            if not segment:
                # What reads as the end of a side that only reset is no end of its own.
                if not state.lost.get(name):
                    trace.record("end", conn=conn, **{"from": name})
                target.send_eof()
                return
            data = segment.decode("latin-1")
            trace.record("data", conn=conn, **{"from": name}, bytes=data)
            await target.send(segment)
        except OSError as error:
            if not state.over:
                # A write gets `EPIPE` in place of this once the other end has arrived.
                state.lost[other] = isinstance(error, ConnectionResetError)
                _lost(trace, conn, other, error)
                if other == "client":
                    asyncio.get_running_loop().call_later(CLOSE_S, drop)
            return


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
        self._sockets: set[socket.socket] = set()
        self._accepting: asyncio.Task[None] | None = None

    async def start(self) -> None:
        """Listens; an `OSError` means the port cannot be listened on."""
        self._listener.setblocking(False)
        self._listener.listen(BACKLOG)
        self._accepting = asyncio.get_running_loop().create_task(self._accept())

    async def _accept(self) -> None:
        loop = asyncio.get_running_loop()
        said = False  # one line for each run of failures
        while True:
            try:
                client, _ = await loop.sock_accept(self._listener)
            except OSError as error:
                if not said:
                    print(
                        f"labtap: cannot accept a connection: {error.strerror};"
                        " still trying",
                        file=sys.stderr,
                        flush=True,
                    )
                said = True
                await asyncio.sleep(RETRY_S)
                continue
            said = False
            conn = self._conns
            self._conns += 1
            self._trace.record("open", conn=conn)
            self._sockets.add(client)
            task = loop.create_task(self._join(conn, client))
            self._tasks.add(task)
            task.add_done_callback(self._tasks.discard)

    async def _join(self, conn: int, client: socket.socket) -> None:
        opened = [client]
        try:
            try:
                agent = socket.socket()
                opened.append(agent)
                self._sockets.add(agent)
                for sock in opened:
                    sock.setblocking(False)
                    # A segment goes out at once, however small.
                    sock.setsockopt(socket.IPPROTO_TCP, socket.TCP_NODELAY, 1)
                await asyncio.get_running_loop().sock_connect(agent, self._upstream)
            except OSError as error:
                reason = f"{type(error).__name__}: {error}"
                self._trace.record("unreachable", conn=conn, error=reason)
                # An end first: closing with a request unread would only reset.
                with contextlib.suppress(OSError):
                    client.shutdown(socket.SHUT_WR)
                return
            state = State()
            near, far, trace = Side(client), Side(agent), self._trace
            await asyncio.gather(
                copy(near, far, trace, conn, "client", state),
                copy(far, near, trace, conn, "agent", state),
            )
        finally:
            for sock in opened:
                sock.close()
                self._sockets.discard(sock)

    async def close(self) -> None:
        """Stops accepting and drops every connection, without waiting for a peer."""
        if self._accepting is not None:
            self._accepting.cancel()
            await asyncio.gather(self._accepting, return_exceptions=True)
        self._listener.close()
        for sock in self._sockets:
            Side(sock).shutdown()
        if self._tasks:
            _, late = await asyncio.wait(self._tasks, timeout=CLOSE_S)
            for task in late:
                task.cancel()
            await asyncio.gather(*late, return_exceptions=True)
