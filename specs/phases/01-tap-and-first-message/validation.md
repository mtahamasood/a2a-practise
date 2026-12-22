# Phase 1 — Tap, viewer, the card and one message: validation

The review profile is in `tech-stack.md`. C rows name their checks in the form G7 reads. None of
these checks exists yet; `requirements.md` D13 says how G7 treats that. A *claim* row is seen
failing once, by the mutation in its last column or a better one, recorded in the Result as
`C<n> — <file>: <mutation> — <check that failed> — <commit>`.

## Claim code

`labtap/` (relay, trace, frames, viewer, check, answers) and the gate checks `tools/citations.py`,
`tools/lessons.py` and the G7 change (R16).

Tests wait for events, never for a time. **Order claims are tested in the test's own process, by what
is called and not by when**, because a test that races the tap's process misses the mutation.
`test_segment_is_recorded_before_it_is_forwarded` gives the relay a trace and a writer that append to
one list, which must read record, write, record, write. `test_ready_line_waits_for_listen` gives the
tap a stdout whose `write` connects to the port. Tests stop a tap with SIGTERM, never SIGKILL, which
would leave its agent running.

## C. Correctness

| Row | Claim | Checks | Claim? and mutation |
| --- | --- | --- | --- |
| C1 | Through the tap, both ends read exactly the bytes the other wrote, and the trace holds the same bytes: odd-case and repeated headers, a non-UTF-8 body, a chunk extension, a trailer | `tests/test_tap.py::ForwardTest::test_both_ends_read_the_bytes_sent`, `tests/test_tap.py::ForwardTest::test_trace_holds_the_same_bytes` | yes: lower-case the forwarded header names |
| C2 | Nothing is buffered: event 2 is sent only after the client holds event 1; and a segment is recorded before it is written to the other side | `tests/test_tap.py::ForwardTest::test_event_arrives_before_the_next_is_sent`, `tests/test_tap.py::ForwardTest::test_segment_is_recorded_before_it_is_forwarded` | yes: forward only at the end of the stream; record after forwarding |
| C3 | A side that leaves is seen to leave by the other; the trace names the side that left, even when the tap learns it from a failed write (the agent streams without a pause and the client closes with data unread); an unreachable agent gives the client a closed connection and no bytes | `tests/test_tap.py::LeaveTest::test_agent_sees_the_client_leave`, `tests/test_tap.py::LeaveTest::test_client_sees_the_agent_leave`, `tests/test_tap.py::LeaveTest::test_client_reset_names_the_client`, `tests/test_tap.py::LeaveTest::test_unreachable_agent_sends_no_bytes` | yes: do not pass on a side's end; name the side read when a write fails |
| C4 | The tap listens on 127.0.0.1 only, refuses a `--to` that is not 127.0.0.1, prints its ready line only once it accepts, leaves an existing trace alone when its port is busy, and on SIGINT and SIGTERM with a stream open writes `stop` last and exits 0 | `tests/test_tap.py::LifecycleTest::test_socket_local_address_is_loopback`, `tests/test_tap.py::LifecycleTest::test_other_upstream_host_refused`, `tests/test_tap.py::LifecycleTest::test_ready_line_after_accept`, `tests/test_tap.py::LifecycleTest::test_ready_line_waits_for_listen`, `tests/test_tap.py::LifecycleTest::test_busy_port_leaves_an_existing_trace_alone`, `tests/test_tap.py::LifecycleTest::test_signals_exit_zero_with_an_open_stream` | yes: bind `0.0.0.0`; print the ready line before listening; open the trace before binding; write `stop` after closing |
| C5 | When the trace cannot be written (`/dev/full`), forwarding goes on, one line says so, and the tap exits 1; a trace has mode 0600, also when it replaces a file with mode 0644 | `tests/test_tap.py::RecordTest::test_full_disk_keeps_forwarding`, `tests/test_tap.py::RecordTest::test_trace_mode_is_0600` | yes: let the write error reach the relay |
| C6 | With `--agent --port 0` the card names the tap, and the agent stops with the tap, also on a signal while it is still starting; an agent that fails to start gives one line and exit 1 | `tests/test_tap_e2e.py::AgentModeTest::test_card_names_the_tap`, `tests/test_tap_e2e.py::AgentModeTest::test_agent_stops_with_the_tap`, `tests/test_tap_e2e.py::AgentModeTest::test_signal_while_the_agent_starts_leaves_no_agent`, `tests/test_tap_e2e.py::AgentModeTest::test_failed_agent_exits_one` | yes: leave out `--public-url`; install the signal handlers after the agent is ready |
| C7 | Frames come out right when two exchanges share a connection, when an SSE event or a CRLF is split between segments, when a stream is cut (naming the client, the agent or the tap), when an exchange has no reply, a cut reply or no connection, when the last line is incomplete, and when one connection cannot be parsed | `tests/test_frames.py::FramesTest::test_two_exchanges_on_one_connection`, `tests/test_frames.py::FramesTest::test_event_split_between_segments`, `tests/test_frames.py::FramesTest::test_cut_stream_names_who_left`, `tests/test_frames.py::FramesTest::test_stop_cuts_a_stream_by_the_tap`, `tests/test_frames.py::FramesTest::test_unfinished_exchanges_have_labels`, `tests/test_frames.py::FramesTest::test_incomplete_last_line_is_ignored`, `tests/test_frames.py::FramesTest::test_unparsed_connection_does_not_hide_others`, `tests/test_frames.py::FramesTest::test_label_characters_are_safe` | yes: split events on LF LF only; report a cut as `unparsed` |
| C8 | Against the real agent, the card, a message without and with `A2A-Version`, and a stream give the expected labels, and a second recording gives the same ones | `tests/test_tap_e2e.py::RecordingTest::test_labels_of_the_lesson_calls_and_a_stream`, `tests/test_tap_e2e.py::RecordingTest::test_second_recording_has_the_same_labels` | no (G4) |
| C9 | The timeline has one line per frame in order, `--full` shows headers and body, the diagram has one arrow per frame in the right direction, control and non-ASCII characters from the wire are escaped, and a file that is no trace exits 2 | `tests/test_show.py::ShowTest::test_timeline_has_one_line_per_frame`, `tests/test_show.py::ShowTest::test_full_shows_headers_and_body`, `tests/test_show.py::ShowTest::test_mermaid_arrows_match_the_frames`, `tests/test_show.py::ShowTest::test_wire_characters_are_escaped`, `tests/test_show.py::ShowTest::test_not_a_trace_exits_two` | yes: drop the last frame; swap the arrow; print headers as they came |
| C10 | A note is printed under the first frame with its label and counts for all of them; a frame whose label has no note, or a heading given twice, exits 1; unused notes are named | `tests/test_show.py::NotesTest::test_note_follows_the_first_frame_with_its_label`, `tests/test_show.py::NotesTest::test_frame_without_a_note_exits_one`, `tests/test_show.py::NotesTest::test_duplicate_heading_exits_one`, `tests/test_show.py::NotesTest::test_unused_notes_are_named` | yes: always exit 0 |
| C11 | The trace check fails on a trace with only the card fetch and names both URLs, fails on an empty trace, on a request whose reply is missing or holds no `result` or `error`, on a card that names another URL and on an unparsed frame, and passes the lesson's three calls | `tests/test_check_trace.py::CheckTest::test_card_only_fails_and_names_both_urls`, `tests/test_check_trace.py::CheckTest::test_empty_trace_fails`, `tests/test_check_trace.py::CheckTest::test_request_without_a_jsonrpc_reply_fails`, `tests/test_check_trace.py::CheckTest::test_card_naming_another_url_fails`, `tests/test_check_trace.py::CheckTest::test_unparsed_frame_fails`, `tests/test_check_trace.py::CheckTest::test_card_and_message_pass` | yes: count the card's reply as a reply; accept any body as a reply |
| C12 | The answers tool shows the value found in the trace, and exits 1 on a wrong value or a missing label; lesson 01, its walkthrough and its answers exist, and the lesson's `run` blocks hold `labtap.show --notes`, `labtap.show --mermaid`, `labtap.check` and `labtap.answers` | `tests/test_answers.py::AnswersTest::test_value_from_the_trace_is_shown`, `tests/test_answers.py::AnswersTest::test_wrong_value_exits_one`, `tests/test_answers.py::AnswersTest::test_missing_label_exits_one`, `tests/test_lessons.py::LessonsTest::test_lesson_01_shows_notes_check_and_answers`, `docs/lessons/01-first-message.md`, `docs/lessons/01-first-message.answers.json`, `docs/walkthrough/01-first-message.md` | yes: exit 0 on a wrong value; remove the `labtap.show --notes` block |
| C13 | G8 fails on a missing file, a path outside its root, a fragment found nowhere or twice, a citation with no fragment, an unknown root, a walkthrough section with no citation, and no citations at all; it passes this repository and lists current line numbers | `tests/test_citations.py::CitationsTest::test_bad_citations_fail`, `tests/test_citations.py::CitationsTest::test_fragment_found_twice_fails`, `tests/test_citations.py::CitationsTest::test_note_without_citation_fails`, `tests/test_citations.py::CitationsTest::test_no_citations_fails`, `tests/test_citations.py::CitationsTest::test_list_gives_the_current_line`, `tests/test_citations.py::CitationsTest::test_repository_passes` | yes: accept a fragment found twice; skip an unknown root |
| C14 | G9 fails on wrong output, extra output, a failing command that is not the last, an unmarked shell fence or a misspelt marker, a block with no expected output, an expected output of only `…`, a background program that does not exit 0, questions that differ from the answers file, and no lessons; it leaves no process behind | `tests/test_lessons.py::LessonsTest::test_wrong_or_extra_output_fails`, `tests/test_lessons.py::LessonsTest::test_failing_command_in_the_middle_fails`, `tests/test_lessons.py::LessonsTest::test_unmarked_block_fails`, `tests/test_lessons.py::LessonsTest::test_block_without_a_real_expectation_fails`, `tests/test_lessons.py::LessonsTest::test_background_program_must_exit_zero`, `tests/test_lessons.py::LessonsTest::test_questions_must_match_the_answers`, `tests/test_lessons.py::LessonsTest::test_no_lessons_fails`, `tests/test_lessons.py::LessonsTest::test_nothing_is_left_running` | yes: match a part of the output only; skip a fence with no marker |
| C15 | G7 lists a missing check as pending only for the highest-numbered phase with `- Status: open`; it fails on an earlier phase that is not `closed` or misses a check, on a missing check once `closed`, on no Status line or two, and on a row that names nothing; the gate's last line gives the pending count | `tests/test_check_claims.py::PendingTest::test_open_last_phase_is_pending`, `tests/test_check_claims.py::PendingTest::test_earlier_phase_must_be_closed`, `tests/test_check_claims.py::PendingTest::test_closed_or_missing_status_fails`, `tests/test_check_claims.py::PendingTest::test_two_status_lines_fail`, `tests/test_check_claims.py::PendingTest::test_row_naming_nothing_fails_while_open`, `tests/test_check_claims.py::PendingTest::test_gate_ends_with_the_pending_count` | yes: accept any phase whose Status is `open`; take the first of two Status lines |

