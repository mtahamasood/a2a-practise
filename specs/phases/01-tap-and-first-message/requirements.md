# Phase 1 — Tap, viewer, the card and one message: requirements

Facts were read on 2026-12-22 from the pins in `tech-stack.md`. Those marked *(run)* were reproduced
that day with throwaway code against the real reference agent; none of it is kept.

## Objective

A learner starts one command, sends three `curl` requests, and reads back every byte that crossed
the wire, frame by frame, with the spec clause that explains each one.

## Scope

In: the tap (D1-D4), frames and labels (D5), the viewer (D6), the trace check (D7), lesson 01 with
its walkthrough and answers (D8-D10), gates G8 and G9 (D11, D12), the G7 change (D13). Out: other
task states (phase 2); a streaming lesson, push and the raw client (phase 3); HTTP+JSON, gRPC and
other version experiments (phase 4: `/?A2A-Version=1.0` still gets `-32009` *(run)*, though §3.6.1
allows it and §9.2 asks for a header); an HTML viewer (backlog).

A **segment** is the bytes one read of a socket returned. A **frame** is what the learner reads: one
request, one reply, or one event of a stream. A **label** is a frame's name (D5).

### D1 — The tap relays raw bytes and does not understand them
`python -m labtap --port <p> --trace <file> (--agent | --to http://127.0.0.1:<port>)`, a new package
`labtap/`, standard library only (`asyncio`). For each client connection it opens one to the agent
and copies each segment to the other side, both ways, until both sides have ended. The relay takes a
listener, an upstream and a trace, so phase 3 can run a second pair on one trace; only one is built
now.

*Reason:* a tap that never parses HTTP cannot change, delay or drop what it does not understand.
*Rejected:* an HTTP proxy (it rebuilds hop-by-hop headers, chunking and `Host`, so "unchanged" needs
exceptions; the sister repo's took 764 lines); mitmproxy (a large dependency that hides the
mechanism); parsing a copy inside the tap (a parser fault could stop the recording). *Cost
accepted:* the trace holds segments, not messages, so reading it needs D5. *Source:* A1; roadmap
phase 1.

### D2 — What "bytes unchanged" means
For each connection and direction, the bytes the receiver reads equal the bytes the sender wrote:
start line, header order, case and spacing, `Host`, `Content-Length`, chunk framing, trailers and
compressed bodies. The tap adds no header and writes no byte of its own.
- `Host` therefore names the tap's port. The agent accepts it *(run)*.
- **Not kept:** segment sizes, timing, the source port, and whether a connection ended by FIN or
  RST.
- **No buffering:** a segment is passed on before the next is read. A fake agent that sends event 2
  only once the client holds event 1 completes *(run)*.
- **A side that leaves:** its end is passed on. Client gone in mid-stream: the agent sees the end.
  Agent gone in mid-stream: the client sees a cut stream *(run, both)*.
- **Agent unreachable:** the client's connection closes with no reply *(run)*. The tap invents no
  502, because the trace must hold only what the two sides said.

A scripted client and agent checked both ends and the trace, byte for byte *(run)*. *Source:*
roadmap phase 1.

### D3 — The trace: one JSON object per line
Every record has `seq` (from 0), `ms` (since the tap started, monotonic) and `kind`:

| kind | other fields | meaning |
| --- | --- | --- |
| `start` | `format` (1), `time` (UTC), `listen`, `to` | first record; the two URLs |
| `open` | `conn` (from 0) | a client connected |
| `data` | `conn`, `from` (`client` or `agent`), `bytes` | one segment |
| `end`, `lost` | `conn`, `from`, and `error` for `lost` | that side finished, or its connection failed |
| `unreachable` | `conn`, `error` | no connection to the agent |
| `stop` | none | last record of a clean stop |

- `bytes` is the segment decoded as Latin-1; the file uses ASCII escapes. Every byte survives, HTTP
  stays readable, and no odd character splits a line.
- A segment is recorded and flushed before it is forwarded, so a cause comes before its effect.
- Mode 0600; missing parent folders are made; an existing file is replaced. Lessons write in
  `runs/`.
