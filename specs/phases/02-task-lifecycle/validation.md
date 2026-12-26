# Phase 2 — The task lifecycle: validation

The review profile is in `tech-stack.md`. C rows name their checks in the form G7 reads; the checks
that do not exist yet are pending (R26). A *claim* row is seen failing once, by the mutation in its
last column or a better one, recorded in the Result as
`C<n> — <file>: <mutation> — <check that failed> — <commit>`.

## Claim code

`labagent/executor.py`, `labtap/schema.py`, `labtap/value.py`, and the changes to
`labtap/frames.py` and `labtap/show.py`.

Tests wait for events, never for a time. A test that needs a task to be `WORKING` uses `lab-work`.
A test that must show that a call has *not* returned does it in its own process, by what was called.

## C. Correctness

| Row | Claim | Checks | Claim? and mutation |
| --- | --- | --- | --- |
| C1 | `lab-message` gives a Message with a `contextId` and no `taskId`, and leaves no task; `lab-ask` waits with a question; `lab-reject` rejects a new task and one that waits; the reply to `lab-work` says `WORKING` (read from the reply itself, not from a later `GetTask`), on a new task and on one that waits, `GetTask` then says the same, and a cancel gives `CANCELED`; an unknown `lab-` prefix fails the task | `tests/test_executor.py::LabExecutorTest::test_message_has_a_context_and_no_task`, `tests/test_executor.py::LabExecutorTest::test_ask_waits_with_a_question`, `tests/test_executor.py::LabExecutorTest::test_reject_ends_a_new_and_a_waiting_task`, `tests/test_executor.py::LabExecutorTest::test_work_lasts_until_canceled`, `tests/test_executor.py::LabExecutorTest::test_unknown_lab_prefix_fails_the_task` | yes: leave the `taskId` on the Message; start `lab-work` as `SUBMITTED`; send a new `WORKING` Task over one that waits |
| C2 | Every other `messageId`, and every cancel, reaches the TCK's executor, also on a task that a `lab-` message began; an agent with a `lab-work` task open exits 0 on SIGINT and SIGTERM | `tests/test_executor.py::LabExecutorTest::test_other_messages_reach_the_tck_executor`, `tests/test_labagent.py::LifecycleTest::test_signals_exit_zero_with_a_working_task` | yes: send a follow-up to the executor that began the task |
| C3 | A bare Task is labelled with its state and a list with its count; all of phase 1's labels stay the same | `tests/test_frames.py::FramesTest::test_bare_task_and_list_labels`, `tests/test_tap_e2e.py::RecordingTest::test_labels_of_the_lesson_calls_and_a_stream` | yes: leave out the rule for `status.state` |
| C4 | `#<n>` puts a note under the n-th frame with that label and wins over the plain note, which goes to the first frame that has none of its own; a note that no frame takes is named as not used | `tests/test_show.py::NotesTest::test_numbered_note_goes_to_that_frame`, `tests/test_show.py::NotesTest::test_plain_note_goes_to_the_first_frame_without_its_own`, `tests/test_show.py::NotesTest::test_numbered_note_without_a_frame_is_unused` | yes: put every numbered note under the first frame |
| C5 | `labtap.value` reads the last frame with the label; it prints a string bare and other values as JSON; a missing label or pointer prints nothing on stdout and exits 1; no trace exits 2 | `tests/test_value.py::ValueTest::test_the_last_frame_with_the_label_is_read`, `tests/test_value.py::ValueTest::test_string_is_printed_bare`, `tests/test_value.py::ValueTest::test_missing_value_exits_one_and_prints_nothing`, `tests/test_value.py::ValueTest::test_not_a_trace_exits_two` | yes: take the first frame; exit 0 on a missing value |
| C6 | Each rule inside a message is enforced: a missing required field, an empty required list, an unknown key, a snake_case key, `null`, an enum given as a number or unspecified, a `oneof` with no field or two, a timestamp with an offset, a wrong type; `ListTasks` may return no task and an empty `nextPageToken`, and `metadata` and `data` hold any JSON | `tests/test_schema.py::MessageTest::test_each_fault_is_named_with_its_pointer`, `tests/test_schema.py::MessageTest::test_no_matching_tasks_is_allowed`, `tests/test_schema.py::MessageTest::test_free_json_is_allowed` | yes: use Google's parser alone; accept every empty list |
| C7 | The envelope is checked: `jsonrpc`, the request's `id`, a known method, exactly one of `result` and `error`, the error's fields; a frame that cannot be checked is a fault, and frames with nothing to check pass; no trace exits 2 | `tests/test_schema.py::EnvelopeTest::test_each_envelope_fault_is_named`, `tests/test_schema.py::EnvelopeTest::test_unchecked_frames_are_faults`, `tests/test_schema.py::EnvelopeTest::test_frames_with_nothing_to_check_pass`, `tests/test_schema.py::EnvelopeTest::test_not_a_trace_exits_two` | yes: skip a frame that is cut; accept another `id` |
| C8 | The schema comes from the file in `vendor/spec`, not from the SDK; every frame of a recording of the real agent passes, over all behaviours that D5 names; compiling writes nothing in `vendor/` | `tests/test_schema.py::SourceTest::test_changed_proto_changes_the_verdict`, `tests/test_schema.py::SourceTest::test_compiling_leaves_vendor_clean`, `tests/test_schema_e2e.py::RecordedFramesTest::test_every_behaviour_passes_the_schema` | yes: read the SDK's descriptor |
| C9 | Lesson 02, its walkthrough and its answers exist; its `run` blocks hold `labtap.show --notes`, `--mermaid`, `labtap.check`, `labtap.schema` and `labtap.answers`; the replies in its `mermaid` expect block are, in order, those of D6's table, and G9 ties that block to a real run; every frame has a note | `tests/test_lessons.py::LessonsTest::test_lesson_02_shows_notes_check_schema_and_answers`, `tests/test_lessons.py::LessonsTest::test_lesson_02_shows_every_step`, `docs/lessons/02-task-lifecycle.md`, `docs/lessons/02-task-lifecycle.answers.json`, `docs/walkthrough/02-task-lifecycle.md` | yes: remove the `labtap.schema` block on the lesson's trace; remove step 2 with its notes and question |

