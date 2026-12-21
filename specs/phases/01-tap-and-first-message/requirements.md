# Phase 1 — Tap, viewer, the card and one message: requirements

Facts were read on 2026-12-22 from the pins in `tech-stack.md`. Those marked *(run)* were reproduced
that day with throwaway code against the real reference agent. The spec review,
`audits/spec-review-phase-01.md`, is folded in.

## Objective

A learner starts one command, sends three `curl` requests, and reads back every byte that crossed
the wire, frame by frame, with the spec clause that explains each one.

## Scope

In: the tap (D1-D4), frames and labels (D5), the viewer (D6), the trace check (D7), lesson 01 with
its walkthrough and answers (D8-D10), gates G8 and G9 (D11, D12), the G7 change (D13). Out: other
task states (phase 2); a streaming lesson, push and the raw client (phase 3); HTTP+JSON, gRPC and
other version experiments (phase 4: `/?A2A-Version=1.0` still gets `-32009` *(run)*, though §3.6.1
allows it and §9.2 asks for a header); an HTML viewer and `--markdown` output (backlog).

A **segment** is the bytes one read of a socket returned. A **frame** is what the learner reads: one
request, one reply, or one event of a stream. A **label** is a frame's name (D5).

### D1 — The tap relays raw bytes and does not understand them
`python -m labtap --port <p> --trace <file> (--agent | --to http://127.0.0.1:<port>)`, a new package
`labtap/`. The relay uses the standard library only (`asyncio`). For each client connection it opens
one to the agent and copies each segment to the other side, both ways, until both sides have ended.
It takes a listener, an upstream and a trace, so phase 3 can add a second pair; one is built now.

