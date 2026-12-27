# Phase 3 — Streaming: requirements

Facts were read on 2026-12-27 from the pins in `tech-stack.md`. Those marked *(run)* were reproduced
that day with throwaway code: D1's executor behind the tap, and D2-D4 in a scratch copy. The spec
review, `audits/spec-review-phase-03.md`, is folded in, and what it changed was run again.

**Phase 3 is split (R37), as R23 expected.** This spec holds streaming in full. Push notifications and
the raw client become phase 3b, outlined at the end. The spec was approved under A16 and not by the
owner in person: `audits/owner-review-phase-03-spec.md`.

## Objective

A learner starts a stream with `curl`, loses it on purpose, comes back with `SubscribeToTask`, and can
say what the stream sent, what was missed, where the missed part is, and what the end of a stream means.

## Scope

In: two behaviours of the lab executor and a store that says when it saved (D1), a view of the trace
by connection (D2), one rule of the schema check (D3), one rule of the lesson runner (D4), lesson 03
with its walkthrough and answers (D5, D6). Out: push notifications and the raw client (phase 3b); `AUTH_REQUIRED` (phase 5); streams
over gRPC and HTTP+JSON (phase 4).

**The card does not change.** It says `streaming: true` already. With `false`, both streaming methods
return `-32004` *(run)*. So G5 and lessons 01 and 02 print what they print today.

Faults and habits of the agent, recorded here:
- A stream for a message to a task that **exists** begins with a `statusUpdate` *(run)*. §3.1.2 says
  `spec:docs/specification.md` "the stream MUST begin with the Task object". The fault is the
  executors', the TCK's and the lab's: neither sends the Task again. One that sends
  `context.current_task` first gets it *(run)*, and the SDK then logs an error. The lesson does not
  send a stream to a task that exists.
- A message to a `WORKING` task still gets no reply *(run: none in 5 s)*. Phase 2 left open whether
  phase 3 shows it. It does not: a step that hangs teaches little, and D1 does not need it.
- After 15 s without an event the agent sends an SSE comment, which the viewer labels `event no data`
  *(run)*. No stream of the lesson stays open that long.
- The agent takes 5.3 s to stop while a client still listens, and exits 0 *(run)*.

### D1 — Two behaviours: a stream that waits, and the message that lets it go on
`labagent/executor.py` gets two more prefixes. The table of phase 2's D1 stays as it is.

| `messageId` starts with | what it does |
| --- | --- |
| `lab-stream` | task (if there is none yet), `WORKING`, then one artifact in three pieces, then `COMPLETED`; it waits before the second and before the third piece |
| `lab-next` | lets each `lab-stream` task named in `referenceTaskIds` take one step, also if it is named twice, and answers with a Message once that step is saved |

- **The pieces.** One `artifactId`, `answer`, and three parts: `"Paris "`, `"is the "`, `"capital."`.
  The first is sent without `append`, the others with `append: true`, the last also with
  `lastChunk: true`. `COMPLETED` follows the last piece with no wait. This answers R21's question about
  chunked artifacts: the TCK's own `tck-stream-artifact-chunked` fails because its *first* piece
  has `append: true` *(run)*.
- **The wait.** `LabExecutor` has a dict from task id to an `asyncio.Queue[asyncio.Future[bool]]`, with an
  entry for each `lab-stream` task that is running. `lab-next` puts a new future in the queue and
  awaits it. `lab-stream` takes the future out, sends its piece, waits until the piece is saved, and
  sets the future to `True`. So a `lab-next` that comes too early is kept, and nothing sleeps.
- **Saved.** A new module `labagent/store.py` has `LabStore(InMemoryTaskStore)`, with one
  `asyncio.Condition`:
  - `save(task, context)` first awaits the SDK's `save`, and then takes the condition and wakes all who
    wait on it.
  - `until(task_id, context, seen)` takes the condition, and while `get(task_id, context)` gives no task
    or one that `seen` refuses, waits on it. It reads under the condition, so no save is missed.

  `build_app` makes one `LabStore` and gives it to the handler and to `LabExecutor(tck, store)`. After the
  second piece `lab-stream` waits for a task whose artifact `answer` has two parts, and after the last
  piece for one that is `COMPLETED`. It passes `context.call_context`, because the store keeps tasks by
  user. `labagent/` passes `mypy --strict` with this *(run)*. G5 gives 76 passed and 144 skipped, as
  before *(run)*.
