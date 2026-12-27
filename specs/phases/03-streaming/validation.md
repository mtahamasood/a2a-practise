# Phase 3 — Streaming: validation

The review profile is in `tech-stack.md`. C rows name their checks in the form G7 reads; the checks
that do not exist yet are pending (R26). A *claim* row is seen failing once, by each mutation in its
last column or a better one, recorded in the Result as
`C<n> — <file>: <mutation> — <check that failed> — <commit>`.

## Claim code

`labagent/store.py`, and the changes to `labagent/executor.py`, `labtap/show.py`, `labtap/schema.py` and `tools/lessons.py`.

Tests wait for events, never for a time. **No test compares the order of frames on two connections.** A
test that needs a stream to stand still uses `lab-stream`, and moves it with `lab-next`. A test that
must show that something has *not* happened yet does it in its own process: it holds the store's `save`,
gives the event loop a fixed number of turns (`asyncio.sleep(0)`, which waits for no time), and looks.

## C. Correctness

| Row | Claim | Checks | Claim? and mutation |
| --- | --- | --- | --- |
| C1 | `lab-stream` sends the task, `WORKING` and the first piece, and then nothing until a `lab-next` names it. `lab-next` answers `One step further.` only after its step is saved: with the SDK's handler in the test's own process and a store whose `save` of the second piece is held, it has not answered, and after the release it has, and `GetTask` shows two parts; the same holds for the last step and the save of `COMPLETED`. One `lab-next` moves every task that it names by one step, also one that it names twice. Of three sent at once, one is told that no task waits, and so is one that names no running stream. A cancel while that `save` is held frees the `lab-next` that waits for it, with the same answer; the task ends as `CANCELED`, and a `lab-next` sent later is answered too. The text for an unknown prefix has all six names | `tests/test_executor.py::LabStreamTest::test_stream_waits_for_each_step`, `tests/test_executor.py::LabStreamTest::test_next_answers_after_the_step_is_saved`, `tests/test_executor.py::LabStreamTest::test_last_next_answers_after_the_end_is_saved`, `tests/test_executor.py::LabStreamTest::test_next_moves_each_named_task_one_step`, `tests/test_executor.py::LabStreamTest::test_next_without_a_step_to_take_says_so`, `tests/test_executor.py::LabStreamTest::test_cancel_frees_a_waiting_next`, `tests/test_executor.py::LabExecutorTest::test_unknown_lab_prefix_fails_the_task` | yes: send all pieces at once; set the future before the wait for the save, at the second and at the last piece; use only the first task named; leave out the `finally`; give `True` in the `finally` |
| C2 | After a stream is dropped at the first piece and one `lab-next`, `SubscribeToTask` sends the task first, with both parts, then only the third piece and `COMPLETED`, and ends; `GetTask` then shows one artifact with three parts | `tests/test_executor.py::LabStreamTest::test_dropped_stream_then_snapshot_then_new_events` | yes: send the third piece without `append`; send the third piece before the wait |
| C3 | With `--by-connection`, two traces that differ only in how two connections interleave print the same labels, numbers, notes and diagram; inside a connection the order stays, also for events of one record; the diagram names each connection before its first arrow; without the option the order is the trace's and the diagram has no such line | `tests/test_show.py::ByConnectionTest::test_two_interleavings_print_the_same`, `tests/test_show.py::ByConnectionTest::test_order_inside_a_connection_stays`, `tests/test_show.py::ByConnectionTest::test_diagram_names_each_connection`, `tests/test_show.py::ByConnectionTest::test_plain_view_keeps_the_order_of_the_trace` | yes: leave out the sort; sort by connection and label; always sort; leave the connection's line out |
| C4 | A stream that the client left passes the schema check; it is a fault if an event in it is unended; a stream labelled as cut by the agent or by the tap, and a reply cut by the client, stay faults | `tests/test_schema.py::EnvelopeTest::test_stream_the_client_left_passes`, `tests/test_schema.py::EnvelopeTest::test_other_cuts_are_faults` | yes: pass every cut stream; do not look at the unended event |
| C5 | The lesson runner does not compare a CR directly before a line's LF, and does compare any other CR | `tests/test_lessons.py::LessonsTest::test_carriage_return_at_a_line_end_is_not_compared` | yes: drop every CR; drop none |
| C6 | Every frame passes the schema check in a recording of one stream for each `lab-` behaviour (`lab-work` ended with `CancelTask`, `lab-stream` with two `lab-next`) and for each prefix in the TCK's executor but `test-resubscribe-message-id`, of a dropped stream, and of `SubscribeToTask` on a running, a finished and an unknown task. The recording also holds one stream of each streaming method on a task that comes to wait, and the test asserts how each goes on, by its events, before the task is ended | `tests/test_schema_e2e.py::RecordedStreamsTest::test_every_stream_passes_the_schema`, `tests/test_schema_e2e.py::RecordedStreamsTest::test_two_streams_of_a_task_that_waits` | yes: take D3's rule out |
| C7 | Lesson 03, its walkthrough and its answers exist; its `run` blocks hold `labtap.show --by-connection` with `--notes` and with `--mermaid`, the plain `labtap.show`, `labtap.check`, `labtap.schema` and `labtap.answers`; the frames in its `mermaid` expect block are, in order and under their connections, those of D5's table, with the drop and the second `lab-next`, and G9 ties that block to a real run; every frame has a note; the seven questions and the three experiments are there | `tests/test_lessons.py::LessonsTest::test_lesson_03_shows_notes_check_schema_and_answers`, `tests/test_lessons.py::LessonsTest::test_lesson_03_shows_every_step`, `docs/lessons/03-streaming.md`, `docs/lessons/03-streaming.answers.json`, `docs/walkthrough/03-streaming.md` | yes: remove the `labtap.schema` block on the lesson's trace; remove step 3 with its notes and question; remove one note; remove one question |