The TCK's MUST level (G5) and the running of the lesson (G9) are gates and have no row.

## M. Measurements (recorded in the Result, not gates)

- **M1** Cost: the phase's lines and usage from the cost log (R12), against `requirements.md`.
- **M2** Wall time of the whole gate, and of G9 alone.

## J. Judgement

- **J1** Learner walk: a fresh agent that has done nothing in this repo starts at the README in a
  clean clone and follows lesson 02. Its brief gives away no answer. Its stalls and wrong answers
  are committed as `audits/learner-walk-phase-02.md`.
- **J2** Owner check, about 15 minutes, on things that the lesson does not run. Each is predicted in
  writing first and then run. The evaluator gets the right answers by running them too.
  1. Predict: a task waits for input and the client cancels it. What comes back?
  2. Predict: an answer is sent with a `taskId` that the agent never gave out. What comes back, and
     how many tasks are there afterwards?
  3. Debug: a client answered the agent's question. The first task still waits, and `ListTasks`
     shows a second task in the same context. What did the client leave out?

  J2 was waived in phases 0 and 1. **If it is waived again, the owner is asked to change the rule in a
  register row of its own**: the three questions go to one fresh agent that has read only the lessons. A wrong answer is
  a fault of the lesson and is fixed. The Result says "lesson tested, the owner's understanding not
  checked". This is weaker than an owner check, and says so.
- **J3** Both diagrams are looked at once on GitHub, and draw.

## E. Not-done conditions

Not done if: the TCK, its executor or the SDK was edited; the G5 allowlist grew; a test or a lesson
block sleeps or races for a state; a schema rule was loosened to let a frame pass, other than D5's
exception; a frame of the lesson has no note; the lesson calls `INPUT_REQUIRED` an end, a rejection
an error, or `-32004` or `-32002` a defect; lesson 01's output changed; run output is tracked; a check
is still pending in G7; the Result cites no passed CI run of `main`; or the cited run's commit does
not say `- Status: closed`.

## Result

- Status: closed

Seen to fail (each mutation applied by hand, then reverted):

