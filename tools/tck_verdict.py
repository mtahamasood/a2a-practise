"""G5's verdict on the TCK's junit file (phase 0 D4, R14, R22)."""

import json
import re
from collections import Counter
from dataclasses import dataclass
from pathlib import Path
from xml.etree import ElementTree

ALLOWLIST = Path(__file__).with_name("tck_skips.json")
MIN_PASSES = 76


@dataclass(frozen=True)
class Verdict:
    passed: int
    skipped: Counter[str]
    """Every skip reason, with how often it was given."""
    problems: list[str]
    """Why the gate fails; empty when it passes."""


@dataclass(frozen=True)
class Allowlist:
    patterns: list[re.Pattern[str]]
    """Reasons accepted from any test."""
    known_defects: set[tuple[str, str]]
    """(test, reason) pairs, accepted only together."""

    def accepts(self, test: str, reason: str) -> bool:
        return (test, reason) in self.known_defects or any(
            pattern.fullmatch(reason) for pattern in self.patterns
        )


def load_allowlist(path: Path) -> Allowlist:
    data = json.loads(path.read_text())
    return Allowlist(
        [re.compile(entry["pattern"]) for entry in data["allowed"]],
        {(entry["test"], entry["reason"]) for entry in data["known_defects"]},
    )


def judge(junit: Path, allowed: Allowlist) -> Verdict:
    """Fails on a failure or error, on an unlisted skip, and on too few passes."""
    passed = 0
    skipped: Counter[str] = Counter()
    problems = []
    for case in ElementTree.parse(junit).iter("testcase"):
        name = f"{case.get('classname')}::{case.get('name')}"
        bad = [child for child in case if child.tag in ("failure", "error")]
        skip = case.find("skipped")
        for child in bad:
            problems.append(f"{child.tag}: {name}: {child.get('message')}")
        if skip is not None:
            reason = skip.get("message", "")
            skipped[reason] += 1
            if not allowed.accepts(name, reason):
                problems.append(f"skip not on the allowlist: {name}: {reason}")
        elif not bad:
            passed += 1
    if passed < MIN_PASSES:
        problems.append(f"{passed} passes, fewer than {MIN_PASSES}")
    return Verdict(passed, skipped, problems)
