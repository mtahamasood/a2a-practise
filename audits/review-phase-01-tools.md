# Phase 1 review, part 2 of 3: the readers and the gate tools

- Reviewer: independent adversarial reviewer (Opus); did not build the code
- Date: 2026-12-23
- Commit reviewed: `cb57023`
- Scope: `labtap/show.py`, `labtap/check.py`, `labtap/answers.py`, `tools/citations.py`,
  `tools/lessons.py`, the phase 1 change of `tools/check_claims.py` and `scripts/gate.sh`, and
  their six test files
- Contract: `requirements.md` D6, D7, D10-D13; `validation.md` C9-C15 and section E

## What I ran

- Probe scripts on made-up documents, traces, lessons and phase folders, about 120 cases. Each calls
  the repo's own `check()` or runs the program. No case used a fixed port.
- `markdown-it` (a CommonMark parser) on the documents of V1, V2 and V5, to confirm what a reader
  sees rendered.
- The lead: 3,700 starts and stops of the `pause` and the wake-up kind of stand-in, then a library that
  widens the race window; then the real `labtap --agent` and `labagent` under G9 (23 runs).
- 38 single-edit mutants on a copy, each against its own test module.

## Counts

Major: 1. Minor: 11. The lead: explained, with one limit (see below).

## Major

### V1 — G8 stops checking the rest of a document after a fence in a list item

- **Severity:** major. **Where:** `tools/citations.py:28` (`FENCE`) and `:78-92`
  (`without_fences`); the same pattern is in `labtap/show.py:17`.
- **Contract:** D11: it fails when the file does not exist or the fragment does not occur exactly
  once; C13.
- **What happens:** the pattern knows a fence only at the start of a line. In `` - ```sh `` the
  opening line is not seen, so the *closing* line is taken for an opening one, and everything down
  to the next fence, or to the end of the file, is blanked. No citation in it is checked, and G8
  passes. Two more forms do the same: a line that starts with an inline code span of three
  backticks, and a fenced block that holds a deeply indented closing fence, which the output of
  `labtap.show --notes` does when a note holds a fence.
- **Reproduction:** each document starts with one good citation and ends with
  `` `lab:absent.md` "nowhere" ``, a file that does not exist.

  ```text
  WRONG fence opened in list item, bad after       | want fail got pass []
  WRONG fence opened in numbered item, bad after   | want fail got pass []
  WRONG inline 3-tick span at line start, bad after| want fail got pass []
  WRONG indented closing 6 spaces                  | want fail got pass []
  ```

  The CommonMark parser shows the bad citation as an ordinary code span in all of them:
  `list fence -> ['fence[sh]', 'code<lab:absent.md>']`.
- **The other direction:** a walkthrough section with such a list fence before its citation fails
  with "has no citation", and `labtap.show --notes` swallows the next `##` heading, counts its label
  as without a note, and exits 1. Both are loud and wrong.
- **Today's texts:** the lesson and walkthrough on the phase branch hold no such form, so nothing is
  hidden there now.
- **Fix (about 10 lines; tried, and it is right on these four cases, on a quoted fence and on the
  walkthrough case below):** let the opening pattern take
  quote and list marks before the fence and no backtick in the text after it (`tools/lessons.py`
  has both), and let a line close a fence only if it is indented less than four columns more than
  the opening. Best as one shared helper for the three readers.
- **Test that would catch it:** in `test_bad_citations_fail`, a subtest for each prefix `"- "`,
  `"1. "`, `"> "` and for an inline three-backtick span: good citation, fence, bad citation; one
  problem expected. In `NotesTest`, a note with a fence in a list item, then a second heading.

## Minor

### V2 — G9 misses an unmarked shell fence in three narrow forms

- **Where:** `tools/lessons.py:37-40` (`FENCE`), `:60-62` (`closes`), `:118-123`.
- **Contract:** D12: "Every `sh`, `bash`, `shell` or `console` fence in a lesson needs a marker";
  C14.
