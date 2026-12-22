"""`python -m labagent --port <p> [--public-url <u>]`: the reference agent, on 127.0.0.1 only."""

import argparse
import importlib.util
import signal
import socket
import sys
from pathlib import Path
from types import FrameType

import uvicorn
from a2a.server.agent_execution.agent_executor import AgentExecutor
from a2a.server.request_handlers import DefaultRequestHandler
from a2a.server.routes import create_agent_card_routes, create_jsonrpc_routes
from a2a.server.tasks.inmemory_task_store import InMemoryTaskStore
from a2a.types import AgentCapabilities, AgentCard, AgentInterface, AgentSkill
from starlette.applications import Starlette

from labagent.executor import LabExecutor

HOST = "127.0.0.1"
EXECUTOR = (
    Path(__file__).resolve().parents[1] / "vendor/tck/sut/a2a-python/sut_agent.py"
)


def load_executor() -> AgentExecutor:
    """`TckAgentExecutor`, loaded by file path and unchanged."""
    spec = importlib.util.spec_from_file_location("tck_sut_agent", EXECUTOR)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    # Nothing is written inside vendor/, not even a __pycache__.
    written, sys.dont_write_bytecode = sys.dont_write_bytecode, True
    try:
        spec.loader.exec_module(module)
    finally:
        sys.dont_write_bytecode = written
    executor: AgentExecutor = module.TckAgentExecutor()
    return executor


def build_card(url: str) -> AgentCard:
    return AgentCard(
        name="a2a-practise reference agent",
        description="The A2A TCK's deterministic executor, served for the lab's lessons.",
        version="0.0.0",
        supported_interfaces=[
            AgentInterface(url=url, protocol_binding="JSONRPC", protocol_version="1.0")
        ],
        capabilities=AgentCapabilities(streaming=True, push_notifications=False),
        default_input_modes=["text/plain"],
        default_output_modes=["text/plain"],
        skills=[
            AgentSkill(
                id="tck",
                name="TCK behaviours",
                description="The prefix of the messageId chooses what the agent does.",
                tags=["tck"],
            )
        ],
    )


def build_app(card: AgentCard) -> Starlette:
    handler = DefaultRequestHandler(
        agent_executor=LabExecutor(load_executor()),
        task_store=InMemoryTaskStore(),
        agent_card=card,
        validate_input_modes=True,
    )
    return Starlette(
        routes=[
            *create_jsonrpc_routes(request_handler=handler, rpc_url="/"),
            *create_agent_card_routes(agent_card=card),
        ]
    )


class Server(uvicorn.Server):
    """uvicorn, printing the ready line, and exiting 0 on SIGINT and SIGTERM."""

    async def startup(self, sockets: list[socket.socket] | None = None) -> None:
        await super().startup(sockets=sockets)
        if self.started and sockets:
            print(f"ready http://{HOST}:{sockets[0].getsockname()[1]}", flush=True)

    def handle_exit(self, sig: int, frame: FrameType | None) -> None:
        # uvicorn's own version records the signal and raises it again after shutdown.
        if self.should_exit and sig == signal.SIGINT:
            self.force_exit = True
        self.should_exit = True


def main() -> None:
    parser = argparse.ArgumentParser(prog="python -m labagent", description=__doc__)
    parser.add_argument("--port", type=int, required=True, help="0 picks a free port")
    parser.add_argument(
        "--public-url", help="the URL on the card (default: the bound address)"
    )
    args = parser.parse_args()

    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as listener:
        listener.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        try:
            listener.bind((HOST, args.port))
        except OSError as error:
            sys.exit(f"labagent: cannot listen on {HOST}:{args.port}: {error.strerror}")
        url = args.public_url or f"http://{HOST}:{listener.getsockname()[1]}"
        # log_config=None: logs go to the root logger on stderr, so stdout has the ready line only.
        config = uvicorn.Config(
            build_app(build_card(url)), log_config=None, timeout_graceful_shutdown=5
        )
        Server(config).run(sockets=[listener])


if __name__ == "__main__":
    main()
