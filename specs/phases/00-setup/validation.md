# Phase 0 — Setup and charter: validation

The review profile is in `tech-stack.md`. Every C row names its checks in the form G7 reads:
`` `tests/<file>.py::<Class>::<method>` ``, or a tracked file path. *Claim* rows are seen failing
once by a hand-applied mutation, recorded in the Result as
`C<n> — <file>: <mutation> — <check that failed> — <commit>`.

## Claim code

`labagent/` (bind address, card, ready line, signals) and the checks behind G5's verdict and
listener sampling, G6 and G7 (R16).

## C. Correctness

| Row | Claim | Checks | Claim? |
| --- | --- | --- | --- |
| C1 | Bootstrap stops with a one-line reason when a submodule is missing or at another commit; after it, `git -C vendor/<each> status --porcelain --ignored` is empty | `tests/test_bootstrap.py::PinTest::test_wrong_pin_stops`, `tests/test_bootstrap.py::PinTest::test_staged_pin_hint_unstages_first`, `tests/test_bootstrap.py::PinTest::test_missing_submodule_stops`, `tests/test_bootstrap.py::PinTest::test_vendor_stays_clean_with_ignored` | yes |
| C2 | The launcher's listening socket's local address is 127.0.0.1, and a connection to the machine's non-loopback address on that port is refused | `tests/test_labagent.py::BindTest::test_socket_local_address_is_loopback`, `tests/test_labagent.py::BindTest::test_non_loopback_address_refused` | yes |
| C3 | The card has one interface (`JSONRPC`, `1.0`) at the given `--public-url` (default: the bound address), `text/plain` input and output modes, streaming on and push off | `tests/test_labagent.py::CardTest::test_interface_url_is_public_url`, `tests/test_labagent.py::CardTest::test_default_url_is_bound_address`, `tests/test_labagent.py::CardTest::test_modes_and_capabilities` | yes |
| C4 | `ready <url>` carries the actual port and appears only once the socket accepts; SIGTERM and SIGINT each stop the launcher with exit 0; a port in use gives one line and a non-zero exit; a run writes nothing inside the TCK submodule | `tests/test_labagent.py::LifecycleTest::test_ready_line_after_accept`, `tests/test_labagent.py::LifecycleTest::test_sigterm_exits_zero`, `tests/test_labagent.py::LifecycleTest::test_sigint_exits_zero`, `tests/test_labagent.py::LifecycleTest::test_ready_line_waits_for_listen`, `tests/test_labagent.py::LifecycleTest::test_port_in_use_is_one_line`, `tests/test_labagent.py::LifecycleTest::test_vendor_stays_clean_without_env` | yes |
| C5 | End to end: the card is fetched, and every `messageId` prefix gets the outcome in `tests/fixtures/prefix-outcomes.json` | `tests/test_e2e.py::ReferenceAgentTest::test_card_then_every_prefix`, `tests/fixtures/prefix-outcomes.json` | no (G4) |
| C6 | G5 passes the TCK MUST run over JSON-RPC, and fails on a failure, on a skip off the allowlist, and on fewer than 76 passes; a known defect (R22) is accepted only for its exact test and reason; a non-zero pytest exit, or no listener seen, fails it | `tests/test_tck_verdict.py::VerdictTest::test_failure_fails`, `tests/test_tck_verdict.py::VerdictTest::test_unlisted_skip_fails`, `tests/test_tck_verdict.py::VerdictTest::test_known_defect_needs_exact_test_and_reason`, `tests/test_tck_verdict.py::VerdictTest::test_too_few_passes_fails`, `tests/test_tck_verdict.py::VerdictTest::test_green_run_passes`, `tools/tck_skips.json`, `tests/test_g5.py::ProblemsTest::test_nonzero_exit_is_a_problem`, `tests/test_g5.py::ProblemsTest::test_no_listener_seen_is_a_problem`, `tests/test_g5.py::ProblemsTest::test_clean_run_has_none` | yes |
| C7 | G5's listener sampling fails on a socket listening on 0.0.0.0 and passes one on 127.0.0.1 | `tests/test_listeners.py::ListenerTest::test_wildcard_listener_fails`, `tests/test_listeners.py::ListenerTest::test_loopback_listener_passes`, `tests/test_g5.py::ProblemsTest::test_wildcard_listener_is_a_problem` | yes |
| C8 | G6 fails on a tracked file under `runs/`, a `/home/<name>/` path, or a secret-shaped string, and passes this repository; it judges what is staged | `tests/test_no_run_output.py::NoRunOutputTest::test_tracked_run_file_fails`, `tests/test_no_run_output.py::NoRunOutputTest::test_home_path_fails`, `tests/test_no_run_output.py::NoRunOutputTest::test_secret_shape_fails`, `tests/test_no_run_output.py::NoRunOutputTest::test_repository_passes`, `tests/test_no_run_output.py::NoRunOutputTest::test_staged_content_is_judged` | yes |
| C9 | G7 fails on a row naming a missing path, class or method, and on a row naming nothing; it passes this repository; it also fails on a malformed row ID and on an untracked file | `tests/test_check_claims.py::ClaimsTest::test_missing_target_fails`, `tests/test_check_claims.py::ClaimsTest::test_row_naming_nothing_fails`, `tests/test_check_claims.py::ClaimsTest::test_repository_passes`, `tests/test_check_claims.py::ClaimsTest::test_malformed_row_id_fails`, `tests/test_check_claims.py::ClaimsTest::test_untracked_file_fails` | yes |
| C10 | The pre-push hook rejects a push whose commits add a file under `runs/`; it is installed only inside the repository's git directory, and says in one line why it cannot run | `tests/test_pre_push.py::PrePushTest::test_runs_file_rejected`, `tests/test_pre_push.py::PrePushTest::test_shared_hooks_path_left_alone`, `tests/test_pre_push.py::PrePushTest::test_missing_tool_fails_with_one_line` | no |
| C11 | After bootstrap and the gate in CI, the work tree is clean and each submodule is clean including ignored files; a failed run uploads `runs/` | `.github/workflows/ci.yml` | no (a CI step, not a test inside the gate) |

