"""`python -m labtap`: start and stop, phase 1 D4, claim rows C4-C6."""

import argparse
import asyncio
import datetime
import re
import signal
import socket
import sys
from pathlib import Path
from typing import TextIO

from labtap.agent import Agent, AgentError
from labtap.relay import Relay
from labtap.trace import Trace

HOST = "127.0.0.1"


def bind(port: int) -> socket.socket:
    """A socket bound to 127.0.0.1 and not yet listening."""
    listener = socket.socket()
    try:
        # A stopped tap's port can be used again at once.
        listener.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        listener.bind((HOST, port))
    except BaseException:
        listener.close()
        raise
    return listener


def port_number(text: str) -> int:
    port = int(text)
    if not 0 <= port <= 65535:
        raise ValueError(text)
    return port


def upstream_port(url: str) -> int:
    """The port of an `http://127.0.0.1:<port>` URL; nothing else is relayed to."""
    found = re.fullmatch(r"http://127\.0\.0\.1:([0-9]{1,5})/?", url)
    if not found or not 0 < int(found[1]) <= 65535:
        raise argparse.ArgumentTypeError(f"must be http://{HOST}:<port>, not {url}")
    return int(found[1])


def refuse(what: str, error: OSError) -> int:
    print(f"labtap: {what}: {error.strerror or error}", file=sys.stderr)
    return 1


async def tap(
    port: int, trace_path: Path, to: int | None, out: TextIO, stop: asyncio.Event
) -> int:
    """Runs one tap until `stop` is set, by a signal or the caller; returns the exit code.

    `to` is the port of a running agent; None starts the reference agent (`--agent`).
    """
    loop = asyncio.get_running_loop()
    for signum in (signal.SIGINT, signal.SIGTERM):
        loop.add_signal_handler(signum, stop.set)
    try:
        listener = bind(port)
    except OSError as error:
        return refuse(f"cannot bind {HOST}:{port}", error)
    with listener:
        bound = listener.getsockname()[1]
        if to == bound:  # every connection would open another, without end
            print(f"labtap: --to names the tap's own port, {bound}", file=sys.stderr)
            return 1
        url = f"http://{HOST}:{bound}"
        if to is not None:
            return await record(listener, url, trace_path, to, out, stop)
        try:
            agent = await Agent.spawn(url, trace_path)
        except AgentError as error:
            print(f"labtap: {error}", file=sys.stderr)
            return 1
        except OSError as error:
            return refuse(f"cannot start the agent for {trace_path}", error)
        try:
            to = await agent.ready(stop)
            if to is None:
                return 0  # stopped by a signal, with nothing recorded
            return await record(listener, url, trace_path, to, out, stop, agent)
        except AgentError as error:
            print(f"labtap: {error}", file=sys.stderr)
            return 1
        finally:
            await agent.stop()


async def record(
    listener: socket.socket,
    url: str,
    trace_path: Path,
    to: int,
    out: TextIO,
    stop: asyncio.Event,
    agent: Agent | None = None,
) -> int:
    """From the trace's first record to its `stop`."""
    try:
        trace = Trace(trace_path)
    except OSError as error:
        return refuse(f"cannot open the trace {trace_path}", error)
    try:
        trace.record(
            "start",
            format=1,
            time=datetime.datetime.now(datetime.UTC).isoformat(),
            listen=url,
            to=f"http://{HOST}:{to}",
        )
        relay = Relay(listener, (HOST, to), trace)
        try:
            await relay.start()
        except OSError as error:
            return refuse(f"cannot listen on {url}", error)
        out.write(f"ready {url}\n")
        out.flush()
        failure = None
        if agent is None:
            await stop.wait()
        else:
            try:
                await agent.ended(stop)
            except AgentError as error:
                failure = error  # reported once the trace and connections are closed
        trace.stop()
        await relay.close()
        if failure is not None:
            raise failure
    finally:
        trace.close()
    return 1 if trace.failed else 0


def main() -> None:
    parser = argparse.ArgumentParser(prog="python -m labtap")
    parser.add_argument("--port", type=port_number, required=True)
    parser.add_argument("--trace", type=Path, required=True)
    upstream = parser.add_mutually_exclusive_group(required=True)
    upstream.add_argument(
        "--agent", action="store_true", help="start the reference agent"
    )
    upstream.add_argument("--to", type=upstream_port)
    args = parser.parse_args()
    stop = asyncio.Event()
    code = asyncio.run(tap(args.port, args.trace, args.to, sys.stdout, stop))
    raise SystemExit(code)


if __name__ == "__main__":
    main()
