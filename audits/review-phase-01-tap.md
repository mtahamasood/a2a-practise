# Phase 1 review, part 1: the tap, the trace and the frames

- Reviewer: an independent agent (Opus) that did not build the code. Date: 2026-12-23. Commit: `cb57023`.
- Scope: `labtap/__main__.py`, `relay.py`, `trace.py`, `agent.py`, `frames.py`, `printable.py`;
  `tests/test_tap.py`, `test_tap_e2e.py`, `test_frames.py`, `traces.py`.
- Contract: `requirements.md` D1-D5; `validation.md` C1-C8 and section E.

**Counts: 1 major, 9 minor.** Every finding was reproduced. Lead (a) is a defect and is T1 (major).
Lead (b) is a defect and is T2 (minor).

## What I ran

Throwaway scripts against the tap (`--port 0`), with fake peers, with the real agent through
`--agent`, and on made-up traces; 25 single-edit mutants on a temporary copy; and a prototype fix for
T1. The repository was not changed. "Direct" below means the same client and agent with no tap.

## T1 — major — the tap loses a reply when the agent refuses an upload early

`labtap/relay.py:63-70` (and the choice of `asyncio` streams at 89 and 111). Breaks D2 ("the bytes
the receiver reads equal the bytes the sender wrote"), D3 ("every byte survives"), and section E
("the tap changes, adds or holds back a byte"). This is lead (a).

An agent may answer before it has read the whole request (404, 405, 413, 400) and then close. The
tap's next write to the agent fails, and the tap closes both sides. The agent's reply, already
in the tap's socket, is neither recorded nor forwarded.

It happens with the lab's own agent. `httpx`, the HTTP client the SDK uses, posts to `/nope` with
`Connection: close`, 10 times per size:

```
200000   direct {'404': 10}   tap {'404': 2, 'RemoteProtocolError': 8}
1000000  direct {'404': 10}   tap {'ReadError': 7, '404': 3}
4000000  direct {'404': 10}   tap {'ReadError': 10}
12000000 direct {'404': 10}   tap {'RemoteProtocolError': 10}
labels: 'POST /nope request cut by agent': 37, 'POST /nope reply HTTP 404': 5, ...
```

With a fake agent that reads 1,000 bytes, sends a 413 and closes: direct, 20 of 20 clients read the
413; through the tap, 1 of 20. In the other 19 the trace holds 0 bytes from the agent.

*Cost to a learner:* the trace says the agent hung up without a word. The agent said 404. The tap
caused the failure that the learner is trying to debug. `curl` was not affected at any size tried
(1 kB to 5 MB, 10 runs each, without `Connection: close`), so lesson 01 is safe.

*Fix, medium (about 60 changed lines in `relay.py`):*
- Not closing the other side is **not enough**. I tried it: 0 of 20. When a write fails, `asyncio`'s
  transport closes the socket and throws away what the kernel had received, and a `StreamReader`
  with an error raises before it gives its buffered bytes.
- Use the raw sockets: `loop.sock_accept`, `sock_connect`, `sock_recv`, `sock_sendall`. The kernel
  then gives the received bytes first and the error after. A failed **write** records `lost` and
  ends only its own direction; the other direction reads on to its end. A failed **read** shuts both
  sides down. A stop cancels the tasks.
- A prototype of this gave 20 of 20 with the fake agent and 5 of 5 for each of a 404, a 405 and a
  400 from the real agent. A slow reader, 30 MB both ways at once, both half-close orders, a stop
  with 100 live connections and a client reset still gave the right results. So did `LifecycleTest`,
  `RecordTest`, `ForwardTest` and two `LeaveTest` methods, except the one test that calls `copy`
  with fakes: those fakes need the new signature. The relay stays about the same length.
- The trace may then hold `data` from a side after its `lost`. D3 should say so in one line.

*Test that would catch it:* `LeaveTest.test_reply_sent_before_leaving_survives`: the fake agent reads
1,000 bytes, sends `REPLY` and closes, while a thread sends 20 MB. The client must read `REPLY`, and
the trace must hold it. As built this fails 19 times in 20, so do it three times in the test.

## T2 — minor — a complete reply with no length reads as "cut by client" after a half-close

`labtap/frames.py:336-337`. Breaks D5 ("replies with no length read right"; a cut is "an early end of
a message"). This is lead (b).

`leave` returns at once if a side has already left, so the agent's own end is never given to `h11`.

```
as built  half-close, reply with no length : 'GET /x reply cut by client'   (client read it whole)
as built  half-close, SSE with no length   : 'stream cut by client', 'stream start', 'event ...'
```

In the second line the cut is also printed before the stream starts. Minor, because it needs a
client that half-closes (`nc -N`, a raw client) and an agent that sends no length; `curl` and
`httpx` do not half-close.

*Fix, 3 lines:* set `left` only if it is empty, but go on to the end-of-reply step either way, with
`closing` set to this record's `seq` and `ms`. Tried in memory: `reply HTTP 200`, and
`stream start, event ..., stream end`. *Test:* a case in
`test_head_no_length_and_continue_read_right` with `.end("client")` before the reply.

*Left over, and by the contract:* if the client half-closes and then the **agent** cuts its reply
short, the label still says `cut by client`, because D3 says the first `end` names who left. The
trace cannot always tell a half-close from a close. Either accept it in one line of D5, or let an
agent's `end` or `lost` that follows more agent data name the agent.

## T3 — minor — a valid HTTP/1.0 request makes the whole connection `unparsed`

`labtap/frames.py:404`. D5: `unparsed` is for "bytes that `h11` rejects". `h11` accepts these bytes;
the replay then fails, because `h11` will not *send* a 1.0 request to the other parser.

```
$ curl -0 <tap>/.well-known/agent-card.json      -> 200
[('unparsed', 'I only send HTTP/1.1')]
check: an unparsed frame on connection 0: I only send HTTP/1.1
```

The reason is about our own code, and the good reply is hidden. *Fix, about 5 lines:* give the
agent's parser a copy of the request with version 1.1 (and an empty `Host` if it has none). Tried:
`GET /x request no A2A-Version`, `GET /x reply HTTP 200`. *Test:* one HTTP/1.0 exchange in
`test_head_no_length_and_continue_read_right`.

## T4 — minor — bytes after a reply's `Content-Length` vanish without a frame

`labtap/frames.py:474-479`. Against the Objective ("reads back every byte that crossed the wire").
`finish` looks at the client's unread bytes when no exchange is open, but not at the agent's.

```
agent sent: Content-Length: 2, then  {}, "result": {}}
frames:     SendMessage request | SendMessage reply HTTP 200, body b'{}'   -> nothing else
```

A `Content-Length` that is too small is a classic server fault, and this hides its evidence. The
same surplus in a *request* is shown (`request cut by client`). Bytes an agent sends before any
request are lost in the same way. *Fix, 3 lines:* with no open exchange and unread agent bytes, emit
`unparsed` with the detail "bytes after the reply". *Test:* this trace, in
`test_unfinished_exchanges_have_labels`.

## T5 — minor — a pipelined request after a closing reply hides that reply

`labtap/frames.py:355-374`. D5 and C7 ("two exchanges share a connection").

Two requests are sent at once, and the agent answers the first with `Connection: close`, as HTTP
allows. The whole first reply is in the trace, but the frames are:

```
client SendMessage request no A2A-Version
client unparsed   Got data when expecting EOF
```

The reply is missing, and valid bytes are called `unparsed`. *Fix, about 8 lines:* when the client's
side fails, read the agent's side to the end of the open reply before marking the connection dead;
better still, label the leftover request `no reply`. *Test:* this trace. Narrow: common clients do
not pipeline.

## T6 — minor — a head over 16 KiB is readable or not depending on how it was split

`labtap/frames.py:225`. D2 says that segment sizes are not kept, so a label must not depend on them.
`h11.Connection` stops at 16,384 bytes of an unfinished head. The same 20 kB header gives:

```
in one segment : SendMessage request ... | SendMessage reply task TASK_STATE_COMPLETED
in two segments: unparsed 'Receive buffer too long'
```

*Fix, 1 line:* pass a large `max_incomplete_event_size` (the trace is finite, so no limit is needed).
*Test:* the two-segment case.

## T7 — minor — an event the agent did not finish leaves no sign

`labtap/frames.py:449-452`. The agent sends `data: {}` and one line end, with no blank line, then
ends the stream properly. The frames are `stream start`, `stream end`. SSE does say that such an
event is dropped, but the forgotten blank line is a common server fault, and the viewer shows
neither the bytes nor a hint. A *cut* stream does keep them (`events.pending`). *Fix, 2 lines:* put
`events.pending` in the `body` of the `stream end` frame, so `--full` shows it. Also, a byte order
mark before the first event makes it read `no data`; SSE says to skip it (1 line). *Test:* the body
of `stream end` in `test_event_split_between_segments`.

## T8 — minor — a tap pointed at itself runs away

`labtap/__main__.py:69-70`. `--port N --to http://127.0.0.1:N`, an easy slip with 9997 and 9998, is
accepted. One request then opens connections without end. With a limit of 256 open files it made 124
connections, the client got no answer, and stderr took 571,200 bytes of `asyncio` tracebacks. With a
high limit nothing stops it soon. D4 does not cover this. *Fix, 2 lines:* one `labtap:` line and
exit 1 when the two ports are equal. *Test:* a case in `LifecycleTest`.

## T9 — minor — D5 and D3 statements that no test would catch

Mutants that pass all of `test_tap` and `test_frames`:

| Mutant | Statement not proved |
| --- | --- |
| `frames.py:341`: also treat `lost` as the end of a reply with no length | a reset in such a reply is a cut |
| `frames.py:245`: give a frame the time of the newest segment | "a frame's time is that of the segment that completed it" (differs when pipelined data waits) |
| `trace.py:51`: write once and ignore a short write | every byte survives a short `os.write` |

The code is right in all three. The 30 s limit on the agent's ready line (D4) also has no test. *Fix:*
one case each for the first two, about 10 lines. None of these is in a C row's named mutations.

## T10 — minor — `--agent` with a device as the trace blames the agent

`labtap/__main__.py:73-74`, `labtap/agent.py:44`. D3 allows a device as the trace. With `--agent
--trace /dev/null` the log would be `/dev/null.agent.log`, and the tap says `labtap: cannot start the
agent for /dev/null: Permission denied`. The agent was not the problem; the log file was. *Fix, 1-3
lines:* name the log file in the message. In the same area, a closed stdout at the ready line gives a
25-line traceback and exit 120 rather than one line; the agent's stop was not checked in that case.

## Tried, and held

- Backpressure: with a client that never reads, the agent blocked after 6.5 MB (socket buffers), and
  the tap's memory grew by 0.6 MB. The other direction still flowed, and a stop took 0.03 s.
- 30 MB of random bytes each way at once: both ends and the trace equal.
- Half-close in both orders, then 5 MB to a slow reader: every byte arrived.
- An agent that sends its reply and resets while nothing is being written to it: 30 of 30 whole.
- A client that resets with data unread: `lost client` alone, 15 of 15.
- A stop racing 100 live connections, SIGTERM and SIGINT, 3 runs: exit 0, one `stop`, last, no stderr.
- A signal at 24 moments from 0.25 s to 1.4 s of the start, SIGTERM and SIGINT, to the tap or to the
  whole group (96 runs): exit 0, no output on stderr, no process left.
- The real agent killed with a request open: one line, exit 1, `no reply`. A fake agent that dies
  inside a chunk: `stream cut by agent`.
- Pipelining (3 requests, 3 replies in one segment), HEAD, HEAD on a stream, 100, 102, 103, a final
  reply in place of 100, 204, 304, a refused `Upgrade`, chunk extensions, trailers, bare LF: right.
- SSE with CRLF, LF and CR, cut at every byte of the raw reply, chunk framing included, and sent one
  byte at a time: the same labels each time. Mixed line endings: right.
- A trace cut at each of its 843 lengths: `NotATrace` inside the first line, else a prefix of the
  full labels. 3,000 damaged trace files and 6,000 damaged conversations: no crash.
- Speed: 5,000 events 0.7 s; a 20 MB reply 0.2 s; 2,000 pipelined requests 0.6 s; 1,000 events after
  a 300 kB request 2.1 s (`op()` parses the request again for each event).
- Mutants for the C rows, killed: C1 lower-case header; C2 record after forwarding; C3 name the side
  read; C4 bind `0.0.0.0`, `stop` after closing, trace before bind, no SIGINT handler; C5 mode and
  exit code; C6 no `--public-url`, stop ignored while starting, agent not stopped; C7 LF only, short
  body as `unparsed`, last leaver instead of first. C3 "do not pass on a side's end" does not fail
  within my limit of 150 s: each test waits out its own 30 s, so expect a slow red.

By the contract, and not a finding: after a malformed request the agent's 400 is not shown, since D5
gives such a connection one `unparsed` frame.

## Not covered

- The whole gate; `test_tap_e2e` was run only with mutants.
- C2's mutation "forward only at the end of the stream", and C4's "print the ready line before
  listening".
- A disk that fills part of the way through; running out of open files with ordinary clients; an
  agent that ignores SIGTERM (the 10 s kill); an agent that closes its stdout and does not exit.
- `show.py`, `check.py`, `answers.py` and `tools/`, which another reviewer has.

## Outcome

Added by the controlling session, 2026-12-23. All 10 findings fixed:

- `3199516`: T2-T7, and the frames cases of T9. `7553808`: T3 for a reply sent as HTTP/1.0, which
  the review did not name; it failed the same way.
- `7c859a3`: T1, T8, T10, and the relay cases of T9. A failed accept now prints one line and is
  tried again.
- `8d71e7a`: two faults the T1 fix left. A client that reset its connection while the tap was
  blocked on an agent that does not read left that agent connected until the stop (reproduced). A
  whole reply with no length, after an early refusal, read as `cut by agent`.

Known limits, accepted:

- An agent refuses an upload early with a large reply, and the client reads slowly and still
  uploads: the client may get less than the trace holds, because the closing connection is reset.
- An agent that refuses early, sends no length and only resets its connection still reads as
  `reply cut by agent`: the trace cannot tell a whole reply from a cut one.
- T2's left-over case is now stated in D5 (R30).
