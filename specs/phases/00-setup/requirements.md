# Phase 0 — Setup and charter: requirements

Facts about upstream were read on 2026-12-18 from the pinned sources named in `tech-stack.md`, and
the ones marked *(run)* were reproduced by the spec review (`audits/spec-review-phase-00.md`).

## Objective

From a `git clone --recurse-submodules`, one command prepares everything, and the owner can start
the reference agent and run the official conformance kit against it, with nothing listening beyond
127.0.0.1, nothing written inside `vendor/`, and nothing a run produces reaching git. No lesson
yet: this phase makes lessons possible and measures what a phase costs, so phases 1-3 can be
sized from evidence.

## Scope

In: pins and layout (D1), the reference-agent launcher (D2), bootstrap (D3), gates G1-G7 (D4),
CI (D5), repo hygiene (D7), the cost record (D8). Out: the tap and any lesson (phase 1);
HTTP+JSON and gRPC serving, and the gRPC capture spike (phase 4, R17); push notifications and the
raw client (phase 3).

### D1 — Pins and layout

- `vendor/spec`: submodule `a2aproject/A2A` at tag `v1.0.1` (commit `3303592588e3`).
- `vendor/tck`: submodule `a2aproject/a2a-tck` at `5e6f37c2d38e` (main, 2026-11-18; no releases).
- `pyproject.toml`: `a2a-sdk[http-server,grpc]==1.4.1` and `uvicorn==0.58.0` (the executor file
  imports it; the `http-server` extra does not bring it, *(run)*); a uv dev group pinning `ruff`
  and `mypy`. `.python-version` is `3.12`; `uv.lock` is committed.
- The lab's code lives in `labagent/`, `tests/`, `scripts/` and `tools/`. Git ignores `runs/`,
  `.venv/` and `.tck-venv/` (both venvs at the repo root).

*Rejected:* installing the SDK from a submodule, since the lab teaches the released package
learners will use; it is cited from the installed tree. *Source:* R2, R13.

### D2 — The reference-agent launcher

`python -m labagent --port <p> [--public-url <u>]`:

- Loads `TckAgentExecutor` from `vendor/tck/sut/a2a-python/sut_agent.py` by file path, unchanged
  (its only import-time effect is `logging.basicConfig(INFO)` on stderr, *(run)*).
- Serves it with the SDK's `DefaultRequestHandler(validate_input_modes=True)` and an in-memory
  task store: JSON-RPC at `/`, the card at `/.well-known/agent-card.json`, on 127.0.0.1 only.
  Without `validate_input_modes=True`, TCK test CORE-SEND-003 fails *(run)*.
- Card: names the lab; `streaming: true`, `pushNotifications: false`;
  `defaultInputModes` and `defaultOutputModes` `["text/plain"]`; one interface, `JSONRPC`,
  protocol version `1.0`, URL `--public-url` (default: the bound address). Phase 1 points
  `--public-url` at the tap.
- `--port 0` picks a free port. Once the socket accepts connections it prints one line,
  `ready http://127.0.0.1:<actual port>`, on stdout; callers wait for that line (at most 30 s),
  never for a time.
- SIGINT and SIGTERM stop it with exit 0. uvicorn on its own exits 143 on SIGTERM *(run)*, so the
  launcher handles the signal itself and asks the server to exit.

*Rejected:*
- The samples' helloworld agent: it covers no task lifecycle, and its card is fixed at
  `127.0.0.1:9999`, so clients would bypass a tap.
- Running `sut_agent.py` as is: it binds `0.0.0.0`, and `SUT_HOST` sets both its card URL and its
  port, so its card cannot point at a tap.
- Writing our own executor: it would duplicate a deterministic behaviour set the TCK maintains and
  lessons can cite.

*Cost accepted:* behaviours are chosen by `messageId` prefix (`tck-complete-task`,
`tck-input-required`, …), which reads like a test kit. Three behaviours are broken on 1.4.1 *(run)*:
- `tck-message-response` returns `-32006 INVALID_AGENT_RESPONSE`, because the executor enqueues a
  Task before its Message (R18; phase 1 decides how to show a Message reply).
- `tck-stream-artifact-chunked` returns `-32006`: its first chunk has `append=True` (R21, phase 3).
- `tck-reject-task` returns `-32603`: it raises a bare `A2AError` (R21, phase 2).

*Source:* R3, R18, R21.

### D3 — Bootstrap

`scripts/bootstrap.sh` (bash; `-h` prints usage) assumes a clone made with
`--recurse-submodules` and checks out nothing itself. It stops at the first failure with a
one-line reason:

1. `uv` is present.
2. Both submodules are at their pinned commits; a missing one gets the hint
   `git submodule update --init`.
3. `uv sync --locked` succeeds for the lab.
4. The TCK environment builds on Python 3.12 (R13, R20):
   `uv venv --clear --python 3.12 "$ROOT/.tck-venv"`, then
   `uv pip install --python "$ROOT/.tck-venv" --require-hashes -r "$ROOT/tools/tck-requirements.txt"`.
   The paths are absolute, because a relative `UV_PROJECT_ENVIRONMENT` resolves inside the
   submodule *(run)*. `--clear` lets bootstrap be run again.

   The committed file holds the TCK lock's exact versions with 3.12 hashes, and is regenerated at
   every TCK re-pin: `uv export --locked --no-dev --no-emit-project --no-hashes --project vendor/tck -o <pins>`,
   then `uv pip compile <pins> --universal --python-version 3.12 --generate-hashes -o tools/tck-requirements.txt`.
   The TCK's own hashed export is not used: its lock resolves for Python 3.15 and later, so on 3.12
   `grpcio`, `markupsafe` and `rpds-py` would build from source.