The TCK's MUST level (G5) and the running of the lesson (G9) are gates and have no row.

## M. Measurements (recorded in the Result, not gates)

- **M1** Cost: the phase's lines and usage from the cost log (R12), against `requirements.md`.
- **M2** Wall time of the whole gate, and of G9 alone.

## J. Judgement

- **J1** Learner walk: a fresh agent that has done nothing in this repo starts at the README in a
  clean clone and follows lesson 03. Its brief gives away no answer. Its stalls and wrong answers
  are committed as `audits/learner-walk-phase-03.md`.
- **J2** Owner check, about 15 minutes, on things that the lesson does not run. Each is predicted in
  writing first; 1 and 2 are then run, and 3 is answered from the lesson. The evaluator gets the right
  answers by running them too. They are not in this file, and the lesson's builder is not told them.
  1. Predict: a task waits for input, and a client subscribes to it. Another client then answers with
     a `tck-stream-artifact-text-` message. What does the subscriber get, from first to last?
  2. Predict: two clients listen to one working task. One loses its connection. Then a third client
     cancels the task. What does the client that is still there get?
  3. Debug: a client lost its stream after the first piece and went on. Its text comes out as
     `Paris Paris is the capital.`, and `ListTasks` shows one task more than expected. What did it do?

  If the owner waives J2, R36's lesson test takes its place. The Result then says "lesson tested, the
  owner's understanding not checked".
- **J3** The lesson's diagram is looked at once on GitHub, and draws.

## E. Not-done conditions

Not done if: the TCK, its executor or the SDK was edited; the card, the G5 allowlist or its minimum
changed; a test or a lesson block sleeps or races for a state; a test or an `expect` block fixes an
order that the protocol leaves open between two connections; a schema rule was loosened to let a frame
pass, other than D3's; a frame of the lesson has no note; the diagram of lesson 01 or 02 changed;
the lesson says that a missed event is sent again, that the end of a stream is the end of a task, or that `lab-next` is part of A2A; the output of lessons 01 or 02 changed; run
output is tracked; a check is still pending in G7; the Result cites no passed CI run of `main`; or the
cited run's commit does not say `- Status: closed`.

