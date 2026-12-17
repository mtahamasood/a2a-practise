# Phase 0 — Setup and charter: validation

The review profile is in `tech-stack.md`. Every C row names its checks in the form G7 reads:
`` `tests/<file>.py::<Class>::<method>` ``, or a whole file under `tests/`, `scripts/` or `tools/`.
*Claim* rows are seen failing once by a hand-applied mutation, recorded in the Result.

## Claim code

`labagent/` (bind address, card URL, ready line) and the checks behind G6 and G7.

## C. Correctness

| Row | Claim | Checks | Claim? |
| --- | --- | --- | --- |
| C1 | Bootstrap stops with a one-line reason when a submodule is missing or at another commit, and writes nothing inside `vendor/` | `tests/test_bootstrap.py::PinTest::test_wrong_pin_stops`, `tests/test_bootstrap.py::PinTest::test_missing_submodule_stops`, `tests/test_bootstrap.py::PinTest::test_vendor_stays_clean` | yes |
| C2 | The launcher listens on 127.0.0.1 only | `tests/test_labagent.py::BindTest::test_listens_on_loopback_only` | yes |
| C3 | The card's one interface is `JSONRPC`, version `1.0`, at the given `--public-url`, defaulting to the bound address | `tests/test_labagent.py::CardTest::test_interface_url_is_public_url`, `tests/test_labagent.py::CardTest::test_default_url_is_bound_address` | yes |
| C4 | `ready <url>` is printed only once the socket accepts, and SIGTERM stops the launcher with exit 0 | `tests/test_labagent.py::LifecycleTest::test_ready_line_after_accept`, `tests/test_labagent.py::LifecycleTest::test_sigterm_exits_zero` | yes |
| C5 | End to end: the card is fetched, then a `tck-complete-task` message gets a Task in `TASK_STATE_COMPLETED` | `tests/test_e2e.py::ReferenceAgentTest::test_card_then_complete_task` | no (G4) |
| C6 | The TCK at MUST level over JSON-RPC passes against the launcher, and its reports land under `runs/` | `tests/test_e2e.py::ConformanceTest::test_tck_must_jsonrpc_passes`, `scripts/gate.sh` | no (G5) |
| C7 | G6 fails on a tracked file under `runs/`, a home-directory path, or a secret-shaped string, and passes this repository | `tests/test_no_run_output.py::NoRunOutputTest::test_tracked_run_file_fails`, `tests/test_no_run_output.py::NoRunOutputTest::test_home_path_fails`, `tests/test_no_run_output.py::NoRunOutputTest::test_secret_shape_fails`, `tests/test_no_run_output.py::NoRunOutputTest::test_repository_passes` | yes |
| C8 | G7 fails on a row naming a missing file, class or method, and on a row naming nothing; it passes this file | `tests/test_check_claims.py::ClaimsTest::test_missing_target_fails`, `tests/test_check_claims.py::ClaimsTest::test_row_naming_nothing_fails`, `tests/test_check_claims.py::ClaimsTest::test_repository_passes` | yes |
| C9 | After a full gate run, `git status --porcelain` is empty, submodules included | `tests/test_e2e.py::HygieneTest::test_gate_leaves_tree_clean` | no |

## M. Measurements (recorded in the Result, not gates)

- **M1** The D6 gRPC spike: works or not, lines of code, any byte or order change, and the
  resulting register row.
- **M2** Bootstrap from a fresh clone on this machine: wall time, and network-free after it.
- **M3** The D8 cost record.

## J. Judgement

- **J1** Learner walk: a fresh agent follows the README's setup section in a clean clone, outside
  this checkout; its stalls and wrong answers are committed as `audits/learner-walk-phase-00.md`.
- **J2** Owner check, about 15 minutes. Explain what the reference agent does for three `messageId`
  prefixes, and why the card URL matters for a tap. Change the card's URL and predict what a client
  does. Debug one broken pin.

## E. Not-done conditions

Not done if: anything listens on a non-loopback interface; any run output is tracked; the TCK or
its executor was edited to pass; a C row names a check that does not exist; or the Result cites no
passed CI run of `main`.

## Result

- Status: open