- If a write fails, the tap prints one `labtap:` line, stops recording, keeps forwarding *(run, with
  `/dev/full`)*, and exits 1 when stopped.

*Rejected:* base64 (not readable); a file per connection (loses the order between them). *Source:*
the sister repo's tap review (a recording fault stopped forwarding; U+2028 broke its viewer).

### D4 — Start, stop, and pointing the card at the tap
- It listens on 127.0.0.1 only, and `--to` accepts only a `127.0.0.1` URL. `--port 0` picks a free
  port; a busy port exits with one line, as the launcher does.
- `--agent` binds the tap's port, then starts `python -m labagent --port 0 --public-url <tap URL>`
  as a child, waits for its ready line (at most 30 s) and relays to it *(run)*. So the card names
  the tap even with `--port 0`. The child's stderr goes to `<trace>.agent.log`.
- Once it accepts connections it prints `ready http://127.0.0.1:<port>` and nothing else on stdout.
- SIGINT and SIGTERM close open connections, write `stop`, stop the child, and exit 0. The child
  stays in the tap's process group, so Ctrl-C reaches both. A child that exits with an error gives
  one line and exit 1; exit 0 means it was signalled too, and stops the tap normally.

*Reason:* the tap needs the agent's port, and the agent's card needs the tap's; one command settles
both. *Rejected:* rewriting the card in flight (breaks D2). *Source:* phase 0 D2.

### D5 — Frames and labels are worked out from the trace, afterwards
`labtap/frames.py` replays the segments in order through `h11`, an HTTP/1.1 parser that does no I/O.
A frame's time is that of the segment that completed it. `h11` 0.16.0 is already in `uv.lock`
through uvicorn; it becomes a direct dependency. Labels hold no id, date, port or message text:
- `card request` and `card reply HTTP <status>`, for a GET of `/.well-known/agent-card.json`
- `<op> request A2A-Version=<value>`, or `<op> request no A2A-Version` (from the header only)
- `<op> reply <outcome>`; `<op> stream start`; `<op> event <outcome>`; `<op> stream end`; `<op>
  stream cut by <client, agent or tap>`

`<op>` is the JSON-RPC `method`, or else the HTTP method and path. `<outcome>` is `error <code>`; or
the key inside `result` with its `status.state` if it has one (`task TASK_STATE_COMPLETED`,
`message`); or else `HTTP <status>` for a reply and `other data` for an event. Characters outside
`A-Z a-z 0-9 space . _ = / + -` become `?` and a label stops at 80, so text from the wire cannot
break a terminal or a diagram.
- SSE: this agent ends lines with CRLF *(run)*; all three line endings are accepted, an event may
  span segments, and one with no data has the outcome `no data`.
- `1xx` replies are skipped. A body with a `Content-Encoding` is not decoded, and its outcome is the
  HTTP status. This agent never compresses, even when asked *(run)*.
- Bytes that `h11` rejects give one `unparsed` frame with the reason; other connections still read.

Two recordings of the same calls gave the same labels, with new ids and dates *(run)*. *Rejected:*
our own HTTP parser; numbers as anchors for notes (one extra `curl` shifts them all). *Source:*
roadmap phase 1.

### D6 — The viewer
`python -m labtap.show <trace>` prints one line per frame: number, `ms`, sender, label, body bytes,
connection. Bodies print with ASCII escapes. A file that is not a trace gives one line and exit 2.
- `--full`: under each line, the start line and headers as sent, then the body (JSON indented).
- `--notes <file>`: under each line, its note. In a notes file a `## <label>` heading starts the
  note for every frame with that label; a repeated label prints it once. The last line is `frames:
  <n>; without a note: <n>; notes not used: <labels or none>`. Exit 1 if a frame has no note or two
  headings are the same.
- `--mermaid`: only a sequence diagram, one arrow per frame, between `Client` and `Agent`.
- `--markdown`: one document for any Markdown preview: the diagram in a fence, then each frame's
  headers, body and note.

*Source:* roadmap phase 1; domain nouns 3 and 9.