## M. Measurements (recorded in the Result, not gates)

- **M1** Cost: the phase's lines from the cost log (R12), against the size in `requirements.md`.
- **M2** Wall time of the whole gate, and of G9 alone.

## J. Judgement

- **J1** Learner walk: a fresh agent starts at the README in a clean clone and follows lesson 01.
  Its stalls and wrong answers are committed as `audits/learner-walk-phase-01.md`.
- **J2** Owner check, about 15 minutes. Explain why step 2 gets `-32009`, and which side broke which
  rule. Change the card's URL so that it bypasses the tap, and predict the trace. Debug a trace
  that holds only the card fetch.
- **J3** The lesson's diagram is looked at once on GitHub, and draws. G9 compares it with
  `--mermaid`.

## E. Not-done conditions

Not done if: the tap changes, adds or holds back a byte; anything listens beyond 127.0.0.1; run
output is tracked; a lesson block is not run by G9; a frame the lesson records has no note; the
lesson calls the `-32009` reply a defect, or shows a Message reply that no agent sent; the TCK, its
executor or the SDK was edited; a check is still pending in G7; the Result cites no passed CI run of
`main`; or the cited run's commit does not say `- Status: closed`.

## Result

- Status: closed

Seen to fail (each mutation applied by hand, then reverted):

