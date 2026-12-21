# Review round: phase 0 (a2a-practise @ eda5ba1)

Reviewer: Opus, high effort, in a fresh session that built none of this, 2026-12-22. Scope: the phase's
code and docs, `037764d..eda5ba1`. Contract: `specs/phases/00-setup/`, `specs/tech-stack.md`,
register rows R13-R22. Nothing under review was edited.

**What I ran:** the full gate at `eda5ba1` (passed; G5: 76 passed, 144 skipped, one listener, on
127.0.0.1); six pre-push and G6 probes in throwaway repositories with a throwaway `HOME`; the
launcher stopped by a signal with an idle connection, a half-sent request and an open SSE
subscription; eight single-edit mutants on temporary copies; G7 on a made-up `validation.md`; the
README's agent commands as written; the pins in `tools/tck-requirements.txt` against the TCK's lock.

**Counts:** 0 blocker, 3 major, 7 minor.

## Major

**M1. Bootstrap can break `git push` in every other repository of the user.**
`scripts/install-pre-push.sh:7` takes the hooks directory from `git rev-parse --git-path hooks`,
which follows a global `core.hooksPath`. With one set, the hook lands in that shared directory, and
it runs `<toplevel>/tools/no_run_output.py` for whatever repository is being pushed.
*Repro:* global `core.hooksPath` set, `install-pre-push.sh` run (exit 0), then a push from an
unrelated repository: `can't open file '.../other/tools/no_run_output.py'`, `failed to push some
refs`, exit 1.
*Fix:* install only when the hooks directory is inside `git rev-parse --git-common-dir`; otherwise
say so in one line, install nothing and exit 0 (CI runs G6 anyway).
*Test:* `tests/test_pre_push.py`: with a `core.hooksPath` outside the repository, nothing is
written there.

**M2. C4's "appears only once the socket accepts" has a check that cannot catch the opposite.**
In `labagent/__main__.py:80-83`, moving the print before `super().startup()` leaves all three
`LifecycleTest` tests passing: the server starts listening before the test has read the line and
connected. The code is right; the claim row has no working check, and its seen-to-fail record
covers only the signal half.
*Fix (test):* run `Server` in-process with a stdout whose `write` connects to the listener when the
line arrives. A socket that is bound but not listening refuses at once, so no timing is involved.
Record the mutant as a second C4 line.

**M3. Nothing tests that G5 uses its own checks (C6, C7, R16).** No test imports `tools/g5.py`.
Two mutants pass every test of the G5 tools: dropping `+ sampler.problems()` (`g5.py:129`), so a
0.0.0.0 listener is seen and ignored, and dropping the pytest exit code check (`g5.py:130`). The
unit tests cover the parts, and J3's red run covered only the exit on a non-empty problem list.
*Fix:* move `g5.py:129-134` into a function taking the verdict, the sampler and the exit code; test
it with a wildcard listener, a non-zero code and an empty sampler. Name the tests in C6 and C7.

## Minor

- **m1** The hook needs a system `python3` of 3.10 or later (`match`, `zip(strict=)`), which the
  README's list of needs leaves out; it says uv fetches Python. With no `python3` on `PATH` every
  push fails with `exec: python3: not found` (reproduced). The version part was read, not
  reproduced. *Fix:* add it to the README.
- **m2** The hook blocks a push from a branch that lacks `tools/no_run_output.py`, with a Python
  error (reproduced). Failing closed is right; the message is not. *Fix:* one line saying why, and
  that `--no-verify` skips it.
- **m3** `check_tree` reads the working tree, not the index (`no_run_output.py:55-62`). A staged
  token since edited out of the file, and a staged `runs/` file since deleted, both pass
  (reproduced). The hook and CI still catch them once committed. *Fix:* read blobs from the index,
  or correct the docstring's "what git tracks".
- **m4** G7 skips a row whose ID is not exactly `C<digits>`: `**C3**` and `C4a`, each naming a
  missing file, raise nothing (reproduced). It also accepts an untracked file, although
  `validation.md` says "a tracked file path". *Fix:* fail on any table row whose first cell
  contains `C<digit>` but does not match; check files with `git ls-files`.
- **m5** A port already in use gives an eight-line traceback (reproduced), and the README has
  newcomers type `--port 9999`. *Fix:* catch the bind's `OSError` and exit with one line.
- **m6** No test holds the launcher to writing nothing inside `vendor/`: `gate.sh` and G5 set
  `PYTHONDONTWRITEBYTECODE`, which hides a regression in `load_executor`. Run as the README says,
  without that variable, it is clean today. *Fix:* start it once without the variable and assert
  the submodule is clean.
- **m7** D4 differs from the code. It says G5 stops the launcher with a `trap` (it is a `finally`
  in Python), and its argument list omits `--tb=short`, `-q` and `--self-contained-html`. *Fix:*
  correct D4's wording.

## Verified, no defect

- The launcher exits 0 on SIGTERM and SIGINT with an open SSE subscription (0.3 s), an idle
  connection (0.5 s) and a half-sent request (5.2 s, the graceful limit), and on two SIGINTs.
- The hook works from a linked worktree and a subdirectory, and catches a `runs/` file that exists
  only in a merge commit.
- The sampler's process tree and IPv6 table: a mutant of each is killed.
- All 28 pins in `tools/tck-requirements.txt` are versions in the TCK's lock.
- `vendor/` and the work tree are clean after the gate and after the README's commands.

## Not covered

- Bootstrap from a fresh clone with a cold cache, and the gate with the network cut (M1 of the
  validation, still to run). The README's setup section as a newcomer (J1).
- The recorded seen-to-fail mutations were not repeated one by one.
- The CI workflow was read, not run; its cited runs were not opened again.
- `validate_input_modes=True` is held by G5 alone (the unit and e2e tests pass without it). That
  is by design, and I did not rerun G5 with it off.

## Resolution

All ten are fixed on `phase-00-setup`.

- **M1** `536a61e`: the hook is installed only inside the repository's git directory.
- **M2** `1941a77`: a test connects at the moment the ready line is written.
- **M3** `ac79902`: G5's problems are gathered in one function, with tests.
- **m1** `0c5ebfb`: the README names the system `python3`.
- **m2** `24990fb`: the hook says in one line why it cannot run, and names `--no-verify`.
- **m3** `728ff2d`: G6 judges the blobs in the index.
- **m4** `b622e61`: G7 fails on a malformed row ID and on an untracked file.
- **m5** `675289a`: a port in use gives one line.
- **m6** `a992117`: a test starts the launcher without `PYTHONDONTWRITEBYTECODE`.
- **m7** `f42cb65`: D4 matches the code.
