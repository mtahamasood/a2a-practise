"""Writes the trace, one JSON object per line: phase 1 D3, claim row C5."""

import json
import os
import stat
import sys
import time
from pathlib import Path


def is_device(path: Path) -> bool:
    try:
        mode = path.stat().st_mode
    except FileNotFoundError:
        return False
    return stat.S_ISCHR(mode) or stat.S_ISBLK(mode)


def create(path: Path) -> int:
    """A new file of mode 0600, or the device that `path` names; missing parents are made."""
    path.parent.mkdir(parents=True, exist_ok=True)
    if is_device(path):
        return os.open(path, os.O_WRONLY)
    path.unlink(missing_ok=True)
    descriptor = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
    os.fchmod(descriptor, 0o600)  # whatever the umask took away
    return descriptor


class Trace:
    """The records of one run. A write failure ends the recording and not the run."""

    def __init__(self, path: Path) -> None:
        self.path = path
        self.failed = False
        self._file = create(path)
        self._open = True
        self._seq = 0
        self._began = time.monotonic()

    def record(self, kind: str, /, **fields: object) -> None:
        """Writes one record; it has left this process when the call returns."""
        if not self._open:
            return
        ms = round((time.monotonic() - self._began) * 1000, 3)
        record = {"seq": self._seq, "ms": ms, "kind": kind, **fields}
        self._seq += 1
        line = memoryview(json.dumps(record).encode("ascii") + b"\n")
        try:
            while line:
                line = line[os.write(self._file, line) :]
        except OSError as error:
            self.failed = True
            self._open = False
            print(
                f"labtap: cannot write the trace {self.path}: {error.strerror};"
                " recording stopped",
                file=sys.stderr,
                flush=True,
            )

    def stop(self) -> None:
        """The last record: nothing is recorded after it."""
        self.record("stop")
        self._open = False

    def close(self) -> None:
        self._open = False
        os.close(self._file)