- **Reproduction:** every lesson has one good `run` block first; all are expected to fail.

  ```text
  WRONG quote fence w/o close then unmarked        | want fail got pass
  WRONG list fence w/o close then unmarked         | want fail got pass
  WRONG nested-list unmarked sh, later text fence  | want fail got pass
  ```

  (1) `` > ```text `` that is never closed ends, for a reader, with the quote. G9 reads on, takes
  the next `` ```sh `` for its content and that block's end for its close. (2) The same for a list
  item. (3) `` 1. - ```sh `` has two list marks; the pattern takes one, so the opening line is
  missed, and its closing line pairs with the next fence. The parser shows
  `quote no close -> ['fence[text]', 'fence[sh]']`.
- A `run` block is protected in practice: its `expect` is left over and fails. Only when that is
  swallowed too does a failing `run` block pass (reproduced, with a contrived text).
- **Fix (about 6 lines):** repeat the list mark in the pattern; while looking for the close, report
  "not closed" at the first line without `>` (quote) or at a non-blank line indented less than the
  item's text (list).
- **Test:** the three documents as subtests of `test_unmarked_block_fails`.

### V3 — An `expect` of only `……` or `… …` checks nothing and passes

- **Where:** `tools/lessons.py:159-167` (`wrong_expectation`).
- **Contract:** D12: "an `expect` of only `…` fails"; C14.
- **Reproduction:** `echo hi` with `……` passes; `echo hi there` with `… …` passes; `seq 5` with a
  line `…` and a line `……` passes, as would any output of one line or more.
- **Fix (1 line):** `any("…" in l for l in block.expect) and not "".join(block.expect).replace("…",
  "").strip()`.
- **Test:** add `"……\n"`, `"… …\n"` and `"…\n……\n"` to the loop in
  `test_block_without_a_real_expectation_fails`.

### V4 — G9 can leave processes behind, and passes

- **Where:** `tools/lessons.py:210-227` (`bash`), `:422` (`main`).
- **Contract:** C14: "it leaves no process behind"; D12: "whatever is left is killed".
- **Reproduction:**

  ```text
  setsid daemon | got pass     left running: ['113799']
  set -m job    | got pass     left running: ['113803']
  nohup &       | got pass     left running: []
  SIGHUP  G9 exit -1  left running: ['133223']
  SIGTERM G9 exit 1   left running: []
  SIGINT  G9 exit -2  left running: []
  ```

  A block's child that leaves the process group (`setsid`, or job control with `set -m`) outlives
  G9. And SIGHUP, which a closed terminal sends, ends G9 without its cleanup: the blocks are in
  sessions of their own, so the terminal does not end them either. A tap left that way would
  keep port 9998, and the next gate run would fail (not run with a tap).
- **Fix (about 8 lines):** `signal.SIGHUP` beside SIGTERM in `main`. For the daemons, make G9 a child
  subreaper (`prctl(PR_SET_CHILD_SUBREAPER)`, Linux) and kill what it adopts (tried: it catches both
  `setsid` forms), or narrow the claim to "of the block's process group".
- **Test:** add `setsid` to the cases of `test_nothing_is_left_running`; run the module on a small
  tree, send it SIGHUP and wait for the FIFO to end. No test covers SIGTERM either (see V11).

### V5 — G8 says nothing about a citation it cannot read

- **Where:** `tools/citations.py:25-27` (`CODE_SPAN`, `TARGET`), `:95-118` (`citations`).
- **Contract:** D11: a wrong citation fails.
- **Reproduction:** after one good citation, each of these passes, unlisted:
  `` `lab: absent.md` "nowhere" `` (space after the colon); `` `lab:absent.md ` "nowhere" `` (space
  before the closing backtick); `` `lab:my file.md` "nowhere" ``; a list item that holds one stray
  backtick, then a list item with a bad citation; and `` the \` key and `lab:absent.md` "nowhere" ``.
  The parser shows the last two as proper code spans.
- **Also:** a fragment that itself contains a straight double quote is cut there. `"MUST "never
  happen" ok"` resolves as `MUST`, so words that are not in the source look cited.
- **Fix (about 6 lines):** report a single-backtick span that starts with one of the four roots and
  a colon but does not match in full; split at list items as well as at blank lines; skip an escaped
  backtick; reject a fragment whose closing quote is directly followed by a letter or a digit.
- **Test:** these lines as rows of `test_bad_citations_fail`.

### V6 — A `lab` citation resolves against files that are not in the repository, and against itself

- **Where:** `tools/citations.py:121-140` (`resolve`), `:197` (the pin check).
- **Contract:** D11: `lab` is "this repo"; the fragment occurs exactly once *in the source*.
- **Reproduction:**

  ```text
  `lab:runs/l.jsonl` "only here"             PASS   (runs/ is ignored by git)
  `lab:vendor/spec/s.md` "an unpinned word"  PASS   (no pin check)
  `spec:s.md` "an unpinned word"             ['vendor/spec: this repository pins no commit for it']
  ```

  A document that cites itself with words that occur nowhere else passes, because the citation is the
  one occurrence. If the words do occur, it fails as "found more than once".
- **Effect:** the first passes on the author's machine and fails in CI. The second goes round the pin
  check. The third is a citation of nothing.
- **Fix (about 8 lines):** for `lab`, refuse a path that git does not track (`tracked()` in
  `tools/check_claims.py` does this) and the document that holds the citation.
- **Test:** three rows in a small git repository, as `test_submodule_off_its_pin_fails` builds one.

### V7 — G7 accepts some bad Status lines and skips some bad row IDs

- **Where:** `tools/check_claims.py:82` (Status) and `:96` (row IDs; that line is from phase 0, the
  promise is D13's).
- **Contract:** D13: "Exactly one `- Status:` line must exist"; "a row that names nothing, or has a
  bad ID, always fails"; C15.
- **Reproduction:**

  ```text
  status only in a fence          | want fail got pass
  status in html comment only     | want fail got pass
  second status indented          | want fail got pass  (open, then "  - Status: closed")
  second status '* '              | want fail got pass
  lower-case id c3, names nothing | want fail got pass
  id 'C 3', names nothing         | want fail got pass
  last phase has no C rows        | want fail got pass  (an earlier phase has some)
  ```

  A Status example in a fence beside the real line fails as "two", which is safe.
- **Effect:** a phase whose C table was lost, or whose row reads `c3`, closes green.
- **Fix (about 6 lines):** match `^\s*[-*+]\s+Status:` outside fences and require the one match to be
  exact; treat a first cell matching `c\W*\d` in any case as a row; count rows for each phase.
- **Test:** two more status texts in `test_two_status_lines_fail`, one in
  `test_closed_or_missing_status_fails`; `c3` and `C 3` in `test_malformed_row_id_fails`; a second
  phase without rows.

### V8 — `labtap.check` prints `ok` with a card it could not read

- **Where:** `labtap/check.py:30-39` (`card_urls`).
- **Contract:** D7: it passes only if "no recorded card names a URL other than the tap's".
- **Reproduction:** the card names `http://127.0.0.1:9996`, the tap is on 9998, and one message was
  answered:

  ```text
  card reply with a Content-Encoding header:   (0, 'check: ok\n', '')
  GetExtendedAgentCard result (also a card):   (0, 'check: ok\n', '')
  ```

  The reference agent does not compress (D5), so lesson 01 cannot meet the first. The second is a card
  by the specification, though not the one the well-known path serves.
