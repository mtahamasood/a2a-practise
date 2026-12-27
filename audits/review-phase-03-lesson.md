# Phase 3 review: the lesson texts

- Reviewer: independent adversarial reviewer (Claude Opus 5.6); did not write these texts
- Date: 2026-12-27
- Commit: 61edb50, branch `phase-03-spec`
- Scope: lesson 03, its answers and walkthrough, its two tests (C7), `RecordedStreamsTest` (C6), and
  the lines that commit changed in `README.md`, `specs/tech-stack.md` and lessons 01 and 02
- Contract: phase 3 D5, D6, C6, C7 and the not-done conditions; `vendor/spec`; the TCK's agent

## What I ran
- A copy of 61edb50 with other ports. G9's runner on lesson 03, 6 times: passed each time.
- Steps 1-6 typed into an interactive `bash`: same output. Step 4 without step 3: it hangs, as said.
- A dropped stream whose task ended before the client came back; a stream left open for 15 s.
- The C6 tests, 8 times with the CPU shared: passed each time. Five mutants of C7.
- The new texts for L1-L6, L7's first and L8's second, in a copy together: G9's runner passes. With
  L8's first added, every citation resolves. The copy has no pinned submodules, which G8 reports there
  and not in the worktree. The other new texts (L7's second, L8's third, L10) were not run.

## Counts
Blocker 0, major 1, minor 9. Line numbers without a file are the lesson's.

## Major
### L1 `:12` - "A2A sends a stream in the form called Server-Sent Events" is false for gRPC
It is true for JSON-RPC (§9.1) and HTTP+JSON (§11). Section 10.7 says "gRPC streaming uses server
streaming RPCs for real-time updates". The sentence stands in the definitions and has no limit. New:
> Over JSON-RPC, which you use here, A2A sends a stream in the form called *Server-Sent Events*
> (SSE). Over gRPC it uses gRPC's own streams.

## Minor
### L2 `:572-579` - experiment 2 leaves out the text that speaks most directly
The lesson says that only the HTTP+JSON section names an interrupted state, and that the JSON-RPC
section says nothing. But the streaming guide, which this lesson cites four times and which describes
JSON-RPC events, says: "When a task reaches a terminal or interrupted state (e.g., … or
`INPUT_REQUIRED`), the server closes the stream". A reader now thinks that nothing covers this case
for JSON-RPC. D5 has the same gap. Before "This agent was seen to close it." add:
> The guide to streaming, which is not the specification, says the same as 11.7:
> `spec:docs/topics/streaming-and-async.md` "When a task reaches a terminal or interrupted state".

Leave lines 300-303, on `SubscribeToTask`, as they are: more there would touch J2.

### L3 `:290-298` - the table fails a client whose task ended during the drop
The rule is "look at the task's last state". After a drop, that is the last state the client *saw*.
Reproduced: drop after the first piece, two `lab-next`, then the table's "subscribes again". The
reply is `-32004`, and only `GetTask` gives the result. The lesson never joins the two. After the
table add:
> After a drop, the last state you saw may be old. If the task has ended meanwhile, `SubscribeToTask`
> returns `-32004`, as in step 6. Then `GetTask` gives you the task with its whole result.

### L4 `:145, :232-233` - a reader will wait for `lastChunk`
Step 2 says "No line says that the artifact … is finished", and step 4 says that `lastChunk` ends the
artifact. But step 1's artifact was complete and had no `lastChunk` either (seen in the run). A client
that waits for it there waits for ever. After "the task ended with the event after it." add:
> Do not wait for `lastChunk`: the artifact of step 1 was complete without it. The end of the task is
> the sure sign.

### L5 `:19` - "A drop does not pause a task" gives away predict-leave
The author's suspicion is right: a task that is not paused is not canceled. The sentence is there to
say that the wait is not caused by the drop, and that can be said without the answer. New:
> It waits in the same way while a client still listens, so its wait has nothing to do with the
> connection. A real agent does not wait for anyone to listen.

Move "A drop does not pause a task." to the end of step 3, after "although no client listens to it."
D5 asks for the sentence before Predict, so D5 needs the same change. No other Predict answer is given
away before its question. The number of parts can be worked out from the text, which is fair.

