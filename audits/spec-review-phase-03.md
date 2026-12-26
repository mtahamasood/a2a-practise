# Spec review: phase 3 (a2a-practise @ 13c7c1e)

Reviewer: adversarial subagent (Opus), 2026-12-27. Scope: `specs/phases/03-streaming-and-push/*`. Contract: the constitution, the phase 2 spec and the code it builds on, the pinned A2A spec and TCK, `a2a-sdk` 1.4.1. The author's probes were read, not relied on.

**What I ran** (in a scratch copy of the commit; no whole gate, no TCK run). I wrote D1-D4 again from the text alone, then ran them:
- D1's flow (stream, drop, `lab-next`, `SubscribeToTask`, `lab-next`) through the tap, 60 times quiet and 60 times with the CPU shared.
- A lesson with the spec's two shell blocks taken from the file as they stand, through G9's runner: 18 of 18 passed, 6 of them with the CPU shared. Step 2's block also ran in an interactive `bash`.
- Every TCK prefix but the one left out and every `lab-` behaviour as a stream, a dropped stream, and `SubscribeToTask` on a running, a finished and an unknown task: 140 frames through the schema check, with and without D3.
- Mutants of C1, `mypy --strict` on `stored`, a store that is slow to save, a half-closed connection, streams on tasks that exist, G7 with a `03b` folder, and the count of each citation.

**Counts:** 0 blocker, 4 major, 11 minor.

**What held.** The snapshot had two parts and then only the third piece and `COMPLETED` came, 120 of 120. The CR LF rule is needed and is enough. The lesson's trace has 27 frames. Two connections have no fixed order: the reply came after the stream's end once in 60 with the CPU shared. The SSE comment comes at 15.0 s, a message to a `WORKING` task gets no reply in 5 s, and `streaming: false` gives `-32004` for both methods. `test_unchecked_frames_are_faults` passes unchanged with D3. G7 sorts `03b-…` after this folder. All eight citations occur exactly once.

## Major

**M1. The lesson is told to teach a rule that this agent does not keep, from a section about another binding.** D5 says "An agent also ends the stream when the task only waits (experiment 2)", and "The lesson cites both, and says that the agent follows the second".
- The sentence is true for the stream that `SendStreamingMessage` opened. It is not true for every kind of stream of the same task on this agent. I had two streams open on one task when it came to wait: they did not end alike. (Which one did what is in the hand-back and not here, because it touches J2.)
- So "Each gets the same events" needs a limit too: the events are the same, the end is not.
- §11.7 is "HTTP+JSON/REST Protocol Binding". This agent speaks JSON-RPC only, and §9.4.2 says nothing about when the stream closes. §3.1.6 names only the four ends of a task.
- A learner who takes the sentence as written gives a wrong answer in J2. By R36 that is a fault of the lesson.

*Fix (D5, third bullet of "What the texts must get right"):* "The end of a stream and the end of a task are two things. A client that leaves does not stop the task. This agent ends the stream of a `SendStreamingMessage` when its work on that message is done, also when the task then only waits (experiment 2). That says nothing about a stream from `SubscribeToTask`: §3.1.6 ends that one when the task ends."
*Fix (experiment 2, last two sentences):* "§3.1.2 names only the four ends of a task. §11.7, on the HTTP+JSON binding, also names an interrupted state; the JSON-RPC section says nothing. The lesson cites both, says which binding §11.7 is about, and says what this agent was seen to do."
*Test (C6):* the recording asserts how each of two streams on a task that waits goes on, by its events, before the task is ended.

**M2. C1's test, built as the row says, does not catch C1's second mutation; and `stored` rests on a method for tests.** The row says "with `stored` replaced by one that logs". I built that, and the mutant "set the event before `stored`":

| `stored` is replaced by | correct code | mutant |
| --- | --- | --- |
| one that only logs | piece, `stored`, Message | piece, `stored`, Message: **the same, passes** |
| one that is held until the test lets it go | `lab-next` has not answered | `lab-next` has answered: fails |

A replacement that never gives up control cannot show the fault. The author's own probe gives it up three times, and the text does not say so.

There is also a better way than `test_only_join_incoming_queue()`. The SDK's public `TaskStore.save` is the moment that D1 wants to wait for. A subclass of `InMemoryTaskStore`, about 12 lines, says when a task was saved, and `lab-stream` waits until the saved task holds the piece, or is `COMPLETED`. It gave 40 of 40 right. It also makes the outcome testable, which D1 says it is not: with a save that takes 10 ms and no wait, `GetTask` was behind after one or both `lab-next` in 40 of 40 runs; with the wait, in none of 40.

As written, `stored(event_queue)` also fails G2: the `EventQueue` that `execute` gets "has no attribute" `test_only_join_incoming_queue`, and none called `queue`.

