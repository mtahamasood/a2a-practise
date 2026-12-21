"""C6, C7: G5 fails on what its own verdict, sampler and exit code report."""

import unittest
from collections import Counter

from tools.g5 import problems_of
from tools.listeners import Listener, Sampler
from tools.tck_verdict import Verdict


class ProblemsTest(unittest.TestCase):
    def problems(self, code: int, *addresses: str) -> list[str]:
        # A sampler that has "seen" these: nothing here listens on anything.
        sampler = Sampler(0)
        sampler.seen = {Listener(address, 8080) for address in addresses}
        return problems_of(Verdict(76, Counter(), []), sampler, code)

    def test_wildcard_listener_is_a_problem(self) -> None:
        self.assertEqual(
            self.problems(0, "127.0.0.1", "0.0.0.0"),
            ["not a loopback listener: 0.0.0.0 port 8080"],
        )

    def test_nonzero_exit_is_a_problem(self) -> None:
        self.assertEqual(self.problems(3, "127.0.0.1"), ["pytest exited 3"])

    def test_no_listener_seen_is_a_problem(self) -> None:
        self.assertEqual(
            self.problems(0), ["the listener sampling saw no listener at all"]
        )

    def test_clean_run_has_none(self) -> None:
        self.assertEqual(self.problems(0, "127.0.0.1", "::1"), [])


if __name__ == "__main__":
    unittest.main()