### L6 `:235-238` - every agent is said to serve many streams of a task
"A task may have more than one stream at a time" is the agent's choice: §3.5.2 says "An agent MAY
serve". And a stream that opens later does not get the earlier events, as step 4 has just shown. New:
> An agent may serve more than one stream of a task at a time:
> `spec:docs/specification.md` "An agent MAY serve multiple concurrent streams".
> From the moment it opens, each gets the same events as the others:

### L7 `:123, :597-606` - two habits of the agent are not named as such
- `event: error` is a new kind of line, and nothing explains it. The SDK adds it, and A2A does not
  mention it. A newcomer may look for that line and not for the JSON. Before "The third event" add:
  > The line `event: error` gives the event a name, which is part of SSE. This agent adds it, and A2A
  > does not ask for it, so look into the JSON.
- The extra frame after 15 s (seen: a line `: ping - <time>`, shown as `event no data`) is this
  agent's too. Line 123: "But this agent writes an empty comment, `: ping`, after 15 s without an
  event. That is one more frame in the trace, which shifts the numbered notes."

### L8 `:610` and two more places - evidence that does not show its claim
- Line 610 says that the first piece has `append`. The cited line is only the `if` above it. Cite
  `tck:sut/a2a-python/sut_agent.py` ")], append=True)", which is in that file once.
- `docs/lessons/03-streaming.answers.json:42`, check-whole: the evidence is `"Paris "`, which the
  client had before. Use `"at": "/result/task/artifacts/0/parts"` and
  `"value": [{"text": "Paris "}, {"text": "is the "}]`.
- `docs/walkthrough/03-streaming.md:117-119`: the citation is about events inside one stream, not
  about the view. Before it add "Inside one stream the order is fixed; between two it is not." The
  note also says "the pieces it let go"; it let go one piece.

### L9 `tests/test_lessons.py`, C7 - a question can go without a failure
I removed predict-missed, the lesson's main question, from the lesson and from the answers file. Both
C7 tests pass, and so does G9's runner. D6 fixes the seven questions, and C7 says "its answers exist".
Add to `test_lesson_03_shows_notes_check_schema_and_answers`:
```python
        answers = ROOT / "docs/lessons/03-streaming.answers.json"
        self.assertEqual(
            [entry["id"] for entry in json.loads(answers.read_text("utf-8"))],
            [
                *("predict-first", "predict-leave", "predict-missed"),
                *("predict-parts", "predict-again", "check-finished", "check-whole"),
            ],
        )
```
The comparison is true for the file as it is and false for the mutant; the test itself was not run.

The three experiments can also be removed with both C7 tests passing. C7's row does not claim them, so
this is a gap in the row; a check that three blocks send to port 9997 would close it.

### L10 Small things in the documents
- `specs/tech-stack.md`, the line on the frame schema check: "in G9 as a block of lesson 02" is now
  also true of lesson 03. New: "as a block of lessons 02 and 03".
- `README.md:23`: "*Next* is phase 3b" has emphasis for no reason. New: "Phase 3b, push
  notifications, comes next."

## What held up
- Ends of streams: §3.1.2, §3.1.6, §9.4.2 and §11.7 are quoted correctly, each for its own method and
  binding. The other citations support their sentences, except those in L8.
- Snapshot, no replay, lost status messages, `append`, `referenceTaskIds`, `-32004`: right, and the
  habits `lab-stream`, `lab-next` and "answers once saved" are named as habits.
- Every item of "What the texts must get right" is there. L2-L7 are about how some are put.
- Output: the same on each run. In all 6 runs the reply to `lab-next-2` came before the stream's end.
  The lesson says that it may come after, and its `expect` fixes neither.
- 27 frames, a fitting note under each, none unused. All seven answers are correct.
- C6: no hang and no race found. The SDK saves a change before it sends it, and each wait has a limit.
- J2: the lesson says no more than D5 requires.

## Not covered
- The full gate, G9 on its own ports, J1, shells other than `bash`, Ctrl-C by hand in step 2.
- The reply to `lab-next-2` after the stream's end: not seen here, taken from the spec's own runs.
- New mutants of C6; `labtap/` and `labagent/`, which had their own review.