- **Fix (3 lines):** fail with "the card could not be read" when a `card reply HTTP 200` has a body
  and `json()` is no object; also read the `result` of `GetExtendedAgentCard`, or write in D7 that only
  the well-known card counts.
- **Test:** both as cases of `test_card_naming_another_url_fails`.

### V9 — `--full` shows a body that was not sent

- **Where:** `labtap/show.py:45-56` (`_body`).
- **Contract:** the objective, "reads back every byte that crossed the wire"; D6: "then the body
  (JSON indented)".
- **Reproduction:** `{"jsonrpc":"2.0","id":1,"result":{"a":1},"result":{"b":2}}` prints only
  `"result": {"b": 2}`: the first `result` is gone, with nothing to say so. `1e999` prints as
  `Infinity`, `1.0e2` as `100.0`, `1.10` as `1.1`. A learner who debugs a duplicate key is shown a
  correct message.
- **Fix (about 6 lines):** `json.loads` with an `object_pairs_hook` that raises on a repeated key, and
  `parse_float` and `parse_constant` that raise when the text would change; on a raise, print the
  body as it is, which the code already does for other bodies.
- **Test:** in `test_full_shows_headers_and_body`, a reply with a repeated key; both values are in the
  output.

### V10 — Valid texts that G8 and G9 reject