- **The end.** A `finally` removes the queue and gives `False` to the future in hand, if it has no result
  yet, and to every future left in the queue. A cancel therefore frees a `lab-next` at once, also while
  a save is held *(run)*. After a cancel the answer does not tell whether the piece was saved: a cancel
  that comes too late leaves a `COMPLETED` task with three parts *(run)*.
- **The answer** is a Message with no `taskId`, as `lab-message`'s. It says `One step further.` if a
  future came back `True`, and otherwise `No task here waits for a step.` Of three sent at once, with
  two steps left, two say the first and one the second *(run)*.
- The text for an unknown `lab-` prefix names all six.

With this, 60 rounds of "stream, drop after the first piece, `lab-next`, `SubscribeToTask`,
`lab-next`" gave the same events each time, and 60 more did with the CPU shared *(run)*.

*Reason:* the learner must hold the agent still while the stream is dropped, and move it while nobody
listens. The message cannot go to the streaming task itself, because the SDK does not answer there.
`referenceTaskIds` is the protocol's field for pointing at another task
(`spec:specification/a2a.proto` "A list of task IDs that this message references").
*Rejected:* the TCK's `test-resubscribe-message-id` (it sleeps 4 s: a race); `lab-ask` as the stopping
point (the agent then ends the stream itself, so nothing is dropped); `lab-work` and a cancel (no
artifact, so nothing to miss); the SDK's `test_only_join_incoming_queue` to know when a piece is
saved (a method for tests, and not on the type that `execute` gets). *Source:* roadmap phase 3; R21; R38.

### D2 — The trace by connection
`python -m labtap.show --by-connection <trace>` puts the frames in the order of their connections and,
inside one connection, in the order in which they came. Everything after that follows the printed
order: the numbers, `--notes` with its `#<n>`, `--full` and `--mermaid`. Without the option nothing
changes, and the diagrams of lessons 01 and 02 stay as they are *(run)*.
- With both options, `--mermaid` prints `Note over Client,Agent: connection <n>` before the first arrow of
  each connection. `<n>` is the timeline's `conn` number, which starts at 0. A diagram is read as time from top to bottom. Here that is true inside a
  connection and not between two, and the line shows where one ends.
- `labtap.schema` keeps the trace's numbers. Its faults name the label too, and the help text of
  `--by-connection` says that the numbers differ.

*Reason:* in step 4 a stream and a `SendMessage` run at the same time. The protocol fixes the order
inside each (`spec:docs/specification.md` "All implementations MUST deliver events in the order they were generated.")
and none between them. With the CPU shared, the `SendMessage` reply came after the stream's end 2
times of 60, and before it 58 times *(run)*. A lesson or a test that expects one of the two is wrong.
Connections are numbered as they open, and the lesson opens each one after an event that it has seen.
*Rejected:* a sort in the lesson with shell tools (notes and the diagram would not follow); `--conn <n>`
(seven commands for one lesson). *Source:* roadmap phase 3; `tech-stack.md` laws; R39.

### D3 — A stream that the client left
Today `labtap.schema` calls `SendStreamingMessage stream cut by client` a fault, "cannot be checked:
cut" *(run)*. But each of its events was checked in a frame of its own. New rule: a **stream** that is
cut **by the client**, with no unended event in it, holds nothing to check and passes, as `stream end`
does. With an unended event it is a fault. A stream labelled as cut by the agent or the tap stays a
fault, and so does every other cut frame. One limit: after a half-close by the client the label cannot
tell who cut (R30), so a stream that the agent breaks off then passes too *(run)*. No client of the lab
half-closes.

*Reason:* leaving a stream is allowed (`spec:docs/specification.md` "The task lifecycle is independent of any individual stream's lifecycle").
*Rejected:* a lesson trace that fails its own check. *Source:* phase 2 D5, amended by R40.

### D4 — The lesson runner and SSE's line ends
The agent's stream ends its lines with CR LF. G9 compares whole lines, so no `expect` line without a
`…` at its end can match *(run)*. `tools/lessons.py` drops one CR directly before a line's LF from the
output that it compares. A CR anywhere else still counts.
*Rejected:* `| tr -d '\r'` in every command (the learner would ask why). *Source:* phase 1 D12.