## M. Measurements (recorded in the Result, not gates)

- **M1** Bootstrap from a fresh clone on this machine: wall time. Then the full gate with the
  network cut (`unshare -rn`, or the machine offline) passes.
- **M2** The D8 cost record.

## J. Judgement

- **J1** Learner walk: a fresh agent follows the README's setup section in a clean clone, outside
  this checkout; its stalls and wrong answers are committed as `audits/learner-walk-phase-00.md`.
- **J2** Owner check, about 15 minutes. Explain what the reference agent does for three `messageId`
  prefixes, and why the card URL matters for a tap. Change the card's URL and predict what a client
  does. Debug one broken pin.
- **J3** CI seen red once on a branch: the run ID, and what the downloaded `runs/` artifact showed.

## E. Not-done conditions

Not done if: anything listens on a non-loopback interface during the gate; any run output is
tracked; anything is written inside `vendor/`; the TCK or its executor was edited to pass; a skip
is allowed without an allowlist entry; a C row names a check that does not exist; or the Result
cites no passed CI run of `main`.

## Result

- Status: closed

Seen to fail (each mutation applied by hand, then reverted):

- C1 — `scripts/bootstrap.sh`: the pin comparison replaced by `true` — `tests/test_bootstrap.py::PinTest::test_wrong_pin_stops` — `3666857`
- C2 — `labagent/__main__.py`: `HOST` set to `"0.0.0.0"` — `tests/test_labagent.py::BindTest::test_socket_local_address_is_loopback` — `3666857`
- C3 — `labagent/__main__.py`: `streaming=True` set to `False` — `tests/test_labagent.py::CardTest::test_modes_and_capabilities` — `3666857`
- C4 — `labagent/__main__.py`: the `handle_exit` override renamed away — `tests/test_labagent.py::LifecycleTest::test_sigterm_exits_zero` — `3666857`
- C6 — `tools/tck_verdict.py`: a known defect's reason accepted from any test — `tests/test_tck_verdict.py::VerdictTest::test_known_defect_needs_exact_test_and_reason` — `3666857`
- C7 — `tools/listeners.py`: `0.0.0.0` counted as loopback — `tests/test_listeners.py::ListenerTest::test_wildcard_listener_fails` — `3666857`
- C8 — `tools/no_run_output.py`: the `runs/` prefix set to `run/` — `tests/test_no_run_output.py::NoRunOutputTest::test_tracked_run_file_fails` — `3666857`
- C9 — `tools/check_claims.py`: a missing class or method reported as present — `tests/test_check_claims.py::ClaimsTest::test_missing_target_fails` — `3666857`
- C4 — `labagent/__main__.py`: the ready line printed before `super().startup()` — `tests/test_labagent.py::LifecycleTest::test_ready_line_waits_for_listen` — `1941a77`
- C6 — `tools/g5.py`: the pytest exit code check never true — `tests/test_g5.py::ProblemsTest::test_nonzero_exit_is_a_problem` — `ac79902`
- C7 — `tools/g5.py`: `+ sampler.problems()` dropped — `tests/test_g5.py::ProblemsTest::test_wildcard_listener_is_a_problem` — `ac79902`
- C8 — `tools/no_run_output.py`: each file read from the working tree — `tests/test_no_run_output.py::NoRunOutputTest::test_staged_content_is_judged` — `728ff2d`
- C9 — `tools/check_claims.py`: a row ID that is not `C<number>` skipped — `tests/test_check_claims.py::ClaimsTest::test_malformed_row_id_fails` — `b622e61`
- C9 — `tools/check_claims.py`: the tracked-file check never true — `tests/test_check_claims.py::ClaimsTest::test_untracked_file_fails` — `b622e61`
- C1 — `scripts/bootstrap.sh`: the hint without `git restore --staged` — `tests/test_bootstrap.py::PinTest::test_staged_pin_hint_unstages_first` — `2a058c0`

