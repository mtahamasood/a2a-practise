# Phase 1 — Tap, viewer, the card and one message: validation

The review profile is in `tech-stack.md`. C rows name their checks in the form G7 reads. None of
these checks exists yet; `requirements.md` D13 says how G7 treats that. A *claim* row is seen
failing once, by the mutation in its last column or a better one, recorded in the Result as
`C<n> — <file>: <mutation> — <check that failed> — <commit>`.

## Claim code

`labtap/` (relay, trace, frames, viewer, check, answers) and the gate checks `tools/citations.py`,
`tools/lessons.py` and the G7 change (R16). Tests wait for events, never for a time.

## C. Correctness

| Row | Claim | Checks | Claim? and mutation |
| --- | --- | --- | --- |
| C1 | Through the tap, both ends read exactly the bytes the other wrote, and the trace holds the same bytes: odd-case and repeated headers, a non-UTF-8 body, a chunk extension, a trailer | `tests/test_tap.py::ForwardTest::test_both_ends_read_the_bytes_sent`, `tests/test_tap.py::ForwardTest::test_trace_holds_the_same_bytes` | yes: lower-case the forwarded header names |
| C2 | Nothing is buffered: event 2 is sent only after the client holds event 1; and a segment is in the trace file before the other side has it | `tests/test_tap.py::ForwardTest::test_event_arrives_before_the_next_is_sent`, `tests/test_tap.py::ForwardTest::test_segment_is_recorded_before_it_is_forwarded` | yes: forward only at the end of the stream; record after forwarding |
| C3 | A side that leaves is seen to leave by the other, and an unreachable agent gives the client a closed connection and no bytes | `tests/test_tap.py::LeaveTest::test_agent_sees_the_client_leave`, `tests/test_tap.py::LeaveTest::test_client_sees_the_agent_leave`, `tests/test_tap.py::LeaveTest::test_unreachable_agent_sends_no_bytes` | yes: do not pass on a side's end |
| C4 | The tap listens on 127.0.0.1 only, refuses a `--to` that is not 127.0.0.1, prints its ready line only once it accepts, and exits 0 on SIGINT and SIGTERM with a stream open | `tests/test_tap.py::LifecycleTest::test_socket_local_address_is_loopback`, `tests/test_tap.py::LifecycleTest::test_other_upstream_host_refused`, `tests/test_tap.py::LifecycleTest::test_ready_line_after_accept`, `tests/test_tap.py::LifecycleTest::test_signals_exit_zero_with_an_open_stream` | yes: bind `0.0.0.0`; print the ready line before listening |
| C5 | When the trace cannot be written (`/dev/full`), forwarding goes on, one line says so, and the tap exits 1; a trace file has mode 0600 | `tests/test_tap.py::RecordTest::test_full_disk_keeps_forwarding`, `tests/test_tap.py::RecordTest::test_trace_mode_is_0600` | yes: let the write error reach the relay |
| C6 | With `--agent --port 0` the card names the tap, and the agent stops with the tap; an agent that fails to start gives one line and exit 1 | `tests/test_tap_e2e.py::AgentModeTest::test_card_names_the_tap`, `tests/test_tap_e2e.py::AgentModeTest::test_agent_stops_with_the_tap`, `tests/test_tap_e2e.py::AgentModeTest::test_failed_agent_exits_one` | yes: leave out `--public-url` |
| C7 | Frames come out right when two exchanges share a connection, when an SSE event or a CRLF is split between segments, when a stream is cut (naming who left), and when one connection cannot be parsed | `tests/test_frames.py::FramesTest::test_two_exchanges_on_one_connection`, `tests/test_frames.py::FramesTest::test_event_split_between_segments`, `tests/test_frames.py::FramesTest::test_cut_stream_names_who_left`, `tests/test_frames.py::FramesTest::test_unparsed_connection_does_not_hide_others`, `tests/test_frames.py::FramesTest::test_label_characters_are_safe` | yes: split events on LF LF only |
| C8 | Against the real agent, the card, a message without and with `A2A-Version`, and a stream give the expected labels, and a second recording gives the same ones | `tests/test_tap_e2e.py::RecordingTest::test_labels_of_the_lesson_calls_and_a_stream`, `tests/test_tap_e2e.py::RecordingTest::test_second_recording_has_the_same_labels` | no (G4) |
| C9 | The timeline has one line per frame in order, `--full` shows headers and body, the diagram has one arrow per frame in the right direction, `--markdown` holds all of these, and a file that is no trace exits 2 | `tests/test_show.py::ShowTest::test_timeline_has_one_line_per_frame`, `tests/test_show.py::ShowTest::test_full_shows_headers_and_body`, `tests/test_show.py::ShowTest::test_mermaid_arrows_match_the_frames`, `tests/test_show.py::ShowTest::test_markdown_holds_every_frame`, `tests/test_show.py::ShowTest::test_not_a_trace_exits_two` | yes: drop the last frame; swap the arrow |
| C10 | A note is printed under every frame with its label; a frame with no note, or a heading given twice, exits 1; unused notes are named | `tests/test_show.py::NotesTest::test_note_follows_its_frame`, `tests/test_show.py::NotesTest::test_frame_without_a_note_exits_one`, `tests/test_show.py::NotesTest::test_duplicate_heading_exits_one`, `tests/test_show.py::NotesTest::test_unused_notes_are_named` | yes: always exit 0 |
| C11 | The trace check fails on a trace with only the card fetch and names both URLs, fails on an empty trace, on a request with no reply and on an unparsed frame, and passes the lesson's three calls | `tests/test_check_trace.py::CheckTest::test_card_only_fails_and_names_both_urls`, `tests/test_check_trace.py::CheckTest::test_empty_trace_fails`, `tests/test_check_trace.py::CheckTest::test_request_without_reply_fails`, `tests/test_check_trace.py::CheckTest::test_unparsed_frame_fails`, `tests/test_check_trace.py::CheckTest::test_card_and_message_pass` | yes: count the card's reply as a reply |
| C12 | The answers tool shows the value found in the trace, and exits 1 on a wrong value or a missing label; lesson 01, its walkthrough and its answers exist | `tests/test_answers.py::AnswersTest::test_value_from_the_trace_is_shown`, `tests/test_answers.py::AnswersTest::test_wrong_value_exits_one`, `tests/test_answers.py::AnswersTest::test_missing_label_exits_one`, `docs/lessons/01-first-message.md`, `docs/lessons/01-first-message.answers.json`, `docs/walkthrough/01-first-message.md` | yes: change `-32009` in the answers file |
| C13 | G8 fails on a missing file, a path outside its root, a fragment found nowhere or twice, a citation with no fragment, and no citations at all; it passes this repository and lists current line numbers | `tests/test_citations.py::CitationsTest::test_bad_citations_fail`, `tests/test_citations.py::CitationsTest::test_fragment_found_twice_fails`, `tests/test_citations.py::CitationsTest::test_no_citations_fails`, `tests/test_citations.py::CitationsTest::test_list_gives_the_current_line`, `tests/test_citations.py::CitationsTest::test_repository_passes` | yes: accept a fragment found twice |
| C14 | G9 fails on wrong output, extra output, a failing command that is not the last, a block with no expected output, an expected output of only `…`, a background program that does not exit 0, questions that differ from the answers file, and no lessons; it leaves no process behind | `tests/test_lessons.py::LessonsTest::test_wrong_or_extra_output_fails`, `tests/test_lessons.py::LessonsTest::test_failing_command_in_the_middle_fails`, `tests/test_lessons.py::LessonsTest::test_block_without_a_real_expectation_fails`, `tests/test_lessons.py::LessonsTest::test_background_program_must_exit_zero`, `tests/test_lessons.py::LessonsTest::test_questions_must_match_the_answers`, `tests/test_lessons.py::LessonsTest::test_no_lessons_fails`, `tests/test_lessons.py::LessonsTest::test_nothing_is_left_running` | yes: match a part of the output only |
| C15 | G7 lists a missing check as pending only for the highest-numbered phase with `- Status: open`; it fails for an earlier phase, for `closed`, for no status, and for a row that names nothing; the gate's last line gives the pending count | `tests/test_check_claims.py::PendingTest::test_open_last_phase_is_pending`, `tests/test_check_claims.py::PendingTest::test_earlier_open_phase_fails`, `tests/test_check_claims.py::PendingTest::test_closed_or_missing_status_fails`, `tests/test_check_claims.py::PendingTest::test_row_naming_nothing_fails_while_open`, `tests/test_check_claims.py::PendingTest::test_gate_ends_with_the_pending_count` | yes: accept any phase whose Status is `open` |

## M. Measurements (recorded in the Result, not gates)

- **M1** Cost: the phase's lines from the cost log (R12), against the size in `requirements.md`.
- **M2** Wall time of the whole gate, and of G9 alone.

## J. Judgement

- **J1** Learner walk: a fresh agent starts at the README in a clean clone and follows lesson 01.
  Its stalls and wrong answers are committed as `audits/learner-walk-phase-01.md`.
- **J2** Owner check, about 15 minutes. Explain why step 2 gets `-32009`, and which side broke which
  rule. Change the card's URL so that it bypasses the tap, and predict the trace. Debug a trace
  that holds only the card fetch.
- **J3** The diagram, from the lesson on GitHub and from `--markdown` in a preview, is looked at
  once and draws. No run output is committed.

## E. Not-done conditions

Not done if: the tap changes, adds or holds back a byte; anything listens beyond 127.0.0.1; run
output is tracked; a lesson block is not run by G9; a frame the lesson records has no note; the
lesson calls the `-32009` reply a defect, or shows a Message reply that no agent sent; the TCK, its
executor or the SDK was edited; a check is still pending in G7; or the Result cites no passed CI run
of `main`.

## Result

- Status: open
