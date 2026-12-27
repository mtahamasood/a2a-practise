# Owner check, phase 3 (stand-in, Sonnet)

An agent standing in for the owner wrote this. It is not the owner's own work.

## Part 1: predictions

Written after reading only lessons 01, 02 and 03, and before running anything. Not changed later.
Line numbers are lines of `docs/lessons/03-streaming.md` unless another lesson is named.

### 1. Subscribe to a waiting task, then another client answers with `tck-stream-artifact-text-`

Answer: the subscriber gets, in order:

1. a `task`: the snapshot, in `INPUT_REQUIRED`, with the question in `status.message`;
2. a `statusUpdate` `WORKING`;
3. an `artifactUpdate` with `Streamed text content`;
4. a `statusUpdate` `COMPLETED`;

then the stream ends. No event carries the other client's message.

Lines: 227-230 (snapshot first, then only new events); 88-94 (what this message makes on a new task);
317-320 (a subscribe stream ends when the task ends); lesson 02, 138-139 (waiting state).
For the events after an answer to a waiting task: no lesson line. I carried over step 1's events.
No lesson line says either whether this agent keeps a subscribe stream open while a task waits.

Confidence: medium (about 55%). I may be wrong about `WORKING`, or about a second `task` event.

### 2. Two listeners, one drops, a third client cancels

Answer: the remaining client gets one `statusUpdate` with `TASK_STATE_CANCELED`, and then its stream
ends. No new snapshot, no artifact event, no error.

Lines: 250-251 (leaving one does not touch the others); 110 (`statusUpdate` says the status changed);
320 (the stream ends at a terminal state); lesson 02, 287 (cancel makes the task `CANCELED`).
No lesson line shows a cancel reaching a stream.

Confidence: high (about 85%).

### 3. `Paris Paris is the capital.` and one task too many

Answer: after the drop the client did not call `SubscribeToTask`. It sent its first message again with
`SendStreamingMessage`, with no `taskId`. That started a second task, which made its own `Paris `.
The client added the new pieces to the text it had kept, because it joined by `artifactId`
(`answer` in both tasks) and not by task.

Lines: 163-164 (keep the task id to come back); 227-230 (subscribe gives the whole artifact, so
`Paris ` would not be doubled if the client replaced its copy with the snapshot);
lesson 02, 211 (no `taskId` starts a new task).
No lesson line says that an `artifactId` is unique only inside one task, or that sending a message
again after a drop makes a second task.

A second way to double `Paris ` is to subscribe and add the snapshot's parts to the old text. It
would not add a task, so it does not fit.

Confidence: high (about 90%).

## Part 1: what came back

Run with `curl` against an agent of my own on a free port, then stopped with SIGINT.

| # | Result | What came back |
| --- | --- | --- |
| 1 | right | `task` in `INPUT_REQUIRED`, `statusUpdate` `WORKING`, `artifactUpdate` `Streamed text content`, `statusUpdate` `COMPLETED`, end. The stream stayed open while the task waited. |
| 2 | right | The remaining client got one `statusUpdate` `CANCELED`, and its stream ended. |
| 3 | right | The same `messageId` sent again made a second task. Two `lab-next` finished it. Joining by `artifactId` across both streams gave `Paris Paris is the capital.` The first task stayed `WORKING` with `Paris `. |

**Score: 3 of 3 right.** Two answers had parts that no lesson line carries. Under R36 that is a fault
of the lesson, to be fixed before the close.

### What is missing from the lessons

- **Question 1 (partly guessed).** No sentence says what a `SubscribeToTask` stream does while the
  task waits, or what it gets when the answer comes. Lesson 03 says only when such a stream ends.
  The table "When a stream ends" says of a waiting task "answers it", which can read as if every
  stream has ended by then. Suggested, after "A stream that ends while the task waits": "A stream from
  `SubscribeToTask` on a waiting task stays open on this agent. When a client answers, it gets
  `WORKING`, the artifact and `COMPLETED`, and then ends." The lesson should run it, or say that it
  was seen.
- **Question 3 (partly without a line).** Two things are not said. Suggested for step 4: "Come back
  with `SubscribeToTask`. Do not send your first message again: without a `taskId` it starts a second
  task, and this agent does so even with the same `messageId`." Suggested at `append`: "An
  `artifactId` is unique only within its task, so keep pieces by task and artifact." The proto says
  of `artifact_id`: "It must be unique within a task."
- **Question 2 (supported, by joining lines).** No lesson shows a cancel reaching a stream. No change
  is required.

### Limits of this test

- Before the answers I read the three lessons only. The session also gave me, unasked, the project's
  `CLAUDE.md`, a memory note and recent commit titles. None of these holds an answer.
- A model knows A2A from training, so right answers prove little (R36). The owner's understanding was
  not checked. The Result should say so, never "passed", and quote the owner's words that waive J2.

## Part 2: decisions

These are a stand-in's answers. They are not the owner's own approval.

### E1. Close phase 3, move `main`, push, tag `lesson-03`?

**Yes**, after the conditions in the question, and in phase 2's order: commit `Status: closed`,
move and push `main`, wait for its green CI run, commit the run's ID, push, then tag that commit.

- Before closing: fix the two lesson faults above and run the whole gate again. Record J2 in R36's
  words, J3, M1 and M2 in the Result. Add the roadmap's upstream-watch line for this close.
- Reason: the owner asked for no waiting (A15), phase 2 was closed this way, and the roadmap asks for
  the tag.
- Confidence: high.
- If it is wrong: a public tag holds a fault. It is fixed forward; the tag stays.

### E2. Is any not-done condition not met?

**Two are not met yet, as expected before the close:** the Result cites no passed CI run of `main`,
and so no cited commit says `- Status: closed`. I found no other one.

- What I looked at: no change under `vendor/` or `scripts/`; `build_card` unchanged; lessons 01 and 02
  changed in prose only, not in commands, expected output or diagrams; the one schema change is D3's;
  the one added `sleep` is `asyncio.sleep(0)`, which the spec allows; nothing under `runs/` is tracked;
  lesson 03 says "nothing is sent again", keeps the end of a stream and of a task apart, says
  `lab-next` is not part of A2A, and its expected output has no frame without a note.
- What I did not check: the gate and G7's pending list (another run has them), the newest CI run (still
  running when I looked), the diagram on GitHub, and each test for a hidden race.
- Confidence: medium-high.
- If it is wrong: the phase closes with a condition open, and a later phase has to reopen it.

### E3. Draft the 3b spec now, or hand off?

**Hand off**, right after the close.

- Reason: the session is long and the close is a clean break. 3b is a new spec with its own probes and
  review, and it reads better in a fresh context. A16 approved the phase 3 spec only, so 3b's approval
  has to be asked again.
- Confidence: high.
- If it is wrong: a few minutes lost to picking up.