- C1 — `labtap/relay.py`: the forwarded segment lower-cased — `tests/test_tap.py::ForwardTest::test_both_ends_read_the_bytes_sent`, `tests/test_tap.py::ForwardTest::test_trace_holds_the_same_bytes` — `fd96deb`, again after the relay change in `7c859a3`
- C2 — `labtap/relay.py`: segments forwarded only at the end of the stream — `tests/test_tap.py::ForwardTest::test_event_arrives_before_the_next_is_sent` — `fd96deb`, again after the relay change in `7c859a3`
- C2 — `labtap/relay.py`: a segment recorded after it is forwarded — `tests/test_tap.py::ForwardTest::test_segment_is_recorded_before_it_is_forwarded` — `fd96deb`, again after the relay change in `7c859a3`
- C3 — `labtap/relay.py`: a side's end not passed on — `tests/test_tap.py::LeaveTest::test_agent_sees_the_client_leave`, `tests/test_tap.py::LeaveTest::test_client_sees_the_agent_leave` — `fd96deb`, again after the relay change in `7c859a3`
- C3 — `labtap/relay.py`: a failed write names the side that was read — `tests/test_tap.py::LeaveTest::test_client_reset_names_the_client` — `fd96deb`, again after the relay change in `7c859a3`
- C3 — `labtap/relay.py`: both sides closed on a failed write — `tests/test_tap.py::LeaveTest::test_reply_sent_before_leaving_survives` — `7c859a3`
- C4 — `labtap/__main__.py`: bound to `0.0.0.0` — `tests/test_tap.py::LifecycleTest::test_socket_local_address_is_loopback` — `fd96deb`
- C4 — `labtap/__main__.py`: the ready line printed before listening — `tests/test_tap.py::LifecycleTest::test_ready_line_waits_for_listen` — `fd96deb`
- C4 — `labtap/__main__.py`: the trace opened before the bind — `tests/test_tap.py::LifecycleTest::test_busy_port_leaves_an_existing_trace_alone` — `fd96deb`
- C4 — `labtap/__main__.py`: `stop` written after closing — `tests/test_tap.py::LifecycleTest::test_signals_exit_zero_with_an_open_stream` — `fd96deb`
- C5 — `labtap/trace.py`: the write error raised again — `tests/test_tap.py::RecordTest::test_full_disk_keeps_forwarding` — `fd96deb`
- C6 — `labtap/agent.py`: `--public-url` left out — `tests/test_tap_e2e.py::AgentModeTest::test_card_names_the_tap` — `d4a0aa4`
- C6 — `labtap/__main__.py`: signal handlers installed after the agent is ready — `tests/test_tap_e2e.py::AgentModeTest::test_signal_while_the_agent_starts_leaves_no_agent` — `d4a0aa4`, again after the test's change in `fcc1252`
- C7 — `labtap/frames.py`: events split on LF LF only — `tests/test_frames.py::FramesTest::test_event_split_between_segments` — `8d5ec1f`
- C7 — `labtap/frames.py`: a cut reported as `unparsed` — `tests/test_frames.py::FramesTest::test_cut_stream_names_who_left` — `8d5ec1f`
- C9 — `labtap/show.py`: the last frame dropped — `tests/test_show.py::ShowTest::test_timeline_has_one_line_per_frame` — `c7fed19`
- C9 — `labtap/show.py`: the arrow swapped — `tests/test_show.py::ShowTest::test_mermaid_arrows_match_the_frames` — `c7fed19`
- C9 — `labtap/show.py`: headers printed as they came — `tests/test_show.py::ShowTest::test_wire_characters_are_escaped` — `c7fed19`
- C10 — `labtap/show.py`: always exit 0 — `tests/test_show.py::NotesTest::test_frame_without_a_note_exits_one` — `c7fed19`
- C11 — `labtap/check.py`: the card's reply counted as a reply — `tests/test_check_trace.py::CheckTest::test_card_only_fails_and_names_both_urls` — `3ab09cd`
- C11 — `labtap/check.py`: any body accepted as a reply — `tests/test_check_trace.py::CheckTest::test_request_without_a_jsonrpc_reply_fails` — `3ab09cd`
- C12 — `labtap/answers.py`: exit 0 on a wrong value — `tests/test_answers.py::AnswersTest::test_wrong_value_exits_one` — `cb57023`
- C12 — `docs/lessons/01-first-message.md`: the `labtap.show --notes` block removed — `tests/test_lessons.py::LessonsTest::test_lesson_01_shows_notes_check_and_answers` — `c1e37db`
- C12 — `docs/lessons/01-first-message.md`: the lesson trace's `labtap.check` block removed — `tests/test_lessons.py::LessonsTest::test_lesson_01_shows_notes_check_and_answers` — `4b8b309`
- C13 — `tools/citations.py`: a fragment found twice accepted — `tests/test_citations.py::CitationsTest::test_fragment_found_twice_fails` — `88fddf4`
- C13 — `tools/citations.py`: an unknown root skipped — `tests/test_citations.py::CitationsTest::test_bad_citations_fail` — `88fddf4`
- C14 — `tools/lessons.py`: a part of the output matched — `tests/test_lessons.py::LessonsTest::test_wrong_or_extra_output_fails` — `29eaef3`
- C14 — `tools/lessons.py`: a fence with no marker skipped — `tests/test_lessons.py::LessonsTest::test_unmarked_block_fails` — `29eaef3`
- C15 — `tools/check_claims.py`: any open phase may wait — `tests/test_check_claims.py::PendingTest::test_earlier_phase_must_be_closed` — `a4383fb`
- C15 — `tools/check_claims.py`: the first of two Status lines taken — `tests/test_check_claims.py::PendingTest::test_two_status_lines_fail` — `a4383fb`

