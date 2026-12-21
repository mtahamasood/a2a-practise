# Spec review: phase 1 (a2a-practise @ 1adbb83)

Reviewer: adversarial subagent (Opus), 2026-12-22. Scope: `specs/phases/01-tap-and-first-message/*`. Contract: the constitution, the phase 0 specs, the pinned A2A spec; buildable by Sonnet-medium with no questions, checks that can fail, real stop points, true facts, smallest thing that meets the roadmap.

**What I ran** (scratch only; no gate, no suite): the lesson's calls and eight more against the real agent; my own literal build of D1-D4 (about 45 lines), driven by scripted clients and agents and by the real agent; 17 made-up traces through the author's draft of D5; the author's drafts of G7, G8 and G9 on bad input. "Draft" below means those throwaway files; the repo has no phase 1 code yet.

**Counts:** 0 blocker, 7 major, 10 minor.

## Major

**M1. A client that leaves is recorded as the agent leaving (D3, D5, C7).** D3 says `lost` means "that side finished, or its connection failed", and does not say whose failure a failed *write* is. In a copy loop named after the side it reads, a write error takes the reader's name. A client closed in mid-stream with unread data, 20 runs: the first `end` or `lost` record named the agent in 15. So `stream cut by client` would read `cut by agent`. C7 cannot see it: its traces are made up.
*Fix (D3, under the table):* "An end or an error while reading names the side that was read. An error while writing names the side that was written to. The first `end` or `lost` of a connection therefore says who left." (Tried: 20 of 20 right.)
*Test (C3):* `LeaveTest::test_client_reset_names_the_client`: the agent streams without a pause, and the client closes with data unread.

**M2. C2's and C4's order checks miss the very mutations their rows name; this is phase 0's M2 again.** Tests that start the tap as a process race against it:
- "record after forwarding": a test that reads the trace as soon as the bytes arrive caught it in 2 of 20 runs;
- "print the ready line before listening": a test that connects on the ready line caught it in 4 of 20. C4 names only `test_ready_line_after_accept`, the method that phase 0 had to supplement.

*Fix (validation, before the C table):* "Order claims are tested in the test's own process, by what is called and not by when. `test_segment_is_recorded_before_it_is_forwarded` gives the relay a trace and a writer that append to one list, which must read record, write, record, write. `test_ready_line_waits_for_listen` gives the tap a stdout whose `write` connects to the port." Add `tests/test_tap.py::LifecycleTest::test_ready_line_waits_for_listen` to C4.

**M3. "Explained frame by frame" has no check that can fail.** The roadmap asks for it, the Objective promises "the spec clause that explains each one", and E lists "a frame the lesson records has no note". But C12 checks only that three files exist, D8 never says that the lesson runs `labtap.show --notes`, `labtap.check` or `labtap.answers`, and G8 accepts a note with no citation. A lesson that never opens its walkthrough passes every gate. D6 ("a repeated label prints it once") and C10 ("printed under every frame with its label") also contradict each other.
*Fix (D8, after step 3):* "**Read the trace** has three `run` blocks on `runs/lesson-01.jsonl`: `labtap.show --notes docs/walkthrough/01-first-message.md`, `labtap.show --mermaid`, `labtap.check`. **Check yourself** ends with a `run` block of `labtap.answers`." *(D10, first bullet, add)* "G8 fails on a `##` section under `docs/walkthrough/` with no citation." *(C10)* "A note is printed under the first frame with its label".
*Test (C12):* `tests/test_lessons.py::LessonsTest::test_lesson_01_shows_notes_check_and_answers` looks for the four commands in `run` blocks (structure, not prose). *(C13)* `test_note_without_citation_fails`.