- C1 — `labagent/executor.py`: the `taskId` left on the Message — `tests/test_executor.py::LabExecutorTest::test_message_has_a_context_and_no_task` — `30f0948`
- C1 — `labagent/executor.py`: `lab-work` started as `SUBMITTED` — `tests/test_executor.py::LabExecutorTest::test_work_lasts_until_canceled` — `30f0948`
- C1 — `labagent/executor.py`: a new `WORKING` Task sent over one that waits — `tests/test_executor.py::LabExecutorTest::test_work_lasts_until_canceled` — `30f0948`
- C1 — `labagent/executor.py`: `lab-work` ends by itself, at once or after 3 s — `tests/test_executor.py::LabExecutorTest::test_work_lasts_until_canceled` — `30f0948`
- C2 — `labagent/executor.py`: a follow-up sent to the executor that began the task — `tests/test_executor.py::LabExecutorTest::test_other_messages_reach_the_tck_executor` — `30f0948`
- C3 — `labtap/frames.py`: the rule for `status.state` left out — `tests/test_frames.py::FramesTest::test_bare_task_and_list_labels` — `b7fbd81`
- C4 — `labtap/show.py`: every numbered note put under the label's first frame — `tests/test_show.py::NotesTest::test_numbered_note_goes_to_that_frame`, `tests/test_show.py::NotesTest::test_plain_note_goes_to_the_first_frame_without_its_own` — `b7fbd81`
- C5 — `labtap/value.py`: the first frame taken — `tests/test_value.py::ValueTest::test_the_last_frame_with_the_label_is_read` — `30f0948`
- C5 — `labtap/value.py`: exit 0 on a missing value — `tests/test_value.py::ValueTest::test_missing_value_exits_one_and_prints_nothing` — `30f0948`
- C6 — `labtap/schema.py`: Google's parser alone — `tests/test_schema.py::MessageTest::test_each_fault_is_named_with_its_pointer` — `b06bc9a`
- C6 — `labtap/schema.py`: every empty list accepted — `tests/test_schema.py::MessageTest::test_each_fault_is_named_with_its_pointer` — `b06bc9a`
- C7 — `labtap/schema.py`: a cut frame skipped — `tests/test_schema.py::EnvelopeTest::test_unchecked_frames_are_faults` — `b06bc9a`
- C7 — `labtap/schema.py`: another `id` accepted — `tests/test_schema.py::EnvelopeTest::test_each_envelope_fault_is_named` — `b06bc9a`
- C8 — `labtap/schema.py`: the SDK's descriptor read — `tests/test_schema.py::SourceTest::test_changed_proto_changes_the_verdict` — `b06bc9a`
- C8 — `labtap/schema.py`: the exception for `ListTasksResponse.tasks` dropped — `tests/test_schema_e2e.py::RecordedFramesTest::test_every_behaviour_passes_the_schema` — `b06bc9a`
- C9 — `docs/lessons/02-task-lifecycle.md`: the lesson trace's `labtap.schema` block removed — `tests/test_lessons.py::LessonsTest::test_lesson_02_shows_notes_check_schema_and_answers` — `b897404`
- C9 — `docs/lessons/02-task-lifecycle.md`: step 2 removed with its notes and question — `tests/test_lessons.py::LessonsTest::test_lesson_02_shows_every_step` — `b897404`
- C9 — `docs/walkthrough/02-task-lifecycle.md`: a note removed and the lesson's count set to 1 — `tests/test_lessons.py::LessonsTest::test_lesson_02_shows_notes_check_schema_and_answers` — `b897404`

CI:

- Green on `phase-02-spec` at `41f246d`, after build step 1: run 51200746986.
- Green on `phase-02-spec` at `970ced0`, the first run with lesson 02: run 51202847867.
- Green on `phase-02-spec` at `d22cc3f`, after both reviews' fixes: run 51203854554.
- Green on `phase-02-spec` at `67fd4de`: run 51967145113.
- Green on `phase-02-spec` at `cd1d0c4`, after the learner walk's fixes: run 52020202623.
- Green on `phase-02-spec` at `c865f01`: run 52020662509.
- Green on `main` at `c865f01`, the commit that closes the phase: run 52020894715.

M1, size and cost: 2,321 lines added up to `d22cc3f`: 483 of code, 984 of tests and 854 of lesson text
and README, against an estimate of 3,000 (R32).

| Date | Work | Hours | Commits | Agent runs | 5h usage | 7d usage |
| --- | --- | --- | --- | --- | --- | --- |
| 2026-12-23 | spec, its review, build steps 1-4, review round and fixes | about 0.9 | 14, `80ce3b4`..`d22cc3f` | 1 spec reviewer, 4 builders (all resumed but one), 2 reviewers | 68% to 92% | 41% to 44% |
| 2026-12-27 | learner walk, lesson test, stand-ins, fixes, close | about 0.6 (estimate) | from `cd1d0c4` | 1 walker, 1 lesson tester, 2 stand-ins for the owner | 0% to 3% | 58% to 58% |

M2: the whole gate takes 123 s; G9 alone takes 8 s.

Review round: two parts, by Opus at high effort on work that Sonnet built:
`audits/review-phase-02-code.md` (3 major, 9 minor) and `audits/review-phase-02-lesson.md` (2 major, 9
minor). All are fixed; what remains is decision 9 in `audits/decisions-phase-02.md`.

J1: `audits/learner-walk-phase-02.md`. The learner reached the end, and every command printed what the
lesson says. Seven findings about wording, all fixed. All 8 answers were right, but one was given away
by a heading (fixed), and the two under *Check yourself* only test recall.

J2: waived by the owner (A15, R36), not passed. **Lesson tested, the owner's understanding not
checked.** The lesson test found one fault, fixed before the close. Evaluation, with the reports of the
two stand-ins: `audits/owner-check-phase-02.md`.

J3: looked at on GitHub on 2026-12-27, at `67fd4de`, at desktop and mobile width. Both diagrams draw.
The state diagram gained one arrow after that.