CI:

- Green on `phase-01-spec` at `cb57023`, after build steps 1-5: run 50945041677.
- Green on `phase-01-spec` at `c1e37db`, the first run with G8 and G9: run 51185046405.
- Green on `phase-01-spec` at `4b8b309`, after the lesson review's fixes: run 51185268711.
- Green on `phase-01-spec` at `7c859a3`, after the code review's fixes: run 51190953767.
- Green on `phase-01-spec` at `de4dcc2`, after the last relay fixes: run 51192065450.
- Green on `phase-01-spec` at `b0363e6`, with every close item in: run 51192852119.
- Green on `phase-01-spec` at `050b34d`: run 51193918854.
- Green on `main` at `050b34d`, the commit that closes the phase: run 51194285446.

M1, size and cost: 5,501 lines added up to `8d71e7a`: 2,464 of code, 2,549 of tests and 488 of lesson
text, against an estimate of 2,200, or 2,650 at most (R24). So the phase is about twice its
estimate, mostly in tests and in the two gate tools.

| Date | Work | Hours | Commits | Agent runs | 5h usage | 7d usage |
| --- | --- | --- | --- | --- | --- | --- |
| 2026-12-22 | build step 1 | under 0.5 (estimate) | `a4383fb` | none | 40% at start | 20% at start |
| 2026-12-22 | build steps 2-5 | about 0.7 | 11, `88fddf4`..`cb57023` | 5 builders | 42% to 55% | 20% to 22% |
| 2026-12-23 | build step 6, review round, fixes, learner walk | under 1 (estimate) | `4a459e9`..`8d71e7a` | 3 reviewers, 1 walker, 6 builders, 2 stand-ins for the owner | 36% to about 60% | 36% to 39% |

M2: the whole gate took 128 s in the learner's clean clone, under load. G9 alone takes about 10 s.

Review round: three parts, by Opus at high effort on work that Sonnet built:
`audits/review-phase-01-tap.md`, `audits/review-phase-01-tools.md` and
`audits/review-phase-01-lesson.md`. 2 major and 31 minor findings, all fixed; the known limits that
remain are listed in the first. Decisions taken on the way: `audits/decisions-phase-01.md`.

J1: `audits/learner-walk-phase-01.md`. The learner reached the end with no wrong command; four
findings about clarity, all fixed. One of the six answers is weak evidence, because the learner's
brief had named the error code.

J2: waived by the owner (A10, R31), not passed. Two agents answered in the owner's place; their
answers to the three questions match the expected ones. Evaluation and both reports:
`audits/owner-check-phase-01.md`. The owner's own understanding was not checked.

J3: looked at on GitHub on 2026-12-23, at `b0363e6`. The diagram draws, with its six arrows in order
and in the right direction.
