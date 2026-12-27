# Learner walk, phase 3 (lesson 03, streaming)

- Date: 2026-12-27
- Commit walked: `61edb5043a268e655c94e85219fbad4ee5f0d0d6` (branch `phase-03-spec`)
- Persona: knows JSON, HTTP, curl and a Linux terminal, can read Python. Never used server-sent
  events. Knows of A2A only what lessons 01 and 02 say. New to the repo.
- Path: README, Setup, lesson 01, the parts of lesson 02 that lesson 03 needs (not run), all of
  lesson 03. "Run the gates" was not run.
- Reached the end: yes. All 17 run blocks of lesson 03 printed what the page shows.
- Stalls that stopped progress: none.
- Time: about 3 minutes of walking, then the report.

## Deviations

1. Added `-b phase-03-spec` to the clone command.
2. Run blocks were copied into script files by a small script, unchanged. Each "terminal" was a
   separate shell. Background processes were stopped with SIGINT.
3. I read lesson 03 down to the command of step 3 in one go, so I had seen the output of steps 1
   and 2 before I wrote my predictions. `predict-first` and `predict-leave` are not clean tests.
4. "Ctrl-C by hand" in step 2 was done as a SIGINT to `curl` after 3 s.
5. Extra tries: step 4 without step 3 (it hung, as the page says), and a repeat of step 1.

## Findings (most important first)

| ID | Kind | Location | What happened | Suggested fix |
| --- | --- | --- | --- | --- |
| F1 | missing | Lesson 03, "When a stream ends" (table) and step 6 | The table says that for an ended task the client does "nothing more: it is done". A client whose stream broke may not have the last pieces or the final state. Step 6 shows that `SubscribeToTask` then answers `-32004`, but the page never says what to do next. Step 5 shows `GetTask`, only to see "what the pieces add up to". | Say: after a drop, if subscribe returns `-32004`, call `GetTask` for the final state and artifacts. Split the table row: "ended, and you saw the whole stream" and "ended while you were away". Say how the client learns the last state (last event seen, or `GetTask`). |
| F2 | missing | Lesson 03, "When a stream ends" text, step 2 note, experiment 3 | SSE lines other than `data:` are not explained. Step 1 says "Each event here is one line that starts with `data:`". Experiment 3 then prints `event: error` before a `data:` line, and the text does not mention the `event:` line. In the hang of step 4 (step 3 left out), `curl` printed `: ping - 2026-12-27 00:11:48.273608+00:00`. The page only says "a stream that stays open for 15 s gets one more frame in the trace". The viewer calls it `event no data`. A newcomer cannot tell that this is a keep-alive that a client must skip. | Add two sentences: a line that starts with `:` is a comment (here a ping every 15 s) and carries nothing; `event:` names the kind of the event. Name the extra frame. |
| F3 | unclear | Lesson 03, Goal and step 4 | Answers are given away. The Goal says "A drop does not pause a task", which answers `predict-leave` before "Predict". Step 4 says "`lastChunk` ends the artifact, not the task" and "The client gets three parts and joins the text itself", which answer both "Check yourself" questions. | Move the sentence in the Goal after step 4, or drop the question. Ask the check questions in a form that needs a new step of thought. |
| F4 | unclear | "When a stream ends" (table) | The rows are "has ended", "waits for input" and "is in any other state: subscribes again". Lesson 02 names `AUTH_REQUIRED` but never says what it means. By the table a client would subscribe again. I could not tell if that is right. | Name `AUTH_REQUIRED` in a row. |
| F5 | unclear | Predict `predict-parts`, `predict-again` | Both rest on the task ending after the second `lab-next`. Before "Predict" the page says only that each `lab-next` makes one more piece. It does not say that there are three pieces and that the third ends the task. | Say that the artifact has three pieces and the task ends after the last, or ask the reader to assume it. |
| F6 | wrong (small) | "Run": "An extra call shifts the numbered notes and the answers." | I ran step 1 twice. The notes did shift (`frames: 34; without a note: 5`). The answers did not change and the command exited 0. | Say "may shift", or say which calls change the answers. |
| F7 | unclear | Output of `labtap.answers` for lesson 03 | "in your trace" shows fragments that do not answer the question: `"Paris "` for `check-whole`, `true` for `check-finished`, `"is the "` for `predict-missed`. | Label each value with what it is, or show the joined text. |

## Predict and check questions

Score: 7 of 7 right.

| Question | My answer, written before running | Real answer | Verdict | Given away before? |
| --- | --- | --- | --- | --- |
| predict-first | A `task` event, the whole task, state SUBMITTED | The task, state SUBMITTED | right | I had seen step 1's output (deviation 3) |
| predict-leave | No, the task goes on | No, it is still WORKING in step 4 | right | yes, in the Goal (F3) |
| predict-missed | Part of the snapshot, not sent again | Part of the snapshot, second part | right | partly: the Goal defines "snapshot"; step 2 says there is no `id:` |
| predict-parts | One artifact, three parts | One artifact, three parts | right | no |
| predict-again | An error, since the task has ended | `-32004`, plain JSON | right | no |
| check-finished | The `artifactUpdate` with `lastChunk` true, not the status event | The same | right | yes, step 4 (F3) |
| check-whole | Snapshot parts, then the parts of later appends for the same `artifactId`, joined in order | The same | right | yes, step 4 (F3) |

## What a client does when its stream breaks, and why

The task does not depend on the stream, so the client does not cancel or resend. It keeps the task's
id from the first event. These events have no `id:` line, so it cannot ask for the missed events
again. It calls `SubscribeToTask` with the task's id. The first event is the task as it is now, so
the client replaces its copy with it, then applies the new events (`append` adds parts to the
artifact with the same id). Status messages sent while it was away may be gone. If the task has
ended, subscribe returns `-32004`; then the client should call `GetTask` to get the result. This
last step is my inference from steps 5 and 6: the page does not say it (F1). If the task waits for
input, the client answers it. Every event may carry an `error`, even after HTTP 200.

## Effort per section

Rough times.

| Section | Time | Note |
| --- | --- | --- |
| Clone, Setup, lessons 01 and 02 | under 1 min | bootstrap took 1 s with a warm package cache |
| Lesson 03 predictions and steps 1 to 6 | about 45 s | no stalls |
| Read the trace, source reading | about 30 s | |
| Experiments and check questions | about 30 s | |
| Extra tries (skipped step, repeat) | about 1 min | includes a 25 s wait |