## Result

- Status: closed

Seen to fail (each mutation applied by hand, then reverted):

- C1 — `labagent/executor.py`: all pieces sent at once — `tests/test_executor.py::LabStreamTest::test_stream_waits_for_each_step` — `628cd35`
- C1 — `labagent/executor.py`: the future set before the wait for the save — `tests/test_executor.py::LabStreamTest::test_next_answers_after_the_step_is_saved`, `tests/test_executor.py::LabStreamTest::test_cancel_frees_a_waiting_next` — `628cd35`
- C1 — `labagent/executor.py`: the `finally` left out — `tests/test_executor.py::LabStreamTest::test_cancel_frees_a_waiting_next`, `tests/test_executor.py::LabStreamTest::test_next_without_a_step_to_take_says_so` — `628cd35`
- C1 — `labagent/executor.py`: `True` given in the `finally` — `tests/test_executor.py::LabStreamTest::test_cancel_frees_a_waiting_next`, `tests/test_executor.py::LabStreamTest::test_next_without_a_step_to_take_says_so` — `628cd35`
- C1 — `labagent/executor.py`: the last future set before the save of `COMPLETED`, or before the third piece is sent — `tests/test_executor.py::LabStreamTest::test_last_next_answers_after_the_end_is_saved` — `38cfb79`
- C1 — `labagent/executor.py`: only the first task named moved; a task named twice moved twice — `tests/test_executor.py::LabStreamTest::test_next_moves_each_named_task_one_step` — `38cfb79`
- C2 — `labagent/executor.py`: the third piece sent without `append` — `tests/test_executor.py::LabStreamTest::test_dropped_stream_then_snapshot_then_new_events` — `38cfb79`
- C2 — `labagent/executor.py`: the third piece sent before the wait — `tests/test_executor.py::LabStreamTest::test_dropped_stream_then_snapshot_then_new_events` — `628cd35`
- C3 — `labtap/show.py`: the sort left out — `tests/test_show.py::ByConnectionTest::test_two_interleavings_print_the_same`, `tests/test_show.py::ByConnectionTest::test_order_inside_a_connection_stays`, `tests/test_show.py::ByConnectionTest::test_diagram_names_each_connection` — `d4ed457`
- C3 — `labtap/show.py`: sorted by connection and label — `tests/test_show.py::ByConnectionTest::test_two_interleavings_print_the_same`, `tests/test_show.py::ByConnectionTest::test_order_inside_a_connection_stays`, `tests/test_show.py::ByConnectionTest::test_diagram_names_each_connection` — `d4ed457`
- C3 — `labtap/show.py`: always sorted — `tests/test_show.py::ByConnectionTest::test_plain_view_keeps_the_order_of_the_trace` — `d4ed457`
- C3 — `labtap/show.py`: the connection's line left out — `tests/test_show.py::ByConnectionTest::test_diagram_names_each_connection` — `d4ed457`
- C3 — `labtap/show.py`: connections sorted as text — `tests/test_show.py::ByConnectionTest::test_order_inside_a_connection_stays` — `38cfb79`
- C4 — `labtap/schema.py`: every cut stream passed — `tests/test_schema.py::EnvelopeTest::test_other_cuts_are_faults` — `d4ed457`
- C4 — `labtap/schema.py`: the unended event not looked at — `tests/test_schema.py::EnvelopeTest::test_stream_the_client_left_passes` — `d4ed457`
- C5 — `tools/lessons.py`: every CR dropped — `tests/test_lessons.py::LessonsTest::test_carriage_return_at_a_line_end_is_not_compared` — `a6a1fb4`
- C5 — `tools/lessons.py`: no CR dropped — `tests/test_lessons.py::LessonsTest::test_carriage_return_at_a_line_end_is_not_compared` — `a6a1fb4`
- C6 — `labtap/schema.py`: D3's rule taken out — `tests/test_schema_e2e.py::RecordedStreamsTest::test_every_stream_passes_the_schema` — `404d4aa`
- C7 — `docs/lessons/03-streaming.md`: the lesson trace's `labtap.schema` block removed — `tests/test_lessons.py::LessonsTest::test_lesson_03_shows_notes_check_schema_and_answers` — `61edb50`
- C7 — `docs/lessons/03-streaming.md`: step 3 removed with its notes and question — `tests/test_lessons.py::LessonsTest::test_lesson_03_shows_every_step` — `61edb50`
- C7 — `docs/walkthrough/03-streaming.md`: one note removed — `tests/test_lessons.py::LessonsTest::test_lesson_03_shows_notes_check_schema_and_answers` — `61edb50`
- C7 — `docs/lessons/03-streaming.md`: one question removed, from the answers file too — `tests/test_lessons.py::LessonsTest::test_lesson_03_shows_notes_check_schema_and_answers` — `4272e6f`