*Reason:* a tap that never parses HTTP cannot change, delay or drop what it does not understand.
*Rejected:* an HTTP proxy (it rebuilds hop-by-hop headers, chunking and `Host`, so "unchanged" needs
exceptions; the sister repo's took 764 lines); mitmproxy (large, and hides the mechanism); parsing
inside the tap (a parser fault could stop the recording). *Cost accepted:* reading the trace needs
D5. *Source:* A1; roadmap phase 1.

### D2 — What "bytes unchanged" means
For each connection and direction, the bytes the receiver reads equal the bytes the sender wrote:
start line, header order, case and spacing, `Host`, `Content-Length`, chunk framing, trailers and
compressed bodies. The tap adds no header and writes no byte of its own.
- `Host` therefore names the tap's port. The agent accepts it *(run)*.
- **Not kept:** segment sizes, timing, the source port, and whether a connection ended by FIN or
  RST. At a stop, the last segments may be in the trace and not have reached the other side.
- **No buffering:** a segment is passed on before the next is read. A fake agent that sends event 2
  only once the client holds event 1 completes *(run)*.
- **A side that leaves:** its end is passed on. Client gone in mid-stream: the agent sees the end.
  Agent gone in mid-stream: the client sees a cut stream *(run, both)*.
- **Agent unreachable:** the client's connection closes with no reply *(run)*. The tap invents no
  502: the trace holds only what the two sides said. *Source:* roadmap phase 1.

### D3 — The trace: one JSON object per line
Every record has `seq` (from 0), `ms` (since the tap started, monotonic, three decimals) and `kind`:

| kind | other fields | meaning |
| --- | --- | --- |
| `start` | `format` (1), `time` (UTC), `listen`, `to` | first record; the two URLs |
| `open` | `conn` (from 0) | a client connected |
| `data` | `conn`, `from` (`client` or `agent`), `bytes` | one segment |
| `end`, `lost` | `conn`, `from`, and `error` for `lost` | that side finished, or its connection failed |
| `unreachable` | `conn`, `error` | no connection to the agent |
| `stop` | none | last record of a clean stop |
- An end or an error while reading names the side that was read. An error while writing names the
  side that was written to. The first `end` or `lost` of a connection therefore says who left.
- `bytes` is the segment decoded as Latin-1; the file uses ASCII escapes. Every byte survives, HTTP
  stays readable, and no odd character splits a line.
- A segment is recorded and flushed before it is forwarded, so a cause comes before its effect.
- The file has mode 0600 and missing parent folders are made. An existing file is removed first,
  unless it is a device. Lessons write in `runs/`.
- If a write fails, the tap prints one `labtap:` line, stops recording, keeps forwarding *(run, with
  `/dev/full`)*, and exits 1 when stopped.

*Rejected:* base64 (not readable); a file per connection (loses the order). *Source:* the sister
repo's tap review.

### D4 — Start, stop, and pointing the card at the tap
- It listens on 127.0.0.1 only, and `--to` accepts only a `127.0.0.1` URL. `--port 0` picks a free
  port. The ready line is `ready http://127.0.0.1:<port>`, and stdout holds nothing else.
- `--agent` starts `python -m labagent --port 0 --public-url <tap URL>` as a child and relays to it
  *(run)*, so the card names the tap even with `--port 0`. The tap waits at most 30 s for the
  child's ready line, and a signal ends that wait. The child's stderr goes to `<trace>.agent.log`.
- **Start, in this order:** signal handlers, bind, agent, trace file with its `start` record,
  listen, ready line. A port that is busy at bind gives one line and exit 1 and leaves an existing
  trace alone; one that is busy at listen also stops the agent.
- **Stop** on SIGINT or SIGTERM, **in this order:** write `stop` and record nothing after it, close
  the connections, stop the agent, exit 0 (1 if recording failed, D3).
- However the tap ends, a `finally` stops the agent. SIGKILL cannot be handled and leaves the agent
  running (accepted), so tests stop the tap with SIGTERM.
- The child stays in the tap's process group, so Ctrl-C reaches both. A child that exits 0 was
  signalled too, and stops the tap normally; any other exit gives one line and exit 1.

*Reason:* the tap needs the agent's port, and the card needs the tap's. *Rejected:* rewriting the
card in flight (breaks D2). *Source:* phase 0 D2.

### D5 — Frames and labels are worked out from the trace, afterwards
`labtap/frames.py` replays the segments in order through `h11`, an HTTP/1.1 parser that does no I/O.
Each of two `h11` connections reads one side and is told the other side's events, so HEAD and
replies with no length read right. A frame's time is that of the segment that completed it. `h11`
0.16.0 is already in `uv.lock` through uvicorn; it becomes a direct dependency. Labels hold no id,
date, port or message text (an HTTP+JSON path may hold an id; phase 4 decides):
- `card request` and `card reply HTTP <status>`, for a GET of `/.well-known/agent-card.json`
- `<op> request A2A-Version=<value>`, or `<op> request no A2A-Version` (from the header only)
- `<op> reply <outcome>`; `<op> stream start`; `<op> event <outcome>`; `<op> stream end`
- `<op> request`, `<op> reply` or `<op> stream`, then ` cut by <client, agent or tap>`
- `<op> no reply`, when the connection ended or the tap stopped before a reply began
- `no connection to the agent`, for `unreachable`

`<op>` is the JSON-RPC `method`, or else the HTTP method and path. `<outcome>` is `error <code>`; or
the key inside `result` with its `status.state` if it has one (`task TASK_STATE_COMPLETED`,
`message`); or else `HTTP <status>` for a reply and `other data` for an event. Characters outside
`A-Z a-z 0-9 space . _ = / + -` become `?`, and a label stops at 80.
- An early end of a message is a cut, not `unparsed`. `cut by tap` means that `stop` came first.
- An exchange still open where the trace ends has only the frames it has. A trace with no `stop` is
  normal (the tap is running, or was killed). If its last line is incomplete, that line is ignored
  and the viewer says so in one line on stderr.
- SSE: this agent ends lines with CRLF *(run)*; all three line endings are accepted, an event may
  span segments, and one with no data has the outcome `no data`.
- `1xx` replies are skipped. A body with a `Content-Encoding` is not decoded, and its outcome is the
  HTTP status. This agent never compresses, even when asked *(run)*.
- Bytes that `h11` rejects give one `unparsed` frame with the reason; other connections still read.

Two recordings of the same calls gave the same labels *(run)*. *Rejected:* our own HTTP parser;
numbers as anchors for notes (one extra `curl` shifts them all). *Source:* roadmap phase 1.

### D6 — The viewer
`python -m labtap.show <trace>` prints one line per frame: number, `ms`, sender, label, body bytes,
connection. Everything it prints from the wire has control and non-ASCII characters escaped. A file
that is not a trace gives one line and exit 2.
- `--full`: under each line, the start line and headers as sent, then the body (JSON indented).
- `--notes <file>`: a `## <label>` heading in the notes file starts the note for that label. The
  note is printed under the first frame with the label, and counts for all of them. The last line is
  `frames: <n>; without a note: <n>; notes not used: <labels or none>`. Exit 1 if a frame's label
  has no note or two headings are the same.
- `--mermaid`: only a sequence diagram, one arrow per frame, between `Client` and `Agent`.

*Source:* roadmap phase 1.

### D7 — A trace that holds only the card fetch fails a check
`python -m labtap.check <trace>` prints `check: ok`, or one line and exit 1. It passes only if the
trace holds a JSON-RPC request whose reply or stream holds a `result` or an `error`, no recorded
card names a URL other than the tap's, and there is no `unparsed` frame. With only the card it
prints both URLs: `check: only the card fetch was recorded; the card sends clients to <url>, and
this tap is <url>`. *Reason:* if the card names the agent, the rest goes round the tap, and the
recording looks fine. *Source:* roadmap phase 1.

### D8 — Lesson 01 with curl
`docs/lessons/01-first-message.md`: Goal, Predict, Run, Read the trace, Read the source,
Experiments, Check yourself. At most five lines before Predict say what a JSON-RPC request and its
two kinds of reply are, and that the start of the `messageId` picks the agent's behaviour. **Run**
starts `labtap --port 9998 --agent --trace runs/lesson-01.jsonl` in one terminal, and the rest goes
in a second:

1. Fetch the card. Its URL is the tap's.
2. `SendMessage` (`messageId` `tck-complete-task-1`) with no `A2A-Version`. HTTP 200, and *(run)*
   `{"error":{"code":-32009,"message":"A2A version '0.3' is not supported by this handler. Expected
   version '1.0'.","data":[…]},"id":1,"jsonrpc":"2.0"}`.
3. The same with `A2A-Version: 1.0`. HTTP 200, and *(run)*
   `{"result":{"task":{"id":"…","contextId":"…","status":{"state":"TASK_STATE_COMPLETED",…`.

**Read the trace** has three `run` blocks on `runs/lesson-01.jsonl`: `labtap.show --notes
docs/walkthrough/01-first-message.md`, `labtap.show --mermaid`, `labtap.check`. **Check yourself**
ends with a `run` block of `labtap.answers`, and then says to stop the tap before running the gate.

**Step 2 is the agent obeying the spec, not breaking it.** §3.6.2 has two rules:
`spec:docs/specification.md` "Agents MUST interpret empty value as 0.3 version." and
`spec:docs/specification.md` "If the version is not supported by the interface, agents MUST return"
a `VersionNotSupportedError`. This agent offers only 1.0, so `-32009` is right, and its message
shows it assumed 0.3 (`sdk:utils/version_validator.py` "return constants.PROTOCOL_VERSION_0_3"). The
client broke §3.6.1: `spec:docs/specification.md` "Clients MUST send the `A2A-Version` header with
each request". The same sentence exempts 0.3 clients (`spec:docs/specification.md` "0.3 will be
assumed for empty header"). This request is a 1.0 one (`SendMessage`, not 0.3's `message/send`), so
the missing header is the client's mistake. The status is 200 because JSON-RPC carries the error in
the body.

Experiments:
- **The card bypasses the tap.** `labagent --port 9996` with no `--public-url`, and `labtap --port
  9997 --to` it. Follow the card's URL: D7's check fails and names both URLs *(run)*.
- **The other kind of reply** (D9). *Source:* roadmap phase 1; R2.

### D9 — Lesson 01 shows a Task reply, and says it cannot show a Message
`SendMessage` returns a Task or a Message (`spec:specification/a2a.proto` "message
SendMessageResponse {"). The lesson cites that, sends `tck-message-response`, and shows what really
comes back: `-32006` (R18). A real Message reply moves to phase 2. *Reason:* phase 2 already needs a
small lab executor for `rejected` (R21), and it can also answer with a Message: an executor that
sends only a Message works on SDK 1.4.1 *(run)*. *Rejected:* a printed example (nothing would check
it). *Source:* R18, R21.

### D10 — Walkthrough and answers
- `docs/walkthrough/01-first-message.md` is the notes file for D6, one note per label the lesson
  records: what the frame is, the fields that matter, and the clause as a citation (D11). G8 fails
  on a `##` section under `docs/walkthrough/` with no citation.
- `docs/lessons/01-first-message.answers.json` lists `id`, `question`, `answer` and `evidence`: a
  frame `label`, `at` (`status`, or a JSON pointer into the body) and the `value`, compared for
  equality. The lesson shows the same ids and questions, without answers.
- `python -m labtap.answers <answers> <trace>` prints each question, its answer and the value in the
  learner's own trace. Exit 1 if a value differs or a label is missing.

**Predict** asks: where will a client post; does step 2 succeed (evidence: `/error/data/0/reason` is
`VERSION_NOT_SUPPORTED`); what HTTP status does it get; what does step 3 return. **Check yourself**
asks step 2's error code, and which version the agent assumed (evidence: the whole error message).
*Source:* tech-stack laws.

### D11 — G8: citations resolve
A citation is `` `root:path` "fragment" ``. Roots: `spec`, `tck` (submodules), `sdk` (the installed
`a2a` package), `lab` (this repo). `python -m tools.citations` reads `README.md`, `docs/`, and the
strings of the answers files. It fails when:
- the file does not exist or lies outside its root, or the fragment does not occur **exactly once**
  (white space runs count as one space);
- a backticked `root:path` has no fragment, or a backticked `word:path` stands before a quoted text
  and `word` is not one of the four roots;
- a walkthrough section has no citation (D10), or there is no citation at all.

`--list` prints each with its current line. Documents hold no line numbers, so no re-anchor tool is
needed. *Source:* tech-stack laws.

### D12 — G9: lesson blocks print what the lesson says
`python -m tools.lessons` runs every `docs/lessons/*.md` from the repo root, top to bottom.
- Every `sh`, `bash`, `shell` or `console` fence in a lesson needs a marker directly before it:
  `<!-- run -->`, `<!-- run: background -->` or `<!-- not run: <reason> -->`. The two `run` markers
  take a `sh` fence only. An unmarked fence of these kinds, a comment that starts like a marker but
  is not one, and a lesson with no `run` block all fail.
- `<!-- expect -->` before the `text` or `mermaid` fence right after a `run` block holds its whole
  stdout. A `run` block with no `expect` fails, and so does an `expect` anywhere else.
- A background program stays up: its first line must match, and at the end it gets SIGINT and must
  exit 0.
- The match is complete, line by line. `…` stands for any text inside a line; a line of only `…`
  stands for any lines; an `expect` of only `…` fails. In a lesson, `ms` and the size of a reply
  that holds a timestamp are written `…`, because both vary.
- Blocks run under `bash -eo pipefail`, each in its own process group, for at most 60 s; whatever is
  left is killed. No lesson at all fails, and so do questions that differ from the answers file.

A six-block draft of lesson 01 passed *(run)*. Ports 9996-9998 are used as written, so G9 fails
while the learner's tap is up, and shows the program's own line. It also replaces the learner's
`runs/lesson-01.jsonl`. So the README and the lesson's end say: stop the tap before running the
gate. Parallel gates take the shared lock. *Source:* tech-stack gates.

### D13 — G7 accepts a spec whose code is not written yet
G7 fails on this file's C rows today, because their tests do not exist. The rule becomes:
- Exactly one `- Status:` line must exist in each `validation.md`, saying `open` or `closed`.
- Only for the **highest-numbered** phase, and only while it is `open`, a missing check is printed
  as `pending` and does not fail. A row that names nothing, or has a bad ID, always fails.
- Every earlier phase must be `closed`, and all its checks must exist. The roadmap already requires
  that before a phase starts.
- With checks pending, the gate's last line is `gate: all passed; <n> checks pending in <phase>`.

**So phase 1's build starts only after phase 0's Status is `closed`: until then this rule fails.**

*Why it is not a loophole:* writing `closed` makes G7 strict in that commit, and a close needs a
green CI run of `main` on it (step 7). If someone forgets, the next phase's folder turns G7 red.
*Source:* R1, R15, R16.

## Build order

Sonnet-medium agents build, test first. The gate passes at the end of every step.

1. After phase 0 is `closed`: D13 (C15), and the README's words on the gate's last line. Also the
   files that later steps share: an empty `labtap/` package, `labtap` in mypy's `files`, `h11` in
   `pyproject.toml` and `uv.lock`, and its `tech-stack.md` row. The branch is red on G7 until this
   is done, so the approved spec and step 1 reach `main` together.
2. The relay: D1-D3, and D4 with `--to` (C1-C5).
3. The frames: D5 and D7 on made-up traces (C7, C11). Then `--agent` and the real recordings (C6,
   C8); `tests.test_tap_e2e` joins the `e2e` list in `gate.sh`. **Stop point:** two recordings of
   the lesson's calls give different labels, or the real agent's bytes arrive changed.
4. The readers of frames: D6 (C9, C10) and `labtap.answers` (C12's `AnswersTest`).
5. The gate tools: D11 (C13) and D12 (C14), on made-up files. C13's `test_repository_passes` is
   written in step 6.
6. The texts of D8-D10 and the rest of C12 and C13; G8 and G9 in `gate.sh`; `README.md` (status,
   `curl`, a link to the lesson, stopping the tap); in `tech-stack.md` the gates and the citation
   law (R28); in `roadmap.md` the terms, and phase 2's exit (R27). **Stop point:** real output
   contradicts a fact marked *(run)*. Report it; do not reword the lesson around it.
7. Seen-to-fail lines, review round, learner walk, owner check. Then commit `- Status: closed`; get
   a green CI run of `main` on that commit, with nothing pending; commit the run's ID to the Result;
   tag `lesson-01`.

**In parallel.** After step 1 four tracks share no file and can go to separate agents, each in its
own worktree: the relay (step 2); the frames and check on made-up traces (step 3, first half; needs
only D3's table); G8 and G9 (step 5, one agent each; they need only D11 and D12). Step 4 needs the
frames. The second half of step 3 needs the relay and the frames. Step 6 needs everything. A track
runs its own tests, ruff and mypy; the whole gate runs after each merge. All heavy runs take one
shared `flock`.

**Size:** about 700 lines of code, 1,200 of tests and 300 of lesson text, more than phase 0's 1,900.
The C rows name 69 test methods; at phase 0's 24 lines each, the tests would reach 1,650. No split
is proposed; R24 gives the evidence. If 5-hour usage passes 60% before steps 1-4 are done, stop and
ask the owner for a split after step 4. Nothing is deferred (R7).

**Stop condition:** a stop point above, or a lesson that cannot run as written in a clean clone.

## Proposed register rows

None is in force until the owner approves.

| Id | Decision |
| --- | --- |
| R24 | Owner approves this spec; phase 1 may be built once phase 0 is closed. Replaces R23's figure of 1,400 lines for phase 1 with about 2,200, or 2,650 if tests run as long as phase 0's (the review counted them). Still not split: on 2026-12-22 phase 0's fixes and learner walk, this draft and its review together moved the 5-hour window from 11% to 19%. At 60% before steps 1-4 are done, the owner is asked for a split. |
| R25 | The tap relays raw bytes; frames are parsed afterwards with `h11` 0.16.0, now a direct dependency (new `tech-stack.md` row). |
| R26 | G7 lists missing checks as pending for the highest-numbered phase while its Status is `open`, and fails if an earlier phase is not `closed` (D13). Amends phase 0 D4. |
| R27 | The Message reply moves to phase 2, with one lab executor for it and for `rejected`; the TCK's executor stays unchanged. Settles R18's question; amends R3 and phase 2's exit. |
| R28 | G8 and G9 as in D11 and D12. A citation has a unique fragment and no line number, so there is no re-anchor tool. Amends the citation law. |
