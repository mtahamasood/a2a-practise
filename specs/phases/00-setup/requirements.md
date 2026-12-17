# Phase 0 — Setup and charter: requirements

Facts about upstream were read on 2026-12-18 from the pinned sources named in `tech-stack.md`.

## Objective

From a fresh clone, one command prepares everything, and the owner can start the reference agent
and run the official conformance kit against it, with nothing listening beyond 127.0.0.1 and
nothing a run produces reaching git. No lesson yet: this phase makes lessons possible and measures
what a phase costs, so phases 1-3 can be sized from evidence.

## Scope

In: pins and layout (D1), the reference-agent launcher (D2), bootstrap (D3), gates G1-G7 (D4),
CI (D5), the gRPC capture measurement (D6), repo hygiene (D7), the cost record (D8).
Out: the tap and any lesson (phase 1); HTTP+JSON and gRPC serving (phase 4); push notifications
(phase 3); the raw client (phase 3).

### D1 — Pins and layout

`vendor/spec` is a submodule of `a2aproject/A2A` at tag `v1.0.1` (commit `3303592588e3`);
`vendor/tck` is a submodule of `a2aproject/a2a-tck` at `5e6f37c2d38e` (main, 2026-11-18; the TCK has
no releases). `pyproject.toml` pins `a2a-sdk[http-server,grpc]==1.4.1`, `.python-version` is `3.12`,
and `uv.lock` is committed. The lab's code lives in `labagent/` (this phase), `tests/`, `scripts/`
and `tools/`. Git ignores `runs/`, `.venv/` and `.tck-venv/`.

*Rejected:* installing the SDK from a submodule, since the lab teaches the released package
learners will use; it is cited from the installed tree. *Source:* R2, R4.

### D2 — The reference-agent launcher

`python -m labagent --port <p> [--public-url <u>]` loads `TckAgentExecutor` from
`vendor/tck/sut/a2a-python/sut_agent.py` by file path, unchanged. It serves it with the SDK's
`DefaultRequestHandler` and an in-memory task store: JSON-RPC at `/` and the card at
`/.well-known/agent-card.json`, on 127.0.0.1 only. Its card names the lab, declares
`streaming: true` and `pushNotifications: false`, and one interface: `JSONRPC`, protocol version
`1.0`, URL `--public-url` (default `http://127.0.0.1:<p>`). Phase 1 points `--public-url` at the
tap. When the socket accepts connections it prints one line, `ready <url>`, on stdout, and tests
and scripts wait for that line, never for a time. SIGINT and SIGTERM stop it with exit 0.

*Rejected:*
- The samples' helloworld agent: it covers no task lifecycle, and its card is fixed at
  `127.0.0.1:9999`, so clients would bypass a tap.
- Running `sut_agent.py` as is: it binds `0.0.0.0`, and one variable (`SUT_HOST`) sets both its
  card URL and the port it binds, so its card cannot point at a tap.
- Writing our own executor: it would duplicate a deterministic behaviour set that the TCK
  maintains and that lessons can cite.

*Cost accepted:* behaviours are chosen by `messageId` prefix (`tck-complete-task`,
`tck-input-required` and so on), which reads like a test kit; lesson 01 says so. The TCK's
generated code is written against the SDK's main branch, so its fit with 1.4.1 is unproven until
build step 2 (a stop point). *Source:* R3.

### D3 — Bootstrap

`scripts/bootstrap.sh` (bash, `-h` prints usage) checks, in order, and stops at the first failure
with a one-line reason:
- `uv` is present;
- both submodules are checked out at their pinned commits (it checks out nothing itself);
- `uv sync --locked` succeeds for the lab;
- `uv sync --locked` succeeds for the TCK on Python 3.15, with `UV_PROJECT_ENVIRONMENT=.tck-venv`
  so that nothing is written inside the submodule.

It then installs the pre-push hook (D7). Bootstrap is the only step that uses the network.
*Source:* A1 (sister repo bootstrap), R4.

### D4 — Gates

`scripts/gate.sh` runs G1-G7 (`tech-stack.md`) and exits non-zero on the first failing gate,
naming it; `--list` prints the gates and the test modules in each. G5 runs `run_tck.py --level must
--transport jsonrpc` against a launcher it starts on a free port, writing the TCK's reports under
`runs/<timestamp>-tck/`. G7 reads every `validation.md` and fails on a named check that does not
exist. *Source:* R1, tech-stack gates.

### D5 — CI

`.github/workflows/ci.yml` runs on push and pull request: checkout with submodules, install a
pinned uv, `scripts/bootstrap.sh`, `scripts/gate.sh`. On failure it uploads `runs/` as an artifact,
so a red run can be read (the sister repo's CI could not be). The phase closes only on a passed run
of `main` whose ID the Result cites. *Source:* A1 (sister repo CI red at phase 5-7 closes).

### D6 — How gRPC will be recorded (measurement)

Spike outside the tree (scratchpad, never committed): a relay built on grpcio's generic handlers
sits between the SDK's gRPC client and a gRPC-serving copy of the reference agent, forwards one
unary `SendMessage` and one server-streaming `SendStreamingMessage`, and records each message's
bytes, decoded with classes generated from the pinned `a2a.proto` by `grpc_tools.protoc`. Result:
works or does not; lines of code; any byte or ordering change seen. The decision is recorded as a
register row: either the phase 4 tap records gRPC at message level, or gRPC moves to the backlog.
*Source:* plan rev 2 (review M4).

### D7 — Repo hygiene

`README.md` says what the lab is, its status, and how to set up. `CLAUDE.md` points agents to
`specs/` and says that the specs govern. `.gitignore` covers `runs/`, `.venv/` and `.tck-venv/`.
`scripts/install-pre-push.sh` installs a hook that runs G6 over the commits being pushed.
*Source:* R9, the G6 law.

### D8 — Cost record

At close, the Result records: wall-clock hours, commits, agent runs, and the 5-hour and 7-day usage
before and after. A register row then re-sizes phases 1-3, splitting any phase expected to exceed
one usage window. *Source:* R6, plan rev 2 (review M5).

## Build order

1. D1 and D3 (pins, `pyproject.toml`, `uv.lock`, bootstrap), with D7's `.gitignore`.
2. D2, test first: the e2e test fetches the card and sends a `tck-complete-task` message; then the
   launcher. **Stop point** if `TckAgentExecutor` does not run on `a2a-sdk` 1.4.1.
3. G5 with the TCK. **Stop point** if any MUST test fails: report the failing tests to the owner,
   and change neither the TCK nor its executor.
4. G1-G4, G6, G7 and `gate.sh`; each gate is seen failing once.
5. D5: CI green on a branch, then on `main` after merge.
6. D6 spike and its register row.
7. Review round, learner walk of the README's setup section, owner check, Result, D8 row, tag
   `phase-00`.

## Stop condition

The phase stops at either stop point above, or if bootstrap cannot be made to pass from a clean
clone on this machine.