CI:

- Green on `phase-03-spec` at `89dfb08`, the approved spec: run 52025698614.
- Green on `phase-03-spec` at `e12dace`, after build step 2: run 52028294263.
- Green on `phase-03-spec` at `61edb50`, the first run with lesson 03: run 52029516172.
- Green on `phase-03-spec` at `00b88a0`, after all reviews' fixes: run 52030513958.
- Green on `phase-03-spec` at `0f15cde`: run 52031097070.
- Green on `main` at `0f15cde`, the commit that closes the phase: run 52031299379.

M1, size and cost: about 1,850 lines added since phase 2: 186 of code, 785 of tests and about 880 of lesson
text and README, against an estimate of 1,500 (R37). The lesson text and the tests came out larger.

| Date | Work | Hours | Commits | Agent runs | 5h usage | 7d usage |
| --- | --- | --- | --- | --- | --- | --- |
| 2026-12-27 | spec, its review and approval | about 0.8 | `13c7c1e`..`89dfb08` | 1 spec writer (resumed once), 1 spec reviewer, 2 stand-ins | 13% to 27% | 0% to 2% |
| 2026-12-27 | build steps 2-4, reviews, walk, fixes, close | about 1 | from `a6a1fb4` | 5 builders (2 resumed), 2 reviewers, 1 walker, 2 stand-ins | 27% to 43% | 2% to 4% |

M2: with its independent parts side by side the whole gate takes 49 s, and G9 29 s of that; in CI, one
part after the other, the gate takes 114 s.

Review round: two parts, by Opus at high effort on work that Sonnet built:
`audits/review-phase-03-code.md` (1 major, 5 minor) and `audits/review-phase-03-lesson.md` (1 major, 9
minor). All are fixed. One known limit was seen after them: a diagram draws `stream cut by client` as
an arrow from the agent; the label is right.

J1: `audits/learner-walk-phase-03.md`. The learner reached the end, and every block printed what the
lesson says. Seven findings, all fixed. All 7 answers were right, but the page had given some away; one
*Check yourself* question is still recall.

J2: waived, not passed (R36). The owner's words are A15's: "wherever you neeed my input , spawn two
agents [...] assume they are both me". They were said about the session's questions in general, and the
owner was not asked about this check on its own. **Lesson tested, the owner's understanding not
checked.** Both agents answered all three questions rightly; parts of the answers had no line in the
lesson, and those lines were added before the close. Evaluation: `audits/owner-check-phase-03.md`.

J3: looked at on GitHub on 2026-12-27, at `00b88a0`, at desktop and mobile width. The diagram draws, with
its seven connections named. Later changes did not touch it.
