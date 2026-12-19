"""C7: G5's listener sampling."""

import os
import socket
import tempfile
import unittest
from pathlib import Path

from tools.listeners import Listener, Sampler

HEADER = "  sl  local_address rem_address   st tx rx tr tm retr uid timeout inode\n"
ROOT_PID = 100


def table(rows: list[tuple[str, int, str]]) -> str:
    """A /proc/net/tcp of (hex local address:port, inode, state) rows."""
    return HEADER + "".join(
        f"   {number}: {local} 00000000:0000 {state} 00000000:00000000"
        f" 00:00000000 00000000  1000        0 {inode} 1 0\n"
        for number, (local, inode, state) in enumerate(rows)
    )


def fake_process(proc: Path, pid: int, parent: int, inode: int) -> None:
    (proc / str(pid) / "fd").mkdir(parents=True)
    (proc / str(pid) / "stat").write_text(f"{pid} (a ) name) S {parent} 0 0\n")
    (proc / str(pid) / "fd" / "3").symlink_to(f"socket:[{inode}]")


class ListenerTest(unittest.TestCase):
    def test_wildcard_listener_fails(self) -> None:
        # A made-up /proc: the gate runs this test, and nothing may listen on 0.0.0.0.
        with tempfile.TemporaryDirectory() as directory:
            proc = Path(directory)
            fake_process(proc, ROOT_PID, 1, 11)
            fake_process(proc, 101, ROOT_PID, 12)
            fake_process(proc, 102, 101, 13)
            fake_process(proc, 200, 1, 14)  # not in the tree
            (proc / "net").mkdir()
            (proc / "net" / "tcp").write_text(
                table(
                    [
                        ("0100007F:0050", 11, "0A"),
                        ("00000000:1F90", 13, "0A"),
                        ("00000000:1F91", 14, "0A"),
                        ("00000000:1F92", 12, "01"),  # connected, not listening
                    ]
                )
            )
            (proc / "net" / "tcp6").write_text(
                table([("00000000000000000000000000000000:1F93", 12, "0A")])
            )
            sampler = Sampler(ROOT_PID, proc)
            sampler.sample()
            self.assertEqual(
                sampler.problems(),
                [
                    "not a loopback listener: 0.0.0.0 port 8080",
                    "not a loopback listener: :: port 8083",
                ],
            )

    def test_loopback_listener_passes(self) -> None:
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as server:
            server.bind(("127.0.0.1", 0))
            server.listen()
            sampler = Sampler(os.getpid())
            sampler.sample()
            self.assertIn(Listener("127.0.0.1", server.getsockname()[1]), sampler.seen)
            self.assertEqual(sampler.problems(), [])


if __name__ == "__main__":
    unittest.main()
