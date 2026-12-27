# Phase 3 review: the code (D1-D4)

- Reviewer: independent adversarial reviewer (Opus); did not build the code. Date: 2026-12-27
- Commit reviewed: `628cd35`; scope: `git diff 89dfb08..628cd35 -- labagent labtap tools tests`
- Contract: phase 3 `requirements.md` D1-D4, `validation.md` C1-C5 and section E; `tech-stack.md`

## What I ran

All in a scratch copy of `628cd35`, on free ports of 127.0.0.1.

- The real agent: `lab-next` with two tasks, a finished and a running one, the same one twice, none, and a
  task of the TCK's executor; `lab-stream` on a task that exists; a `lab-next` whose client left at once; 60
  `lab-next` for 20 streams, 8 at a time; 150 rounds of the last `lab-next` against a `CancelTask`.
- SIGINT and SIGTERM, each with a dropped stream, a stream that waits, a `lab-next` that waits (queued on
  the streaming task by `taskId`), and all of these with a `SubscribeToTask`.
- The SDK's handler in one process, with the save of `COMPLETED` held, and with a save that raises.
- 25 single-edit mutants, among them every mutation of C1-C5: 20 caught. The other five are T1 (two), T2,
  T4, and a store that notifies before it saves, which changes nothing here: the SDK's `save` never pauses.
  Then 5 trial runs with T1's new test.
- 12 made-up traces through the schema check, and `--by-connection` on connections 0, 2 and 10, on an
  unparsed frame and on an empty trace.
- `LabStreamTest` 12 times, 6 at once: 12 OK. `ruff` and `mypy` pass on the scope.

## Counts

Major: 1. Minor: 5.

## Major

### T1 — No test notices a last `lab-next` that answers before its step

- **Where:** `tests/test_executor.py:325`; the code is `labagent/executor.py:145-151`.
- **Claim:** C1: "`lab-next` answers `One step further.` only after its step is saved". There are two steps.
  Every `HeldStore` in the tests holds the second piece only, so only the first step is looked at.
- **Reproduced:** two mutants pass all of `tests.test_executor`: `_finish(step, True)` directly after
  `updater.complete()`, and the same line *before* `send(2)`, where the answer comes before the piece is even
  sent. The code itself is right: with the save of `COMPLETED` held, the answer waits.
- **Why major:** the claim can be false for one of its two steps, and row C1 still passes.
- **Fix:** a test like `test_next_answers_after_the_step_is_saved` with
  `HeldStore(lambda task: task.status.state == TaskState.TASK_STATE_COMPLETED)`: take the first step, send the
  second `lab-next`, wait for `held`, `turns()`, assert not done, release, assert `STEP`. Tried: it passes on
  the code and fails on both mutants. Name it in C1, and add the mutation.

## Minor

### R1 — After a cancel that comes too late, `lab-next` denies a step that was taken

- **Where:** `labagent/executor.py:152-158`, the `finally` of `_stream`.
- **Reproduced:** on the real agent, the last `lab-next` and a `CancelTask` sent together, 150 rounds. In
  36, `GetTask` showed `COMPLETED` with three parts, `CancelTask` returned that task, and `lab-next` said
  `No task here waits for a step.` Also once in one process, with the save of `COMPLETED` held.
- **Cause:** the piece and `COMPLETED` are in the SDK's queue when the cancel ends `_stream`. They are saved
  later, but the `finally` has already answered `False`.
- **Why minor:** nothing hangs, the task is right, the text is true when it is said, and D1 asks for this
  answer when a cancel meets a held save. C1 describes only the case that ends as `CANCELED`.
- **Fix:** keep the code. Say in D1, and in the comment on the `finally`, that after a cancel the answer does
  not tell whether the last piece was still saved; `GetTask` does.

### R2 — A `lab-next` that names the same task twice takes two steps

- **Where:** `labagent/executor.py:101`, `_next`: `for task_id in task_ids`. Its docstring says "Lets each named
  stream take one step".
- **Reproduced:** one `lab-next` with `referenceTaskIds: [C, C]` took a stream from its first piece to
  `COMPLETED`, and answered `One step further.`
- **Fix:** `for task_id in dict.fromkeys(task_ids):`. Tried: the test module passes. Test it with T2.

### T2 — No test names more than one task in a `lab-next`

- **Where:** `tests/test_executor.py`, `next_step(message_id, *task_ids)`: every caller gives one id.
- **Reproduced:** `for task_id in list(task_ids)[:1]` passes all of `tests.test_executor`. The code is right:
  two streams named at once both moved, and a finished one beside a running one did no harm.
- **Fix:** one test: start two streams, send one `lab-next` that names the first twice and the second once,
  and assert that each has two parts and is `WORKING`.

### T3 — C2's first mutation is caught by the time limit and not by the claim

- **Where:** `validation.md` C2, "send the second piece without `append`", and its line in the Result.
- **Reproduced:** with it, the artifact never has two parts, so `until` never returns and `lab-next-1` gets no
  reply. The test ends as `TimeoutError: timed out`, before it subscribes. It says nothing about the
  snapshot, about "both parts" or about `GetTask`. C2's second mutation does fail at the snapshot.
- **Fix:** use "send the *third* piece without `append`". Tried: the test fails at once, on `append` of the
  last event. Change the row and its Result line together.

### T4 — No test tells the order of connection numbers from the order of their digits

- **Where:** `tests/test_show.py:382`, `two_connections`: the connections are 1 and 3.
- **Reproduced:** `key=lambda frame: str(frame.conn)` passes `tests.test_show`; it would print connection 10
  before 2. The code is right: 0, 2 and 10 came out in that order.
- **Fix:** use connections 2 and 10 in `two_connections` and in the tests that name them.

## Checked and found sound

- **Lab executor and store.** No wake-up was lost and nothing hung. Of 60 `lab-next` for 20 streams, 40 took a
  step and 20 were told that nobody waits. Streams that ran at once did not touch each other. A `lab-next`
  whose client left still takes its step. An entry of `waiting` goes on completion and on cancel. No `await`
  stands between its removal and the emptying of its queue, so no future is left behind.
- **Shutdown.** Exit 0 each time, 8 of 8: about 1 s with streams only, and 5.4 s (uvicorn's limit of 5 s)
  with a `lab-next` queued on the streaming task, whose client then gets HTTP 500.
- **A save that raises** leaves `lab-stream` and its `lab-next` waiting for ever, as `until` never sees its
  task. Reproduced only with a store made to raise. The in-memory store does not, so no change is asked.
- **Schema.** An unended event is still a fault when the client left inside a chunk. Cuts by the agent and by
  the tap, a request cut and a reply cut stay faults. Only the half-close that the spec admits passes. A
  method named to look like the label is a fault of its own request.
- **`--by-connection`.** Order, numbers, `#<n>` notes and diagram agree with D2. Without the option, the
  order is the trace's and the diagram has no added line.
- **CR rule.** Only one CR directly before an LF is dropped. "Every CR" and "none" both fail the test.
- **Tests.** All mutations of C1-C5 are caught by a test that their row names; T3 is the one caught for
  another reason. A failed test ends, by a limit. No test sleeps or fixes an order between connections.
- **Size and style.** Nothing is larger than its job.

## Not covered

Row C6, the lesson, its walkthrough and answers; the TCK run (G5); `scripts/gate.sh`; the agent behind the tap
under load; more than one user of the store; any Python but 3.12.
