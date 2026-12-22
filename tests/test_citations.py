"""G8: citations resolve (phase 1 D10, D11, C13), on made-up files."""

import contextlib
import io
import json
import tempfile
import unittest
from pathlib import Path

from tests.repo import git
from tools.citations import ROOT, Report, check, main, repository_roots

SOURCE = """first line
agents MUST return an error
said   once,
then `A2A-Version` twice
twice
"""
GOOD = '`lab:source.md` "first line"'


class CitationsTest(unittest.TestCase):
    def setUp(self) -> None:
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.top = Path(directory.name).resolve()
        self.roots = {name: self.top / name for name in ("spec", "tck", "sdk", "lab")}
        self.lab = self.roots["lab"]
        for folder in self.roots.values():
            self.write(folder / "source.md", SOURCE)
        git(self.lab, "init", "--quiet")
        git(self.lab, "add", "source.md")

    def write(self, file: Path, text: str) -> None:
        file.parent.mkdir(parents=True, exist_ok=True)
        file.write_text(text)

    def report(self, text: str, name: str = "README.md") -> Report:
        self.write(self.lab / name, text)
        return check(self.lab, self.roots)

    def assert_one_problem(self, report: Report, *words: str) -> None:
        self.assertEqual(len(report.problems), 1, report.problems)
        for word in words:
            self.assertIn(word, report.problems[0])

    def test_repository_passes(self) -> None:
        report = check(ROOT, repository_roots(ROOT))
        self.assertEqual(report.problems, [])
        self.assertTrue(
            any(line.startswith("docs/walkthrough/") for line in report.found)
        )

    def test_bad_citations_fail(self) -> None:
        good = [f'`{root}:source.md` "agents MUST return"' for root in self.roots]
        ordinary = (
            "Use `localhost:9998` or `http://127.0.0.1:9998/a`; it prints\n"
            '`ready http://127.0.0.1:<port>` "as is". The form is\n'
            '`` `root:path` "fragment" ``.\n'
            '```text\n`lab:absent.md` "in a fence"\n```\n'
            '````md\n```\n```sh\n`lab:absent.md` "still in it"\n````\n'
            '- ```sh\n  `lab:absent.md` "in a list"\n  ```\n'
            '> ~~~\n> `lab:absent.md` "in a quote"\n> ~~~\n\n'
            "The \\` key, the `lab:` root, and, wrapped in a quote:\n\n"
            '> `lab:source.md` "agents MUST\n> return an error"\n'
        )
        report = self.report("\n\n".join([*good, ordinary]))
        self.assertEqual(report.problems, [])
        self.assertEqual(len(report.found), 5)

        self.write(self.top / "outside.md", "first line\n")
        self.write(self.lab / "untracked.md", "first line\n")
        (self.lab / "link.md").symlink_to(self.top / "outside.md")
        for citation, word in (
            ('`lab:absent.md` "first line"', "no such file"),
            ('`lab:../outside.md` "first line"', "outside"),
            ('`lab:link.md` "first line"', "outside"),
            (f'`lab:{self.top / "outside.md"}` "first line"', "outside"),
            ('`lab:source.md` "nowhere"', "not found"),
            ('`lab:source.md` " "', "empty"),
            ("`lab:source.md` says so", "no fragment"),
            ("`spec:source.md`", "no fragment"),
            ('`web:source.md` "first line"', "unknown root"),
            ('`web:source.md`\n"first line"', "unknown root"),
            ('`lab: absent.md` "nowhere"', "not a citation"),
            ('`lab:absent.md ` "nowhere"', "not a citation"),
            ('`lab:my file.md` "nowhere"', "not a citation"),
            ('- a ` mark\n- `lab:absent.md` "nowhere"', "no such file"),
            ('the \\` key and `lab:absent.md` "nowhere"', "no such file"),
            ('`lab:source.md` "agents "MUST" return"', "cut at a quote"),
            ('`lab:untracked.md` "first line"', "does not track"),
            ('`lab:README.md` "cites itself"', "itself"),
        ):
            with self.subTest(citation):
                self.assert_one_problem(self.report(f"{GOOD}\n\n{citation}"), word)
        # None of these may hide what follows it.
        for before in (
            "- ```sh\n  ls\n  ```",
            "1. ```sh\n   ls\n   ```",
            "> ```sh\n> ls\n> ```",
            "``` a``b ``` is a span",
            "```text\n      ```\n```",
            "- ```sh\n  never closed",
            "> ```sh\n> never closed",
        ):
            with self.subTest(before):
                text = f'{GOOD}\n\n{before}\n\n`lab:absent.md` "nowhere"'
                self.assert_one_problem(self.report(text), "no such file")

    def test_answers_strings_are_read(self) -> None:
        answers = "docs/lessons/01.answers.json"
        self.write(self.lab / "README.md", GOOD)
        bad = [{"id": "a", "evidence": {"value": '`lab:source.md` "nowhere"'}}]
        report = self.report(json.dumps(bad), answers)
        self.assert_one_problem(report, answers, "not found")
        self.assert_one_problem(self.report("{", answers), answers, "JSON")

    def test_fragment_found_twice_fails(self) -> None:
        for fragment in ("twice", "n"):
            with self.subTest(fragment):
                report = self.report(f'`lab:source.md` "{fragment}"')
                self.assert_one_problem(report, "more than once")

    def test_note_without_citation_fails(self) -> None:
        note = "docs/walkthrough/01.md"
        sections = f"# Title\n\nintro\n\n## one\n\n### part\n\n{GOOD}\n\n## two\n\n"
        self.assertEqual(self.report(sections + GOOD, note).problems, [])
        for text in ("words\n", f"```text\n{GOOD}\n```\n", f"# Other\n\n{GOOD}\n"):
            with self.subTest(text):
                report = self.report(sections + text, note)
                self.assert_one_problem(report, note, "## two")

    def test_no_citations_fails(self) -> None:
        self.assert_one_problem(check(self.lab, self.roots), "no citation")
        report = self.report("`localhost:9998` only", "docs/a.md")
        self.assert_one_problem(report, "no citation")

    def test_list_gives_the_current_line(self) -> None:
        # Wrapped in the document, inside and before the fragment; and in the source.
        self.write(
            self.lab / "docs" / "a.md",
            'See `lab:source.md`\n"said once, then `A2A-Version`" and `sdk:source.md` "MUST\n'
            '  return".\n',
        )
        for shift in (0, 2):
            with self.subTest(shift=shift):
                for root in ("lab", "sdk"):
                    self.write(self.roots[root] / "source.md", "\n" * shift + SOURCE)
                output = io.StringIO()
                with contextlib.redirect_stdout(output):
                    main(["--list"], self.lab, self.roots)
                self.assertEqual(
                    output.getvalue().splitlines(),
                    [
                        f"docs/a.md: lab:source.md:{3 + shift} "
                        + '"said once, then `A2A-Version`"',
                        f'docs/a.md: sdk:source.md:{2 + shift} "MUST return"',
                    ],
                )

    def test_submodule_off_its_pin_fails(self) -> None:
        vendor = self.lab / "vendor" / "spec"
        self.roots["spec"] = vendor
        self.write(vendor / "source.md", SOURCE)
        for repo in (vendor, self.lab):
            git(repo, "init", "--quiet")
        git(vendor, "add", ".")
        git(vendor, "commit", "--quiet", "-m", "pinned")
        pin = git(vendor, "rev-parse", "HEAD")
        git(
            self.lab,
            "update-index",
            "--add",
            "--cacheinfo",
            f"160000,{pin},vendor/spec",
        )
        git(self.lab, "commit", "--quiet", "-m", "pin")
        cited = '`spec:source.md` "first line"'
        self.assertEqual(self.report(cited).problems, [])

        git(vendor, "commit", "--quiet", "--allow-empty", "-m", "moved")
        self.assert_one_problem(self.report(cited), "vendor/spec", pin[:12])
        # Not cited, not checked.
        self.assertEqual(self.report(GOOD).problems, [])
        # Without its own .git, git would answer for the lab.
        (vendor / ".git").rename(self.top / "moved-git")
        self.assert_one_problem(self.report(cited), "vendor/spec", "not checked out")


if __name__ == "__main__":
    unittest.main()