### D5 — Lesson 03 with curl
`docs/lessons/03-streaming.md`, with lesson 02's sections and rules. Before Predict it says in at most
five lines what a stream, an event and a snapshot are. **Run** starts `labtap --port 9998 --agent
--trace runs/lesson-03.jsonl`. Every request has `A2A-Version: 1.0`, and `curl` gets `-N`, so that it
prints each event as it comes. The lesson says that step 2 needs `bash`.

| Step | Request | Reply *(run)* | What it shows |
| --- | --- | --- | --- |
| 1 | `SendStreamingMessage` `tck-stream-artifact-text-1` | events `task` `SUBMITTED`, `statusUpdate` `WORKING`, `artifactUpdate`, `statusUpdate` `COMPLETED`; the stream ends | one request, one HTTP reply, many events |
| 2 | `SendStreamingMessage` `lab-stream-1`; the client leaves after the first piece | `task`, `WORKING`, one `artifactUpdate` | a lost connection |
| 3 | `SendMessage` `lab-next-1` with `referenceTaskIds` | `message` | the agent works on, and nobody listens |
| 4 | `SubscribeToTask`; once the snapshot is there, `lab-next-2` | `task` `WORKING` with **two** parts, then `artifactUpdate` with the third, `COMPLETED`; the stream ends | no replay: a snapshot, then new events |
| 5 | `GetTask` | `COMPLETED`, one artifact with three parts | what the pieces add up to |
| 6 | `SubscribeToTask` again | error `-32004`, as plain JSON and not as a stream | a finished task has nothing more to send |

The two blocks that are not a plain `curl` were run as they stand here, on another port. Step 2 prints
up to the first piece and then ends `curl`, which is what Ctrl-C does by hand:
```sh
sed -u '/artifactUpdate/q' <(exec curl -sSN http://127.0.0.1:9998/ \
  -H 'Content-Type: application/json' -H 'A2A-Version: 1.0' \
  -d '{"jsonrpc":"2.0","id":2,"method":"SendStreamingMessage","params":{"message":
       {"role":"ROLE_USER","messageId":"lab-stream-1","parts":[{"text":"hello"}]}}}')
kill $!; wait $! || true
```
Step 4 prints up to the snapshot, sends the second message, and prints the rest:
```sh
TASK=$(.venv/bin/python -m labtap.value runs/lesson-03.jsonl \
  'SendStreamingMessage event artifactUpdate' /result/artifactUpdate/taskId) &&
curl -sSN http://127.0.0.1:9998/ \
  -H 'Content-Type: application/json' -H 'A2A-Version: 1.0' \
  -d '{"jsonrpc":"2.0","id":4,"method":"SubscribeToTask","params":{"id":"'$TASK'"}}' |
{
  sed -u '/"task":/q'
  curl -sS http://127.0.0.1:9998/ \
    -H 'Content-Type: application/json' -H 'A2A-Version: 1.0' \
    -d '{"jsonrpc":"2.0","id":5,"method":"SendMessage","params":{"message":
         {"role":"ROLE_USER","messageId":"lab-next-2","referenceTaskIds":["'$TASK'"],
          "parts":[{"text":"go on"}]}}}' > /dev/null
  cat
}
```
On a finished task this block shows the one-line `-32004` reply; the draft's loop hid it *(run)*. Above
each of the two blocks the lesson says in plain words what it does:
- Step 2 prints lines up to the first `artifactUpdate` and then ends `curl`. Ctrl-C by hand does the
  same, but a stream left open for 15 s gets one more frame, which shifts the numbered notes.
- Step 4 has three parts: `sed` prints up to the snapshot, `curl` sends `lab-next-2` and throws that
  reply away (the trace keeps it), and `cat` prints the rest. If step 3 was left out, step 4 does not
  come back, because the agent waits for one more message: press Ctrl-C, start the tap again, and go
  on from step 1.
- A real client takes the task's id from the stream's events and keeps it, because it needs the id to
  come back. The blocks here read it from the trace instead.

A background program is no choice for step 4: G9 fails one that ends before the lesson does.

**Read the trace** has five `run` blocks on `runs/lesson-03.jsonl`: `labtap.show --by-connection
--notes docs/walkthrough/03-streaming.md`, `labtap.show --by-connection --mermaid`, the plain
`labtap.show … | tail -n 10`, `labtap.check` and `labtap.schema` (27 frames *(run)*). The plain view's
`expect` holds the snapshot, a line of only `…`, the `GetTask` reply and step 6's two frames. The flow
without the notes passed G9's runner 10 times of 10, four of them with the CPU shared
*(run)*. **Check yourself** ends with `labtap.answers`.