- **Where:** `tools/citations.py:27` (`FRAGMENT`); `tools/lessons.py:60-62` (`closes`).
- **Reproduction:** (1) a citation in a block quote whose fragment wraps:
  `"MUST return > an error" is not found`, because the quote mark is read as part of the fragment.
  (2) An `expect` block that holds a line `` ``` `` indented by six spaces, or `` > ``` ``, ends
  there: "the code fence is not closed". Markdown closes neither. A fence of four backticks avoids it.
- **Severity note:** both are loud, and both have a workaround.
- **Fix (3 lines):** strip `\n[ \t]*>[ \t]?` from a quoted fragment; the indentation rule of V1's fix
  in `closes`, and no quote mark accepted there when the fence has none.
- **Test:** one passing row for each.

### V11 — Test gaps found with mutants

38 mutants; 30 were killed. Among them are the mutations that rows C9-C15 name for
these files, and all of those were killed, so the claim rows hold. (`test_repository_passes` fails on any copy that is not a git
repository, so I did not count it as a kill.) The eight that survived:

| Mutant | What no test shows |
| --- | --- |
| `check.py`: look only at a card's first interface | a card whose *second* URL goes round the tap |
| `check.py`: print `urls[0]` in place of `(other or urls)[0]` | which URL is named, when the first is right |
| `check.py`: leave out the test for `"jsonrpc": "2.0"` | D7's "a JSON-RPC request" |
| `check.py`: ignore the URL's query | no case has one |
| `show.py`: any fence line closes a fence | a longer or labelled fence inside a note |
| `citations.py`: any fence line closes a fence | the same, in a document |
| `lessons.py`: no SIGTERM handler in `main` | that G9 cleans up when it is stopped |
| `check_claims.py`: every open phase may wait | the word "only" in C15; G7 still fails there, by the other rule |

The first two matter most: one more card, `card(TAP, OTHER)`, in `test_card_naming_another_url_fails`
kills both. The behaviour is right today in all eight.

### V12 — `labtap.show <trace> | head` ends in a traceback

- **Where:** `labtap/show.py:156-157`. A trace with more output than a pipe holds, cut with
  `| head -1`, prints a `BrokenPipeError` traceback after the line. A learner will do this.
- **Fix (2 lines):** `signal.signal(signal.SIGPIPE, signal.SIG_DFL)` in the `__main__` block, or catch
  the error. **Test:** a long trace, a reader that closes after one line, an empty stderr.

## The lead: "did not exit within 30 s of SIGINT"

**Verdict:** two mechanisms give exactly this message, both now reproduced on demand and both closed
at `cb57023`. The one original event cannot be assigned to either with certainty. It is a fault of
the stand-in program or of how the tests were started, not of G9's stop.

1. **SIGINT lost before `signal.pause()`.** G9 signals as soon as it reads the first line. If the
   signal lands after Python last looked for one and before `pause()` begins, the handler has only set
   a flag, and `pause()` waits for a signal that has already come. The window is a few bytecodes. With
   a preloaded library that waits 50 ms before `pause`, `select` and `epoll_wait`:

   ```text
   signal.pause, exec'd:      5/5 failed  'did not exit within 1 s of SIGINT'
   signal.pause, behind bash: 5/5 failed  'did not exit within 1 s of SIGINT'
   wake-up fd, exec'd:        0/5 failed
   wake-up fd, behind bash:   0/5 failed
   ```

   Without the library I never hit it: 0 of 2,100 starts, idle, on one CPU, and with 12 busy
   processes. This fits "once", and that it went away with the new stand-in.