*Fix (D1, "Stored"):* "`labagent/store.py` has a `LabStore(InMemoryTaskStore)`: `save` saves, keeps a copy of the task and wakes who waits; `until(task_id, seen)` waits until the saved task satisfies `seen`. `build_app` gives the same store to the handler and to `LabExecutor`. After the second piece `lab-stream` waits for a saved task with two parts, after the last for one that is `COMPLETED`, and only then sets the event." Drop "so C1 tests the order of the calls and not the outcome".
*Fix (C1):* "…answers only after that step is stored (in the test's own process, with a store whose `save` is held until the test has seen that `lab-next` has not answered)".
If the owner keeps `stored`: write "replaced by one that waits for an event that the test sets", and say that the function first asserts an `EventQueueSource` from `a2a.server.events.event_queue_v2`.

**M3. With `--by-connection` the lesson's diagram shows the effect before its cause, and nothing in it says so.** From the lesson's own trace, frames 18 to 23:

| Plain view (the same in all 10 runs compared, 6 with the CPU shared) | `--by-connection` |
| --- | --- |
| snapshot | snapshot |
| **`SendMessage` request (`lab-next-2`)** | `artifactUpdate` |
| `artifactUpdate` | `COMPLETED` |
| `COMPLETED` | stream end |
| `SendMessage` reply | **`SendMessage` request (`lab-next-2`)** |
| stream end | `SendMessage` reply |

A sequence diagram is read as time from top to bottom. Here the third piece stands above the message that let it go, which is the point of step 4. In the timeline the milliseconds at least go backwards; the Mermaid text has no time and no connection. D2 is right that the protocol fixes no order, and the option is a fair way to a stable block. But the lesson opens the second connection *after* the snapshot and *before* the piece, and the printed order hides that.

*Fix (D2, add):* "With `--by-connection`, `--mermaid` prints `Note over Client,Agent: connection <n>` before the first arrow of each connection. Inside a connection the order is time; between two it is not." *(D5, the bullet on two connections, add)* "It says that in this view `lab-next-2` stands below the piece that it let go, and that the `ms` column shows the real order."
*Fix (C3):* add "and the diagram names each connection before its first arrow"; mutation "leave the line out".

**M4. The split takes push out of the raw client's exit criterion, and R37 does not say so.** Row 3 today: lesson 03 covers streaming *and push*, and the raw client "runs the lesson 01-03 tour". So the raw client's tour includes push. The new row 3b keeps the words "lesson 01-03 tour", but push is now lesson 04. A raw client that never sets up a push notification would meet it. Phase 6 then compares the SDK's client on "the same tour".

*Fix (row 3b, end):* "…a raw Python client (no SDK) runs the lesson 01-04 tour." The outline's "for the tour of lessons 01-03" changes with it. If the smaller tour is wanted, R37 says: "The raw client's tour no longer includes push."

## Minor