**M4. G9 and G8 skip what they do not recognise.** A lesson with an unmarked `sh` fence holding a wrong command, a `<!--run-->` marker without spaces and a marked `bash` fence, all three failing commands, gave `block 1 ok`, exit 0. G8's draft passed `` `specs:docs/none.md` "no such thing" `` and a path with no root. E says "a lesson block is not run by G9", and nothing detects it.
*Fix (D12, first bullet, add):* "Every `sh`, `bash`, `shell` or `console` fence in a lesson needs a marker directly before it: `run`, `run: background`, or `not run: <reason>`. Any other fence of these kinds, any comment that starts like a marker but is not one, and a lesson with no `run` block all fail." *(D11)* "It also fails on a backticked `word:path` before a quoted text when `word` is not one of the four roots."
*Test:* C14 `test_unmarked_block_fails`; C13's `test_bad_citations_fail` gets the unknown root.

**M5. D4 leaves the start and stop order open, and the natural order does harm.** All reproduced:
- *Trace first, port second* (the draft's order): a second start of the same command says "address already in use", and has already emptied the running tap's trace (257 bytes to 0; the next record then lands after 257 NUL bytes). G9 running the lesson while the learner's tap is up would do the same.
- *Signal handlers after the child:* SIGINT in the first second gives a traceback and leaves the agent running.
- *Bind, then listen after the agent is ready:* two taps started together on one port both bind; the loser fails about a second later with a traceback, and its agent stays.
- *"Close open connections, write `stop`":* in 16 stops, closing gave `end` and `lost` records in varying order, so a stream that the tap cut is labelled `cut by agent` or `cut by client`, and `cut by tap` may never appear.
- SIGKILL leaves the agent running. The specified tests will do that if they stop the tap as `tests/launcher.py` stops the agent (`kill()`).

*Fix (D4, replace the SIGINT bullet's first sentence):* "Start, in this order: signal handlers, bind, agent, trace file with its `start` record, listen, ready line. A port that is busy at bind gives one line and exit 1 and leaves an existing trace alone; one that is busy at listen also stops the agent. Stop, in this order: write `stop` and record nothing after it, close the connections, stop the agent, exit 0. However the tap ends, a `finally` stops the agent. SIGKILL cannot be handled and leaves the agent running (accepted), so tests stop the tap with SIGTERM."
*Test:* C4 `test_busy_port_leaves_an_existing_trace_alone`; C6 `test_signal_while_the_agent_starts_leaves_no_agent`; C7 `test_stop_cuts_a_stream_by_the_tap`.

**M6. D5 has no label for four common cases, and the lesson meets the first every time.** The tap is still running when the learner reads the trace, so there is no `stop`; D5 does not say what an unfinished exchange is. Through the draft: a request whose connection closed with no reply gave h11's internal message as an `unparsed` frame; a reply cut short gave the same; an `unreachable` connection gives no frame at all, so the viewer shows nothing for it; a trace whose last line is half written (a crash, a full disk) raised `JSONDecodeError`.
*Fix (D5, after the label list):* "Also: `<op> reply cut by <client, agent or tap>`; `<op> no reply` when the connection ended first; `no connection to the agent` for `unreachable`. An exchange still open where the trace ends has only the frames it has. A trace with no `stop` is normal (the tap is running, or was killed); if its last line is incomplete, that line is ignored and the viewer says so in one line. An early end of a message is a cut, not `unparsed`. Each of two h11 connections reads one side and is told the other side's events, so HEAD and replies with no length read right."
*Test (C7):* `test_unfinished_exchanges_have_labels`, `test_incomplete_last_line_is_ignored`. (With both connections told, the draft read these rightly: HEAD, pipelining, a reply before the request's end, 100-continue, a half-closed client, `Connection: close` with no length, comments, multi-line data, a CRLF split between segments.)

**M7. D13's way out is not closed, and the size estimate is not supported.**
- *The order of the close.* Step 7 has "a green CI run of `main`, Result, tag". While the Status is `open`, that run is green with checks missing: the draft on this branch gives "pending 60, failing 0". `closed` comes after the run that the Result cites, so D13's sentence "the close needs a green CI run of `main` at or after it" is not what step 7 does.
- *A Status never written.* "The next phase's folder makes this one strict" covers its checks, not its Status: phase 0 is `open` today and passes. The last phase built stays lenient for good. The draft also takes the first of two Status lines.
- *Size.* The C rows name 57 new test methods. Phase 0 has 983 lines for 41 (24 each), so expect 1,100 to 1,400 lines of tests, not 500, and about 2,200 in all: more than phase 0's 1,900, which took about 7 hours. R23 decided against a split on the 1,400 figure.

*Fix (D13, add):* "Exactly one Status line must exist. G7 also fails if an earlier phase is not `closed`; the roadmap already requires that before a phase starts." *(step 7)* "…owner check; commit `- Status: closed`; a green CI run of `main` on that commit, with nothing pending; a commit that cites the run; tag `lesson-01`." *(E)* "or the cited run's commit does not say `- Status: closed`". *(Size)* "about 700 lines of code, 1,200 of tests, 300 of lesson text", with `--markdown` cut now (m1); tell the owner that R23's figure changes. If usage passes 60% before step 5, stop and ask for a split after step 4.
*Test (C15):* `test_earlier_phase_must_be_closed`, `test_two_status_lines_fail`.

## Minor

- **m1** `--markdown` meets no exit criterion (the spec says so itself). *Fix:* move it to the backlog; drop `test_markdown_holds_every_frame` and "and from `--markdown` in a preview" from J3.
- **m2** Step 5 is not green as written: C13's `test_repository_passes` runs in G3, and D11 fails with "no citation at all" until step 6 writes `docs/`. *Fix (step 5):* "`test_repository_passes` is written in step 6."
- **m3** D8 cuts the §3.6.1 sentence just before its exception, "(except for 0.3 Clients - 0.3 will be assumed for empty header)". Leaving the header out is legal for a 0.3 client. *Fix:* "The client broke §3.6.1: … The same sentence exempts 0.3 clients (`spec:docs/specification.md` "0.3 will be assumed for empty header"). This request is a 1.0 one (`SendMessage`, not 0.3's `message/send`), so the missing header is the client's mistake." J2 asks about exactly this.
- **m4** The Predict questions give the surprise away ("its error code", "which version the agent assumed"), and `-32009` cannot be guessed. Nothing introduces JSON-RPC, or why the `messageId` starts with `tck-`. *Fix (D10):* "Predict asks: where will a client post; does step 2 succeed; what HTTP status does it get; what does step 3 return. The error code and the assumed version are asked in Check yourself." *(D8)* "Before Predict, five lines at most: a JSON-RPC request and its two kinds of reply, and that the `messageId` prefix picks the agent's behaviour." Say too that `value` is compared for equality, so the version's evidence is the whole error message.
- **m5** D7 passes useless traces. A JSON-RPC body posted to `/foo` gets a plain-text 404, and the draft says `check: ok`. By reading: one call sent straight to the tap also hides a card that names the agent. *Fix:* "…a JSON-RPC request whose reply or stream holds a `result` or an `error`, and no recorded card names a URL other than the tap's."
- **m6** Recorded is not always delivered. SIGTERM with a slow client: 2,818,048 bytes in the trace, 2,720,256 at the client. *Fix (D2, Not kept):* "At a stop, the last segments may be in the trace and not have reached the other side."
- **m7** Details that a literal build gets wrong: an existing 0644 trace keeps its mode (D3 says 0600; C5's test would use a new file); h11 accepts an ESC byte in a header value, and D6 escapes only bodies; `ms` has no unit of precision. *Fix:* "an existing file is removed first, unless it is a device"; "everything the viewer prints from the wire has control and non-ASCII characters escaped"; "`ms` has three decimals".
- **m8** The viewer's body-bytes column is not constant: the timestamp drops trailing zeros (`.123456Z`, `.123Z`), so about 1 Task reply in 1,000 is shorter. *Fix (D12):* "`ms` and the size of a reply that holds a timestamp are written `…`."
- **m9** Fixed ports are right (outside the ephemeral range, and what the learner types), but G9 fails while the learner's tap is up (reproduced), so also when two worktrees run gates at once, and it replaces the learner's `runs/lesson-01.jsonl`. *Fix (D12):* "The README and the lesson's end say: stop the tap before running the gate. Parallel gates take the shared lock." G9 itself is cheap: six blocks took 2.5 s.
- **m10** The build order forgets: `labtap` in mypy's `files` (else G2 checks it only through imports); `tests.test_tap_e2e` in `gate.sh`'s `e2e` list; in `tech-stack.md`, the h11 row (step 3) and the Citations law (R28); phase 2's exit in `roadmap.md` (R27); the README's "ends with `gate: all passed`". Also, D5's "Labels hold no id" is false for a path such as `/tasks/<uuid>` (phase 4). *Fix:* add them to steps 2, 3 and 6, and "(an HTTP+JSON path may; phase 4 decides)".

## Verified, no defect

- Every quoted output in D8 and D9, `-32006`, HTTP 200 throughout, `/?A2A-Version=1.0` still `-32009`, no compression, CRLF in SSE. All five of the spec's quoted citations occur exactly once. h11 is 0.16.0 in `uv.lock`; the sister repo's proxy is 764 lines.
- A Message-only executor returns a `message` result, unary and streamed. D9's move of the Message reply to phase 2 is sound.
- Two recordings of the lesson's calls and a stream gave the same 15 labels. With `--agent --port 0` the card names the tap.
- The design (a raw relay, frames parsed afterwards) is the simplest that keeps bytes unchanged. Both stop points can fire and are worth keeping.
- G9's draft on a six-block lesson: all blocks matched, three background programs exited 0.

Aside for phase 4: SDK 1.4.1 compares only the major version. `A2A-Version: 1.7` got a Task, though §3.6.2 matches `Major.Minor`.

## Not covered

CI behaviour; mermaid rendering of the labels (J3 does it); IPv6; `labtap` under load; the register rows' wording beyond R23, R27 and R28; whether the 5-hour *usage* window (not clock time) holds, which phase 0's log cannot settle.

## Resolution

All 17 are folded into the draft spec on `phase-01-spec`; none was rejected. D numbers are in
`requirements.md`, C rows in `validation.md`, both under `specs/phases/01-tap-and-first-message/`.

- **M1** D3 says which side an `end` or `lost` names; C3 has the reset test.
- **M2** `validation.md` says how order claims are tested; C4 has `test_ready_line_waits_for_listen`.
- **M3** D8 names the four `run` blocks and C12 looks for them; G8 fails on a note with no citation
  (D10, D11, C13); D6 and C10 now agree: under the first frame with the label.
- **M4** D12 and C14: every shell fence needs a marker. D11 and C13: an unknown root fails.
- **M5** D4 fixes the start and stop order; tests in C4, C6 and C7. C4 also checks that `stop` is the
  last record.
- **M6** D5 has the missing labels, plus `request cut by`, which the same rule needs; tests in C7.
- **M7** D13, step 7 and E: exactly one Status line, earlier phases `closed`, and `closed` committed
  before the cited run. The size is restated. No split: R24 replaces R23's figure and says why.
- **m1** `--markdown` is in the roadmap's backlog.
- **m2** Step 5 leaves `test_repository_passes` to step 6.
- **m3** D8 quotes the exemption for 0.3 clients.
- **m4** D8 has the short introduction; D10 has the new questions and compares values for equality.
- **m5** D7 needs a `result` or an `error`, and no card that names another URL; two tests in C11.
- **m6** D2, "Not kept".
- **m7** D3 (existing file, `ms`) and D6 (escaping); C5 and C9.
- **m8** D12: `ms` and the size of a reply with a timestamp are written `…`.
- **m9** D8 and D12: stop the tap before the gate; parallel gates take the shared lock.
- **m10** Build steps 1, 3 and 6 name the files. The files that several steps share are all in step
  1, so that steps can run in parallel. D5 has the note on paths that hold an id.