### D7 — A trace that holds only the card fetch fails a check
`python -m labtap.check <trace>` exits 1 unless the trace holds a JSON-RPC request with its reply or
stream, and no `unparsed` frame. With only the card it prints both URLs: `check: only the card fetch
was recorded; the card sends clients to <url>, and this tap is <url>`. *Reason:* clients follow the
card's URL. If it names the agent, the rest goes round the tap and the recording is empty but looks
fine. *Source:* roadmap phase 1.

### D8 — Lesson 01 with curl
`docs/lessons/01-first-message.md`: Goal, Predict, Run, Read the trace, Read the source,
Experiments, Check yourself. `labtap --port 9998 --agent --trace runs/lesson-01.jsonl` runs in one
terminal and the rest in a second:

1. Fetch the card. Its URL is the tap's.
2. `SendMessage` (`messageId` `tck-complete-task-1`) with no `A2A-Version`. HTTP 200, and *(run)*
   `{"error":{"code":-32009,"message":"A2A version '0.3' is not supported by this handler. Expected
   version '1.0'.","data":[…]},"id":1,"jsonrpc":"2.0"}`.
3. The same with `A2A-Version: 1.0`. HTTP 200, and *(run)*
   `{"result":{"task":{"id":"…","contextId":"…","status":{"state":"TASK_STATE_COMPLETED",…`.

**Step 2 is the agent obeying the spec, not breaking it.** Phase 0's note stops half way. §3.6.2 has
two rules: `spec:docs/specification.md` "Agents MUST interpret empty value as 0.3 version." and
`spec:docs/specification.md` "If the version is not supported by the interface, agents MUST return"
a `VersionNotSupportedError`. This agent offers only 1.0, so `-32009` is right, and its message
shows it assumed 0.3 (`sdk:utils/version_validator.py` "return constants.PROTOCOL_VERSION_0_3"). The
client broke §3.6.1: `spec:docs/specification.md` "Clients MUST send the `A2A-Version` header with
each request". The status is 200 because JSON-RPC carries the error in the body.

Experiments:
- **The card bypasses the tap.** `labagent --port 9996` with no `--public-url`, and `labtap --port
  9997 --to` it. Follow the card's URL: D7's check fails and names both URLs *(run)*.
- **The other kind of reply** (D9).

*Source:* roadmap phase 1; R2.