What the texts must get right:
- SSE is how the JSON-RPC binding streams; gRPC has streams of its own (§10.7).
- What makes a reply a stream is its header `Content-Type: text/event-stream` (§9.4.2). Each event here is
  one line that starts with `data:`, and an empty line ends it. The header is there before the first
  event, so a client looks at it to know how to read the reply. Steps 1 and 6 use
  `-w '\nHTTP %{http_code} %{content_type}\n'`: step 1 ends with `HTTP 200 text/event-stream;
  charset=utf-8`, step 6 with `HTTP 200 application/json` *(run)*.
- Before Predict: `lab-stream` is a habit of this test agent. It makes three pieces, waits before the
  second and the third, and is `COMPLETED` after the third. Each `lab-next` lets it make one more. The
  wait has nothing to do with the connection. *After step 3*, not before Predict: a drop does not pause
  a task, and a real agent does not wait for anyone to listen. That `lab-next` answers only
  once its step is saved is a habit too.
- A client looks for `streaming: true` on the card first.
- What a client does when a stream ends: a task that has ended is done; one that waits for input needs an
  answer, and one in `AUTH_REQUIRED` authentication (phase 5); for any other, subscribe again. If the
  task ended while the client was away, that gives `-32004`, and `GetTask` fetches the result.
- The `: ping` comment after 15 s and the line `event: error` are this agent's way. `lastChunk` may be
  missing: step 1's artifact is whole without it.
- These events carry no `id:` line, so SSE's own way to resume (`Last-Event-ID`) has nothing to ask for.
- A stream is **one** HTTP reply to one request. Each event is a whole JSON-RPC reply with that
  request's `id`.
- `SUBMITTED` is a state that lesson 02 could not show. A stream shows it because it sends each change.
- The end of a stream and the end of a task are two things. A client that leaves does not stop the
  task. This agent ends the stream of a `SendStreamingMessage` when its work on that message is done,
  also when the task then only waits (experiment 2). That says nothing about a stream from
  `SubscribeToTask`: §3.1.6 ends that one when the task ends.
- After a drop nothing is sent again. The snapshot is the task as it is now
  (`spec:docs/specification.md` "MUST return a `Task` object as the first event in the stream"), so an
  artifact that grew meanwhile is whole in it. A status *message* sent meanwhile may be lost
  (`spec:docs/specification.md` "MAY not receive all status update messages if the client is disconnected").
- `SubscribeToTask` takes any task that has not ended, and a task may have more than one stream. Each
  gets the same events (`spec:docs/specification.md` "Each stream MUST receive the same events in the same order"),
  and leaving one does not touch the others. The events are the same; the moment at which each stream
  ends need not be. A subscriber's stream stays open on this agent while the task waits.
- A client puts the snapshot in place of what it has. It does not send its first message again: that starts
  a second task.
- `append` adds *parts* to the artifact with that `artifactId`. The client gets three parts and joins
  the text itself. `lastChunk` ends the artifact, not the task.
- `lab-next` is a habit of this test agent. In A2A, `referenceTaskIds` only names tasks for context,
  and what an agent does with it is the agent's business.
- The protocol fixes no order between two connections. The lesson says why it uses `--by-connection`. It
  also says that in this view `lab-next-2` stands *below* the piece that it let go, and that the `ms`
  column and the plain view show the real order of this run, which may differ in the next.
- `-32004` in step 6 is right: §3.1.6 lists it for a finished task.

Experiments, through a second tap (`--port 9997 --agent --trace runs/lesson-03-experiments.jsonl`):
1. **A stream without a task.** `lab-message` through `SendStreamingMessage`: one `message` event, then
   the end *(run)*. §3.1.2 asks for exactly that.
2. **A stream that ends while the task waits.** `lab-ask`: `SUBMITTED`, `INPUT_REQUIRED`, then the end
   *(run)*. §3.1.2 names only the four ends of a task. §11.7, on the HTTP+JSON binding, also names an
   interrupted state:
   `spec:docs/specification.md` "until the task reaches a terminal or interrupted state, at which point the stream closes".
   The section on JSON-RPC, §9.4.2, says nothing. The lesson cites both, says which binding §11.7 is
   about, and says what this agent was seen to do. It also cites the streaming guide, which names an
   interrupted state too, and says that the guide is not the specification.