- **m1** A wrong fault is recorded against the SDK *(run)*. A stream on a task that exists begins with a `statusUpdate` because the executor sends no Task. I had an executor send `context.current_task` first: the stream then began with the Task (the SDK logs "already exists. Ignoring task replacement" and passes it on). So the TCK's and the lab's executors break §3.1.2 here, D1's "task (if there is none yet)" included. *Fix (Scope, first bullet):* "…begins with a `statusUpdate` *(run)*, because neither the TCK's executor nor the lab's sends the Task again. An executor that sends `context.current_task` first gets it *(run)*; the SDK then logs an error."
- **m2** `lab-next` can report a step that nobody took. Three sent at once, with two steps left, all answered `One step further.` *(run)*. A cancel would do the same to one that waits, by "sets every event still in it". C1's "each `lab-next` moves it one step, and answers only after that step is stored" is then false. *Fix (D1, "The end"):* "The queue holds a future each. A step that is stored gives it `True`; the `finally` gives `False` to every one left, and `lab-next` then answers `No task here waits for a step.`" *(C1)* a third `lab-next` says so.
- **m3** `test_cancel_frees_a_waiting_next`: while the stream waits for a `lab-next`, none can be waiting, so the test has to make that state, and the row does not say how. *Fix (C1):* "a cancel while a step is being stored, with the store held, frees the `lab-next` that waits for it; one sent after the cancel is answered too".
- **m4** D3 lets one real cut pass. After a half-close by the client, a stream that the *agent* breaks off is still named "cut by client" (R30). Run with a fake agent: a fault today, `schema: ok (4 frames)` with D3. So "A stream cut by the agent … stays a fault" (D3, C4) is not always true. No client in the lab half-closes. *Fix (D3 and R40, add):* "After a half-close by the client the label cannot tell who cut (R30), so such a stream passes too."
- **m5** `labtap.schema` numbers its faults by the trace, and the lesson's view numbers by connection. Frame 19 is the `SendMessage` request in one and the `artifactUpdate` in the other. *Fix (D2):* "`labtap.schema` keeps the trace's numbers. Its faults name the label too, and the help text of `--by-connection` says that the numbers differ."
- **m6** The lesson is to show the plain view "with `…` for the lines". G9 refuses that: "an expect of only `…` checks nothing" *(run)*. It would also be a fifth block, and D5 says four. *Fix:* "a fifth block shows the plain view of the last lines; its `expect` holds the snapshot and the `GetTask` reply, with a line of only `…` between them".
- **m7** J2 question 3 is not a new question. Check yourself asks how a client with only step 4's stream gets the whole text, with the answer in the answers file. It breaks "on things that the lesson does not run", and D5's bullets hold its answer. *Fix:* take another fault, for instance: "Debug: a client lost its stream after the first piece and went on. Its text comes out as `Paris Paris is the capital.`, and `ListTasks` shows one task more than expected. What did it do?" I ran the case behind it, and it gives that text.
- **m8** D1 says the text for an unknown prefix names all six. The test that exists looks for four names, and no row names it. *Fix (C1, Checks):* add `tests/test_executor.py::LabExecutorTest::test_unknown_lab_prefix_fails_the_task`, "with all six names".
- **m9** The split leaves old lines standing. The roadmap says "Phases 0-3 are the core lab. Phases 4-7 each start only on an owner go/no-go", so 3b is in neither group. The README says "Next is phase 3, streaming and push notifications". Lesson numbers stop being phase numbers from 04 on. *Fix (Build order 1):* "…rows 3 and 3b, and the line on the core lab: Phases 0-3b are the core lab, and 3b needs no go/no-go. The README's *Next* line. One line says that lesson 04 belongs to 3b and that phase 4 ships lesson 05."
- **m10** The split does not weigh the other cut: the raw client with streaming, push alone. See below. *Fix (The split, add):* one *Rejected* line with the reason.
- **m11** "The draft's 111 frames, one stream for each prefix" *(run)* left out `lab-work`, `lab-stream` and `lab-next`: the author's probe does not send them. They pass too (my 140 frames). C6 needs a way to end `lab-work`. *Fix (C6):* "`lab-work` is ended with `CancelTask`, `lab-stream` with two `lab-next`".

## The split

**The best case against it.**
1. The numbers do not force it. Phase 2 was approved at 3,000 lines, unsplit, and came to 2,321. At the same rate 3,300 becomes about 2,550. "About 16" rows against "about 15 at most" is no breach. The spec says itself that usage would not force it.
2. It costs a whole close, and R7 lets none of it slip.
3. The core lab is unfinished for longer, and an owner may stop at a phase that looks complete.
4. The raw client is a small SSE reader. Streaming is where it belongs, and step 1 already builds most of one as a test helper.

**My view: split, and split here.** The reason that counts is not the size but the kind. Push changes the card, lesson 01's output, G5's allowlist and the way into the schema check, and it has open questions (the `null` answer, the media type). Streaming touches none of those. In one phase, a stop point in push would hold up a finished lesson. A review of both would have to cover four changed gates and tools as well as two ideas. The first part has one clear goal and meets it alone: all of row 3's streaming words are in lesson 03, and each step ran. The core lab is not complete after it, and the roadmap has to say so (m9). M4 is the only criterion that got lost.

The other cut (raw client here, push alone) would even out the sizes, about 1,800 and 1,500. But its tour would lack push, or would have to be opened again. I would keep the draft's cut. The text should lead with the kind of change, and put the numbers second.

## Loosened rules

- **D3** is right in substance; its one gap is m4. The two mutations in C4 are caught by a natural test.
- **D4** is narrow enough: a CR in the middle of a line still counts. Lessons 01 and 02 keep their blocks.
- **G5, G7 and the card** do not change. R37-R40 cover each locked choice that does, but for M4 and m9.

## Verdict

**Ready after fixes.** The design works: the flow, the shell blocks and the four small changes ran from the text, also with the CPU shared. M1, M3 and M4 are changes of wording, with one line of output for M3. M2 changes one helper and one test. None of them changes the scope or needs a second full review; a check of the changed paragraphs is enough.

## Not covered

- The TCK run with push on (81 and 139), and the other *(run)* facts of the 3b outline. They are not approved with this spec. Only §4.3.3's media type was looked up.
- "150 rounds" and "18 of 150": done 60 times each. The direction is confirmed, the rate is not.
- The lesson from a clean clone, the drawing of the diagram on GitHub, and the usage and line figures quoted from phase 2.
