"""G5's listener sampling: what a process tree listens on, read from /proc (phase 0 D4)."""

import ipaddress
import os
import sys
from dataclasses import dataclass
from pathlib import Path

LISTEN = "0A"
LOOPBACK = ("127.0.0.1", "::1")


@dataclass(frozen=True, order=True)
class Listener:
    address: str
    port: int


def tree(root: int, proc: Path) -> list[int]:
    """`root` and its descendants."""
    children: dict[int, list[int]] = {}
    for stat in proc.glob("[0-9]*/stat"):
        try:
            text = stat.read_text(errors="replace")
        except OSError:  # it exited while we looked
            continue
        # "pid (name) state ppid ...", and the name may hold spaces and parentheses.
        parent = int(text.rsplit(")", 1)[1].split()[1])
        children.setdefault(parent, []).append(int(stat.parent.name))
    found = [root]
    for pid in found:
        found.extend(children.get(pid, []))
    return found


def socket_inodes(pid: int, proc: Path) -> set[str]:
    inodes: set[str] = set()
    try:
        descriptors = list((proc / str(pid) / "fd").iterdir())
    except OSError:
        return inodes
    for descriptor in descriptors:
        try:
            target = os.readlink(descriptor)
        except OSError:  # closed while we looked
            continue
        if target.startswith("socket:["):
            inodes.add(target.removeprefix("socket:[").removesuffix("]"))
    return inodes


def decode(hex_address: str) -> str:
    """/proc prints an address as 32-bit words in the machine's byte order."""
    packed = b"".join(
        int(hex_address[start : start + 8], 16).to_bytes(4, sys.byteorder)
        for start in range(0, len(hex_address), 8)
    )
    return str(ipaddress.ip_address(packed))


def listening(root: int, proc: Path) -> set[Listener]:
    """Every TCP socket, IPv4 and IPv6, that `root`'s tree listens on."""
    inodes = set().union(*(socket_inodes(pid, proc) for pid in tree(root, proc)))
    found = set()
    for table in ("tcp", "tcp6"):
        for row in (proc / "net" / table).read_text().splitlines()[1:]:
            fields = row.split()
            if fields[3] == LISTEN and fields[9] in inodes:
                address, port = fields[1].split(":")
                found.add(Listener(decode(address), int(port, 16)))
    return found


class Sampler:
    """Collects every listener seen over the samples taken."""

    def __init__(self, root: int, proc: Path = Path("/proc")) -> None:
        self.root = root
        self.proc = proc
        self.seen: set[Listener] = set()

    def sample(self) -> None:
        self.seen |= listening(self.root, self.proc)

    def problems(self) -> list[str]:
        return [
            f"not a loopback listener: {found.address} port {found.port}"
            for found in sorted(self.seen)
            if found.address not in LOOPBACK
        ]