3. **An error in the middle.** `tck-stream-artifact-chunked`: `SUBMITTED`, `WORKING`, then
   `event: error` with `-32006` *(run)*. HTTP said 200 long before. The text says that the test agent
   is at fault here (R21), and that a client must look for an `error` in every event.

*Source:* roadmap phase 3; R2; R21.

### D6 — Walkthrough and answers
As phase 2's D7. `docs/walkthrough/03-streaming.md` has a note for every frame of the lesson, with
`#<n>` counted in the order of `--by-connection`. `stream start` and `stream end` have notes too: they
are where the learner sees one reply stay open. In `docs/lessons/03-streaming.answers.json`,
**Predict** asks:
1. what is the first event of step 1's stream; 2. the client leaves in step 2; does that cancel the task;
3. a piece is made in step 3, while nobody listens; is it lost, sent again as an event, or in the
snapshot (evidence: `/result/task/artifacts/0/parts/1/text` in `SubscribeToTask event task
TASK_STATE_WORKING`); 4. how many artifacts and parts does step 5 show; 5. what does step 6 return.
**Check yourself** asks whether a client that stops at the event that finished the artifact knows that the
task is completed, and how a client that has only step 4's stream gets the whole text.

`README.md`, `tech-stack.md` (G9) and the ends of lessons 01 and 02 also name `runs/lesson-03.jsonl` and
`runs/lesson-03-experiments.jsonl`, and lesson 02 ends by pointing at lesson 03.
*Source:* tech-stack laws.

## Build order

Sonnet-medium agents build, test first. The gate passes at the end of every step.

1. The branch gets the approved spec and the register rows. The split leaves old lines standing, and this
   step fixes them:
   - `roadmap.md`: rows 3 and 3b; "Phases 0-3 are the core lab" becomes 0-3b, and 3b needs no
     go/no-go; one line says that lesson 04 belongs to 3b and that phase 4 ships lesson 05;
   - `README.md`: "Next is phase 3, streaming and push notifications".

   `tests/launcher.py` gets `stream(url, method, params)`: a context manager that gives a stream's events
   one by one, as parsed JSON, and closes the connection when it is left.
2. In parallel, no shared file: **(a)** D1 in `labagent/` (C1, C2), with the store in the one
   `LabExecutor(…)` that `tests/test_executor.py` makes itself; **(b)** D2 and D3 in `labtap/` (C3,
   C4); **(c)** D4 in `tools/lessons.py` (C5). `test_unchecked_frames_are_faults` stays as it is.
3. The recording of every stream (C6), in `tests/test_schema_e2e.py`. **Stop point:** a frame breaks
   the schema, other than by D3's rule. Report it; do not loosen a rule. (175 frames of all that C6
   names, and a few calls more, passed *(run)*.)
4. D5, D6 and the documents (C7). The README names lesson 03, and its *Next* line phase 3b.
   **Stop point:** real output contradicts a fact marked *(run)*, or two runs of the lesson print
   different lines with `--by-connection`.
5. Seen-to-fail lines, review round, learner walk, owner check (J2). Then the close as in phase 2:
   `- Status: closed`, a green CI run of `main` on it, its ID in the Result, tag `lesson-03`.

**Size:** about 170 lines of code, 640 of tests and 700 of lesson text, 1,500 in all. The scratch code
for D1-D4 came to 130 added lines, formatted, linted and typed, and gets a third more for the review's
fixes. The 16 new test methods are counted at 35 lines, near phase 2's, with 80 for the two helpers
(`stream` and a store whose save can be held). Lesson 02 and the README came to 854 lines for ten
steps; this lesson has six, but each prints more. Phase 2 came to 2,321 against 3,000. If 5-hour usage
passes 60% before step 3 is done, finish the step, hand off, and go on in a new window.

**Stop condition:** a stop point above, or a lesson that cannot run as written in a clean clone.

## The split

**Decided: split.** Phase 3 is streaming, with lesson 03. Phase 3b is push and the raw client,
with lesson 04, its own spec, review and close, in `specs/phases/03b-push-and-raw-client/`. G7 sorts
that folder after this one, and demands that this one is closed first. Phases 4-7 keep their numbers.

- **Reason: the two parts are different in kind.** Push changes the agent card, and with it lesson 01's
  output and G5's allowlist. It needs a new way into the schema check and a program that listens. It
  has open questions, such as the `null` answer and the media type below. Streaming touches none of
  these. In one phase, a stop point in push would hold up a finished lesson. Push is also another idea:
  the agent opens the connection.