2. **SIGINT ignored.** A non-interactive bash that starts a program with `&` sets SIGINT to ignored,
   and Python then installs no handler. With the guard in `check()` taken out, a run started that way
   fails every time with the same message; with the guard it passes. This cause is not random: it
   fails on every run started that way, and on none in the foreground.

**Ruled out:**
- *A signal sent only to the shell:* `killpg` reaches the whole group; the forms with bash in front
  passed every run.
- *A pipe held open by a child:* `stop()` waits for the process, not for the pipe, and the reader is a
  daemon thread. `test_nothing_is_left_running` covers a child that holds stdout.
- *The same race in the real programs:* `labtap --agent` (alone and behind bash) and `labagent`,
  signalled at their ready line, exited 0 in 23 of 23 runs, 8 of them with the slowed waits. asyncio
  uses a wake-up fd, and uvicorn looks at a flag.

No change to G9 is needed. The comment above `SERVE` in the test already says why it does not use
`pause`.

## Tried, and held

- G8: `..` inside and outside a root, an absolute path, a symlink that leaves the root; a fragment
  over a line break in the source or the document; two citations on one line, the second bad; curly
  quotes after a known root; a bad citation in an HTML comment; a fence in a block quote.
- G9: a marker and fence inside a quote or a list; upper-case `SH`; `sh title=x`; a marker in the
  middle of a line, over two lines, or a blank line away; `<!-- runn -->`; an answers file whose
  questions the lesson does not show.
- G9: `…` does not cross a line and does not match a part of a line; a missing, extra or blank line
  fails. Nine `…` on one line, with the same text between them, took 10 s to fail against 40 fields;
  a reply line with eight, as in lesson 01, fails in under 1 ms.
- G9: a background program that prints nothing, a wrong first line, a line and then ends, or closes
  its stdout. A second line is not compared, as D12 says.
- G9: each block starts in the repo root, so a `cd` does not carry over as it does in a learner's
  terminal. That is D12's rule; the lesson's author must avoid it.
- `labtap.show`: control and non-ASCII characters in a label, header, reason, JSON or raw body, in
  all modes. A backslash is doubled, so an escape cannot be forged.
- `--mermaid`: methods `end`, `x;y#z%%{a}`, `note right of A`, `-->>`, one with a line feed, an empty
  one. D5's label rule leaves nothing that Mermaid reads as syntax (not drawn; J3 covers that).
- `labtap.check`: two cards, or one card with two URLs, where only the second is wrong; a card cut
  short; a card fetched with a query string; control characters in the URL.
- `labtap.answers`: `~0`, `~1` and `~01`; `/a/01` and `/a/-1`; the empty pointer and `/`; a pointer
  without a slash; `true` against 1, `false` against 0, `"1"` against 1 (all differ); 1 against 1.0
  (equal, as JSON numbers); integers above 2^53.
- G7: phase order by number, `closed` on the last phase, a trailing space after `open`, and the gate's
  last line.

## Not covered

- `labtap/frames.py`, the relay, the trace and agent mode: another reviewer has them.
- The lesson, walkthrough and answers texts, and G8 and G9 in `gate.sh`: they came after `cb57023`.
  I only looked in them for V1's forms.
- The whole gate, and Mermaid drawing.
- The parts of `test_check_claims.py` from phase 0.

## Outcome

Added by the controlling session, 2026-12-23. All 12 findings fixed, each with a case that failed
before the fix:

- `212ac54`: V1 (citations), V5, V6, V7, V10 (citations), V11 (its two files). V7 is stricter than
  proposed: one Status-like line in the whole file, and every phase needs a C row.
- `9cd1dba`: V1 (viewer), V8, V9, V11 (viewer and check), V12. For V9, a body that indenting would
  change is shown as it was sent.
- `a2a335a`: V2, V3, V4, V10 (lessons), V11 (lessons). G9 is a child subreaper, so it also ends
  processes that left their group. A line indented less than its fence now ends the fence, so some
  valid Markdown fails with a message.