It then installs the pre-push hook (D7). Bootstrap is the only step that uses the network.
*Source:* A1 (sister repo bootstrap), R13.

### D4 — Gates

`scripts/gate.sh` runs G1-G7 (`tech-stack.md`) in order and exits non-zero at the first failing
gate, naming it; `--list` prints the gates and the test modules in each.

G5 works as follows:

- It starts the launcher with `--port 0`, waits for its ready line, and stops it in a Python
  `finally`, however the run ends.
- It runs pytest from `.tck-venv` with `vendor/tck` as the working directory, with the arguments
  `run_tck.py` would build (cite `run_tck.py`): `tests/compatibility/`, `--sut-host=<url>`,
  `--tb=short`, `--transport=jsonrpc`, `--media-type-spec-version=1.0.1`, `-m must`, `-q`, and
  `--self-contained-html` for the HTML report.
- It adds: `-k 'not TestPushNotificationDelivery'` (R14), `-p no:cacheprovider`, and
  `--junitxml`, `--html` and `--compatibility-report` paths under `runs/<timestamp>-tck/`. It sets
  `PYTHONDONTWRITEBYTECODE=1`, so nothing is written inside `vendor/`. `run_tck.py` itself is not
  used, because it creates `reports/` in the TCK tree.
- It parses the junit file and fails on any failure or error, on any skip whose reason is not on
  the allowlist in `tools/tck_skips.json`, and on fewer than 76 passes (R14).
  The allowlist: transport not configured; push or `extendedAgentCard` not declared;
  "Agent supports streaming"; required extension not declared. It also holds the two known defects
  of R22, each accepted only for that exact test with that exact reason.
- While the TCK runs, it samples `/proc/net/tcp` and `/proc/net/tcp6` and fails on any listening
  socket of its process tree that is not on 127.0.0.1 or ::1.

G6 treats as a home-directory path any absolute `/home/<name>/` or `/Users/<name>/`; `~/` is
allowed. G7 reads the C rows of every `validation.md` and fails on a named path, class or method
that does not exist, and on a row naming nothing. *Source:* R1, R14, R15, R22, tech-stack gates.

### D5 — CI

`.github/workflows/ci.yml` runs on push and pull request: checkout with submodules, install uv
0.13.7, `scripts/bootstrap.sh`, `scripts/gate.sh`, then a step that fails unless
`git status --porcelain` is empty and `git -C vendor/<each> status --porcelain --ignored` is empty.
On failure it uploads `runs/` as an artifact, so a red run can be read (the sister repo's could
not be). Cache uv keyed on both lockfiles. The phase closes only on a passed run of `main` whose
ID the Result cites. *Source:* A1 (sister repo CI red at phase 5-7 closes).

### D6 — Moved to phase 4 (R17)

### D7 — Repo hygiene

`README.md` says what the lab is, its status, and how to set up (clone with
`--recurse-submodules`, then bootstrap). `CLAUDE.md` points agents to `specs/`, says the specs
govern, and names `/a2a-pickup` and `/a2a-handoff`. `scripts/install-pre-push.sh` installs a hook
that runs G6 over the commits being pushed. *Source:* R9, R12, the G6 law.

### D8 — Cost record

At close, the Result copies the phase's lines from the cost log (R12): wall-clock hours, commits,
agent runs, and the 5-hour and 7-day usage. A register row then re-sizes phases 1-3, splitting any
phase expected to exceed one usage window. *Source:* R6.

## Build order

1. D1 and D3 (pins, `pyproject.toml`, `uv.lock`, bootstrap), with the `.gitignore` from D1.
2. D2, test first. The e2e test fetches the card, then sends every `messageId` prefix the
   executor defines and compares each outcome (Task state, or error code) with
   `tests/fixtures/prefix-outcomes.json`; then build the launcher. **Stop point** if any prefix
   returns an SDK error not recorded in the register (R18 records `tck-message-response`).
3. G5 with the TCK. **Stop point** if any MUST test fails or skips outside the allowlist: report
   the tests to the owner, and change neither the TCK nor its executor.
4. G1-G4, G6, G7 and `gate.sh`. Each claim row is seen failing once, recorded as one line:
   `C<n> — <file>: <mutation> — <check that failed> — <commit>`.
5. D5: CI green on a branch, then on `main` after the merge. Once, CI is seen red with its `runs/`
   artifact downloaded and read (J3).
6. D7 and D8.
7. Review round, learner walk of the README's setup section, owner check, Result, D8 row, tag
   `phase-00` (phases with a lesson take `lesson-NN`).

## Stop condition

The phase stops at either stop point above, or if bootstrap cannot be made to pass from a clean
clone on this machine.

## Notes for phase 1 (found by the review, not phase 0 work)

- Without an `A2A-Version` header, SDK 1.4.1 answers `-32009 VERSION_NOT_SUPPORTED` *(run)*. That
  follows the spec (§3.6.2): an agent reads an empty value as 0.3, and returns this error if it does
  not support that version. It makes a good first Predict question for lesson 01. (Corrected
  2026-12-22; this note first cited only the 0.3 rule, as if the SDK broke it.)
- The Message reply (R18) needs its own way into lesson 01.
- From the owner check (`audits/owner-check-phase-00.md`), to settle in phase 1's build:
  - The failed `tck-message-response` call leaves a `FAILED` task, seen with `ListTasks`, that the
    error does not name. Lesson 01's note on `-32006` can say so in one sentence.
  - The check for a trace that holds only the card fetch should treat a trailing slash, or
    `localhost` for `127.0.0.1`, as the same address.
  - `scripts/gate.sh` does not check the submodule pins. A gate that reads citations from
    `vendor/spec` should first fail if it is not at its pin.