### D9 — Lesson 01 shows a Task reply, and says it cannot show a Message
`SendMessage` returns a Task or a Message (`spec:specification/a2a.proto` "message
SendMessageResponse {"). The lesson cites that, sends `tck-message-response`, and shows what really
comes back: `-32006` (R18). A real Message reply moves to phase 2. *Reason:* phase 2 already needs a
small lab executor for `rejected` (R21), and it can also answer with a Message: an executor that
sends only a Message works on SDK 1.4.1 *(run)*. *Rejected:* a printed example (nothing would check
it). *Source:* R18, R21.

### D10 — Walkthrough and answers
- `docs/walkthrough/01-first-message.md` is the notes file for D6, one note per label the lesson
  records: what the frame is, the fields that matter, and the clause as a citation (D11).
- `docs/lessons/01-first-message.answers.json` lists `id`, `question`, `answer` and `evidence`: a
  frame `label`, `at` (`status`, or a JSON pointer into the body) and the expected `value`. The
  lesson's Predict section shows the same ids and questions, without answers.
- `python -m labtap.answers <answers> <trace>` prints each question, its answer and the value in the
  learner's own trace. Exit 1 if a value differs or a label is missing.

Five questions: which URL a client will post to; step 2's HTTP status; its error code; which version
the agent assumed; what kind of reply step 3 gets, and in which state. *Source:* tech-stack laws.

### D11 — G8: citations resolve
A citation is `` `root:path` "fragment" ``. Roots: `spec`, `tck` (submodules), `sdk` (the installed
`a2a` package), `lab` (this repo). `python -m tools.citations` reads `README.md` and `docs/`, and
the strings of the answers files. It fails when the file does not exist or lies outside its root;
when the fragment does not occur **exactly once** (white space runs count as one space); when a
backticked `root:path` has no fragment; and when there is no citation at all. `--list` prints each
with its current line. No line number is written in a document, so no re-anchor tool is needed.
*Run:* 12 of the lesson's 13 planned fragments were unique; the rule caught the other. *Source:*
tech-stack laws.

### D12 — G9: lesson blocks print what the lesson says
`python -m tools.lessons` runs every `docs/lessons/*.md` from the repo root, top to bottom.
- `<!-- run -->` before a `sh` fence marks a block to run. `<!-- expect -->` before the `text` or
  `mermaid` fence right after it holds its whole stdout. A `run` block with no `expect` fails.
- `<!-- run: background -->` marks a program that stays up: its first line must match, and at the
  end it gets SIGINT and must exit 0.
- The match is complete, line by line. `…` stands for any text inside a line; a line of only `…`
  stands for any lines; an `expect` of only `…` fails.
- Blocks run under `bash -eo pipefail`, each in its own process group, for at most 60 s; whatever is
  left is killed. No lesson at all fails, and so do questions that differ from the answers file.

*Run:* a six-block draft of lesson 01 with three background programs passed. Ports 9996-9998 are
used as written; if one is busy, the gate shows the program's own line. *Rejected:* swapping ports
at run time (the gate would test a text the learner does not see). *Source:* tech-stack gates.

### D13 — G7 accepts a spec whose code is not written yet
G7 fails on this file's C rows today, because their tests do not exist. The rule becomes:
- Only for the **highest-numbered** phase, and only while its Result says exactly `- Status: open`,
  a missing check is printed as `pending` and does not fail. `gate.sh` ends with the pending count.
- Any other phase or status is strict. A row that names nothing, or has a bad ID, always fails.

*Why it is not a loophole:* writing `- Status: closed` makes G7 strict in that commit, and the close
needs a green CI run of `main` at or after it. If someone forgets, the next phase's folder makes
this one strict. *Run:* a draft of the rule gave no failure here, and one for every missing check
once the Status was `closed`. *Rejected:* a "planned" mark per row (easy to leave behind). *Source:*
R1, R15, R16.

## Build order

A Sonnet-medium agent builds, test first. The gate passes at the end of every step.

1. D13, on top of phase 0's final `check_claims.py` (C15). This branch is red on G7 until then, so
   the approved spec and step 1 reach `main` together.
2. D1-D3 and `--to` (C1-C5).
3. `--agent`, D5, D7 (C6-C8, C11). **Stop point:** two recordings of the lesson's calls give
   different labels, or the real agent's bytes do not arrive unchanged.
4. D6 (C9, C10).
5. D11 and D12, tested on made-up files (C13, C14). They join `gate.sh` in step 6, with the lesson.
6. D8-D10 (C12); `README.md` (status, `curl`, a link to the lesson), the gates in `tech-stack.md`,
   the terms in `roadmap.md`. **Stop point:** real output contradicts a fact marked *(run)*. Report
   it; do not reword the lesson around it.
7. Seen-to-fail lines, review round, learner walk, owner check, a green CI run of `main`, Result,
   tag `lesson-01`.

**Size:** about 600 lines of code, 500 of tests, 300 of lesson text. It should fit one 5-hour window
with its close, so no split is proposed. If usage passes 60% before step 6, cut `--markdown`: the
exit criteria do not need it. Nothing else is cut or deferred (R7).

**Stop condition:** a stop point above, or a lesson that cannot run as written in a clean clone.

## Proposed register rows

None is in force until the owner approves. Numbers move if phase 0's close takes R23 first.

| Id | Decision |
| --- | --- |
| R23 | Owner approves this spec; phase 1 may be built. |
| R24 | The tap relays raw bytes; frames are parsed afterwards with `h11` 0.16.0, now a direct dependency (new `tech-stack.md` row). |
| R25 | G7 lists missing checks as pending for the highest-numbered phase while its Status is `open`, and is strict elsewhere (D13). Amends phase 0 D4. |
| R26 | The Message reply moves to phase 2, with one lab executor for it and for `rejected`; the TCK's executor stays unchanged. Settles R18's question; amends R3. |
| R27 | G8 and G9 as in D11 and D12. A citation has a unique fragment and no line number, so there is no re-anchor tool. Amends the citation law. |
| R28 | Corrects phase 0's "Notes for phase 1": `-32009` without `A2A-Version` follows §3.6.2 for an agent that offers only 1.0. |