CI:

- Green on `phase-00-setup` at `76adde8`: run 50538029801.
- Green on `main` at `ed982a9`: run 50539317915.
- Green on `phase-00-setup` at `4ba6aa3`, after the review fixes: run 50913147179.
- Green on `main` at `9d2683e`, with every close item except the owner check: run 50915055336.
- Green on `main` at `9cc7ac9`, the commit that closes the phase: run 50935768755.
- J3, seen red: run 50538717218, on a temporary branch (`bde1256`, since deleted) that added one
  failing problem to G5. The downloaded `runs` artifact held `agent.log`, `junitreport.xml`, the
  TCK's HTML report and both compatibility reports. The junit file showed 220 cases, no failures
  or errors and 144 skips, so the red came from the added line. The one traceback in `agent.log`
  was the R18 defect.

M1, on 2026-12-22 at `4ba6aa3`, in a fresh clone with an empty uv package cache (Python 3.12 was
already on the machine): clone 20.2 s, bootstrap 27.6 s. The full gate then passed in 95.7 s inside
`unshare -rn` with only loopback up. One test skipped there, C2's
`test_non_loopback_address_refused`, because no other address exists; it runs in every normal gate.
The work tree and both submodules were clean afterwards, ignored files in the submodules included.

Review round: `audits/review-phase-00.md`, 3 major and 7 minor findings, all fixed.

J1: `audits/learner-walk-phase-00.md`. The learner reached the end with no wrong command; six
findings about clarity, all fixed.

J2: waived by the owner (A8, R29), not passed. Two agents answered in the owner's place; all their
answers to the three questions match the recorded outcomes. Evaluation and both reports:
`audits/owner-check-phase-00.md`. The owner's own understanding was not checked.

D8, cost so far (copied from the cost log, R12; completed at close; the re-sizing row is R23):

| Date | Work | Hours | Commits | Agent runs | 5h usage | 7d usage |
| --- | --- | --- | --- | --- | --- | --- |
| 2026-12-18 | charter and spec | ~1 session | `0d24806` | 2 research, 1 plan review | 10% to 18% | 36% to 37% |
| 2026-12-18 | spec review and amendments | ~3 with the row above | `037764d` | 1 spec review | 18% to 42% | 37% to 40% |
| 2026-12-19 | build steps 1-3 | ~1.5 (estimate) | 7, `fbfdb63`..`9aaf513` | 2 builders | 36% at start, window reset, 3% at end | 59% to 63% |
| 2026-12-20 | build step 3 finished | not recorded | `da974fd` | none | 1% at start | 69% at start |
| 2026-12-20 | build step 4 | under 1 | `3666857`, `76adde8` | none | 2% to 3% | 69% |
| 2026-12-20 | build step 5 and merge | under 1 with step 4 (estimate) | `ed982a9` | none | 3% to 10% | 69% to 70% |
| 2026-12-20 | build step 6 | under 0.5 (estimate) | `eda5ba1` | none | 11% to 14% | 70% to 71% |
| 2026-12-22 | step 7: review, fixes, walk, M1, phase 1 draft, spec review | about 1 | `f0f74b9` and later | 1 builder, 1 walker, 1 spec writer, 1 spec reviewer | 11% to 31% | 16% to 18% |
| 2026-12-22 | step 7: owner check by two agents, bootstrap hint, close | under 0.5 (estimate) | `2a058c0` and later | 2 stand-ins for the owner | 32% to 38% | 19% to 19% |

The 5-hour figure for the first 2026-12-22 row was first recorded as 18% (and as 19% in R24, in
the phase 1 spec) from a snapshot that lagged; the reading at the end of that work was 31%.