- **The numbers come second.** Together the parts need about 16 C rows and 3,500 lines. That is not much
  over the profile's 15 rows, and usage would not force a split: phase 2 used 27 points of 5-hour
  windows. But one review round would have to cover all of it.
- **What it costs.** One more close: review round, learner walk, owner check, CI. Phase 2's close took
  about 0.6 hours.
- **What breaks if it is wrong.** One close too many, and the core lab (R6) is complete one close
  later. No code is lost: phase 3b needs all of this phase's.
- *Rejected:* the raw client here, and push alone in 3b. An SSE reader fits streaming well, and the two
  parts would be more even. But the client's tour would then lack push, or be opened again in 3b.

### Phase 3b in outline (not approved with this spec)
- **At its close,** the Result lists which owner checks of the core lab were taken in person.
- **The agent.** The card says `pushNotifications: true`, and the handler gets a config store and a
  sender. Without the card or the store, `CreateTaskPushNotificationConfig` returns `-32003`. Without
  the sender it works and nothing is delivered *(run)*. With push off, a config inside `SendMessage`
  gives no error at all *(run)*. Lesson 01's card output changes. The sender takes an `httpx` client,
  which then becomes a direct dependency.
- **G5.** With push declared: 81 passed and 139 skipped, not 76 and 144 *(run)*. Five skips have a new
  reason, "Agent supports push notifications…", and need one new allowlist pattern. R14's exclusion
  stays.
- **The webhook.** A small standard-library receiver on 127.0.0.1, and in front of it a second `labtap
  --to`. The tap needs no change *(run)*. A delivery is a `POST` of its own, holds a bare
  `StreamResponse` with no JSON-RPC around it, and carries `Authorization` and
  `X-A2A-Notification-Token` *(run)*. Its media type is `application/json`; §4.3.3 shows
  `application/a2a+json`.
- **Schema.** A webhook delivery is "another path" to `labtap.schema` today *(run)*, so 3b adds a way to
  check it. `DeleteTaskPushNotificationConfig` answers `"result": null` *(run)*, where the proto says
  `Empty`. The check stays right to call that a fault, and 3b's spec decides how to record it.
- **Rules.** Order is checked inside one channel only, and a delivery that comes twice is fine. The SDK
  tries once and does not repeat after a 500 *(run)*, so a test sends the duplicate itself.
- **The raw client.** `http.client` and a small SSE reader, no SDK, for the tour of lessons 01-04, push
  included.
- **Size:** about 500 lines of code, 750 of tests and 800 of lesson text, a first guess.

## Register rows

Added to `mission.md` when the spec was approved (A16):

| Id | Decision |
| --- | --- |
| R37 | Phase 3 spec approved under A16: two agents standing in for the owner gave feedback, and the controlling session weighed it and decided. **The owner has not read or approved it in person.** Phase 3 may be built (A17). Phase 3 is split: 3 is streaming (lesson 03, about 1,500 lines), and 3b is push and the raw client (lesson 04, its own spec and close, no go/no-go). Amends R6: the core lab is phases 0-3b. Phase 4 ships lesson 05. Settles R23's question and amends the roadmap's row 3. |
| R38 | The lab executor gets `lab-stream` and `lab-next`, and the agent's in-memory store says when a task was saved. Chunked artifacts are shown with `lab-stream`; the TCK's broken `tck-stream-artifact-chunked` is shown once, as an error inside a stream. Amends R33, settles R21's question for phase 3. |
| R39 | `labtap.show --by-connection`: the protocol fixes no order between connections, so lessons with two at once print them one after the other, and the diagram names each. Amends phase 1 D6. |
| R40 | The schema check passes a stream that the client left, if no event in it is unended. After a half-close by the client the label cannot tell who cut (R30), so such a stream passes too. Amends phase 2 D5 and R35. |

The roadmap's exit criteria would then read:
- **3, Streaming:** Lesson 03 covers SSE status and artifact updates and `SubscribeToTask` after a
  dropped stream (no replay: snapshot then new events); tests check order only within one channel.
- **3b, Push and the raw client:** Lesson 04 covers push notifications to a local webhook behind a
  second tap listener; tests check order only within one channel and tolerate duplicate webhook
  deliveries; a raw Python client (no SDK) runs the lesson 01-04 tour, push included.
