"""C6: the verdict G5 draws from the TCK's junit file, with the committed skip allowlist."""

import tempfile
import unittest
from pathlib import Path
from xml.sax.saxutils import quoteattr

from tools.tck_verdict import ALLOWLIST, MIN_PASSES, Verdict, judge, load_allowlist

# One real reason for each entry D4 allows, as the pinned TCK words them.
ALLOWED = [
    "Transport 'grpc' not configured",
    "Transport 'grpc' not configured (filtered by --transport)",
    "HTTP+JSON transport not configured",
    "Agent does not support push notifications",
    "Agent does not declare extendedAgentCard capability",
    "Agent card does not declare capabilities for: ['push-notification']",
    "Agent card does not declare capabilities for: ['agent-card']",
    "Agent supports streaming",
    "Agent supports streaming; cannot trigger -32004",
    "Agent card does not declare urn:x:ext as required",
]
# Reasons that sit close to an allowed one, or say that the agent misbehaved.
UNLISTED = [
    "Server did not return an error for CancelTask",
    "Agent supports push notifications",
    "Agent card does not declare capabilities for: ['streaming']",
    "send_message failed: Transport 'grpc' not configured",
]


def case(name: str, child: str = "") -> str:
    return f'<testcase classname="t" name={quoteattr(name)}>{child}</testcase>'


def skip(reason: str) -> str:
    return case(reason, f'<skipped type="pytest.skip" message={quoteattr(reason)} />')


def passes(count: int) -> list[str]:
    return [case(f"pass-{number}") for number in range(count)]


class VerdictTest(unittest.TestCase):
    def verdict(self, cases: list[str]) -> Verdict:
        with tempfile.TemporaryDirectory() as directory:
            junit = Path(directory) / "junit.xml"
            junit.write_text(
                f"<testsuites><testsuite>{''.join(cases)}</testsuite></testsuites>"
            )
            return judge(junit, load_allowlist(ALLOWLIST))

    def test_failure_fails(self) -> None:
        for tag in ("failure", "error"):
            with self.subTest(tag):
                bad = case("broken", f'<{tag} message="boom" />')
                verdict = self.verdict([*passes(MIN_PASSES), bad])
                self.assertEqual(len(verdict.problems), 1)
                self.assertIn("broken", verdict.problems[0])

    def test_unlisted_skip_fails(self) -> None:
        for reason in UNLISTED:
            with self.subTest(reason):
                verdict = self.verdict([*passes(MIN_PASSES), skip(reason)])
                self.assertEqual(len(verdict.problems), 1)
                self.assertIn(reason, verdict.problems[0])

    def test_too_few_passes_fails(self) -> None:
        self.assertEqual(MIN_PASSES, 76)
        verdict = self.verdict([*passes(MIN_PASSES - 1), skip(ALLOWED[0])])
        self.assertEqual(len(verdict.problems), 1)
        self.assertIn("75", verdict.problems[0])

    def test_green_run_passes(self) -> None:
        verdict = self.verdict([*passes(MIN_PASSES), *map(skip, ALLOWED)])
        self.assertEqual(verdict.problems, [])
        self.assertEqual(verdict.passed, MIN_PASSES)
        self.assertEqual(sum(verdict.skipped.values()), len(ALLOWED))


if __name__ == "__main__":
    unittest.main()
