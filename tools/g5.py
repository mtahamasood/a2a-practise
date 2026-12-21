"""G5: the TCK's MUST tests over JSON-RPC against the reference agent (phase 0 D4, R14).

`python -m tools.g5`, with the lab's Python; `scripts/bootstrap.sh` must have run.
"""

import os
import selectors
import signal
import subprocess
import sys
import time
from datetime import UTC, datetime
from pathlib import Path

from tools.listeners import Sampler
from tools.tck_verdict import ALLOWLIST, Verdict, judge, load_allowlist

ROOT = Path(__file__).resolve().parents[1]
TCK = ROOT / "vendor" / "tck"
TCK_PYTHON = ROOT / ".tck-venv" / "bin" / "python"
# The longest the launcher may take to print its ready line, or to stop.
LAUNCHER_LIMIT_S = 30.0
SAMPLE_EVERY_S = 0.05


def pytest_command(url: str, out: Path) -> list[str]:
    """What `run_tck.py` would build for a MUST run over JSON-RPC, plus D4's additions.

    Cites vendor/tck:run_tck.py "def build_pytest_command". `run_tck.py` itself is not run,
    because it creates reports/ in the TCK tree.
    """
    return [
        str(TCK_PYTHON),
        "-m",
        "pytest",
        "tests/compatibility/",
        f"--sut-host={url}",
        "--tb=short",
        "--transport=jsonrpc",
        "--media-type-spec-version=1.0.1",
        "-m",
        "must",
        "-q",
        f"--compatibility-report={out / 'compatibility'}",
        f"--html={out / 'tck_report.html'}",
        "--self-contained-html",
        f"--junitxml={out / 'junitreport.xml'}",
        # Its webhook receiver binds 0.0.0.0 (R14).
        "-k",
        "not TestPushNotificationDelivery",
        "-p",
        "no:cacheprovider",
    ]


def ready_url(launcher: subprocess.Popen[bytes]) -> str:
    """The URL on the launcher's ready line, waiting for the line, not for a time."""
    assert launcher.stdout is not None
    deadline = time.monotonic() + LAUNCHER_LIMIT_S
    line = b""
    with selectors.DefaultSelector() as selector:
        selector.register(launcher.stdout, selectors.EVENT_READ)
        while not line.endswith(b"\n"):
            left = deadline - time.monotonic()
            if left <= 0 or not selector.select(left):
                raise SystemExit(f"G5: no ready line in {LAUNCHER_LIMIT_S}s")
            chunk = os.read(launcher.stdout.fileno(), 1)
            if not chunk:
                raise SystemExit("G5: the launcher exited before its ready line")
            line += chunk
    return line.decode().strip().removeprefix("ready ")


def stop(process: subprocess.Popen[bytes]) -> None:
    if process.poll() is None:
        process.terminate()
        try:
            process.wait(timeout=LAUNCHER_LIMIT_S)
        except subprocess.TimeoutExpired:
            process.kill()
            process.wait()


def run_tck(out: Path, sampler: Sampler) -> int:
    """Starts the agent, runs the TCK against it while sampling, stops both."""
    with (out / "agent.log").open("wb") as log:
        launcher = subprocess.Popen(
            [sys.executable, "-m", "labagent", "--port", "0"],
            cwd=ROOT,
            stdout=subprocess.PIPE,
            stderr=log,
            bufsize=0,
        )
        try:
            url = ready_url(launcher)
            tck = subprocess.Popen(
                pytest_command(url, out),
                cwd=TCK,
                env={**os.environ, "PYTHONDONTWRITEBYTECODE": "1"},
            )
            try:
                while True:
                    sampler.sample()
                    try:
                        return tck.wait(timeout=SAMPLE_EVERY_S)
                    except subprocess.TimeoutExpired:
                        pass
            finally:
                stop(tck)
        finally:
            stop(launcher)


def problems_of(verdict: Verdict, sampler: Sampler, code: int) -> list[str]:
    """Why the gate fails: the verdict, the listeners seen and pytest's exit code."""
    problems = verdict.problems + sampler.problems()
    if code != 0:
        problems.append(f"pytest exited {code}")
    if not sampler.seen:
        # The agent listens throughout, so seeing nothing means the sampling is broken.
        problems.append("the listener sampling saw no listener at all")
    return problems


def main() -> None:
    # So that a `timeout` or a cancelled job still stops the agent and the TCK.
    signal.signal(signal.SIGTERM, lambda *_: sys.exit(128 + signal.SIGTERM))
    out = ROOT / "runs" / f"{datetime.now(UTC):%Y%m%dT%H%M%S.%fZ}-tck"
    out.mkdir(parents=True)
    # From this process down: the agent is checked as well as the TCK.
    sampler = Sampler(os.getpid())
    started = time.monotonic()
    code = run_tck(out, sampler)
    elapsed = time.monotonic() - started

    junit = out / "junitreport.xml"
    if not junit.is_file():
        raise SystemExit(f"G5 failed: pytest exited {code} and wrote no junit file")
    verdict = judge(junit, load_allowlist(ALLOWLIST))
    problems = problems_of(verdict, sampler, code)

    print(
        f"G5: {verdict.passed} passed, {sum(verdict.skipped.values())} skipped, {elapsed:.1f}s"
    )
    for reason, count in sorted(verdict.skipped.items()):
        print(f"G5:   skipped {count}: {reason}")
    for found in sorted(sampler.seen):
        print(f"G5:   listened on {found.address} port {found.port}")
    print(f"G5: reports in {out.relative_to(ROOT)}")
    for problem in problems:
        print(f"G5 problem: {problem}", file=sys.stderr)
    if problems:
        raise SystemExit("G5 failed")


if __name__ == "__main__":
    main()
