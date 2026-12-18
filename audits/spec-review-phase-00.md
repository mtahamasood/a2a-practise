# Spec review: phase 0 (a2a-practise @ 0d24806)

Reviewer: adversarial subagent (Opus), 2026-12-18. Scope: `specs/phases/00-setup/*`, the constitution. Contract: buildable by Sonnet-medium with no questions, falsifiable checks, binary exits, real stop points, A1-A5.

**What I ran** (scratch only): TCK cloned at `5e6f37c2`; lab venv `a2a-sdk[http-server,grpc]==1.4.1` on 3.12; a D2-shaped launcher (JSONRPC-only card, `DefaultRequestHandler`, in-memory store, 127.0.0.1); `run_tck.py --level must --transport jsonrpc` three times inside a fake repo with the TCK as a real submodule, sampling `ss -ltnp`; `uv sync --locked` for the TCK on 3.15. Deviation: the 3.15 build did not finish, so the TCK ran on 3.12 from `uv export --locked` (its code compiles on 3.12; test logic is version-independent).

**Counts:** 1 blocker, 8 major, 8 minor.

## Blocker

**B1. G5 opens a 0.0.0.0 listener, so E ("anything listens on a non-loopback interface") and the loopback law cannot hold.** `tck/webhook/server.py:50` `host: str = "0.0.0.0"`; session fixture `conftest.py:199-205`; the `@must` class `TestPushNotificationDelivery` (`test_push_notifications.py:411-423`) requests it *before* its push-capability skip. Live: during the MUST run, `ss` showed `0.0.0.0:33915 python pid=511173` (TCK pytest). The spec forbids editing the TCK.
*Fix:* D4: G5 passes `-- -k 'not TestPushNotificationDelivery'` (they skip anyway; push is false), with a register row. Verified: no wildcard listener, 76 passed, exit 0.

## Major

**M1. MUST fails on the launcher as specified: CORE-SEND-003** ("Expected ContentTypeNotSupportedError but operation succeeded", exit 1). SDK 1.4.1 has the check but off: `DefaultRequestHandler(validate_input_modes=False)` (`default_request_handler.py:107`). With `True` and card `defaultInputModes: ["text/plain"]`: exit 0, 76 passed. As written, stop point 3 fires deterministically.
*Fix:* D2: "`DefaultRequestHandler(..., validate_input_modes=True)`; card `defaultInputModes` and `defaultOutputModes` `["text/plain"]`."

**M2. "MUST passes" is not a sound exit: skips hide failures.** The green run had 153 skips, one of them `TestMessageResponse::test_returns_message_with_text_part[jsonrpc]`, skipped because `send_message failed: Received Message object in task mode` (an SDK error). The helpers skip on any send failure (`_task_helpers.py:90-98`).
*Fix:* G5 parses its `junit.xml` and fails on any skip whose reason is outside an allowlist ("Transport '…' not configured", push or extendedAgentCard not declared, "Agent supports streaming", required-extension not declared) and on passed < 76. Add a C row whose mutation breaks one prefix.

**M3. The executor's Message reply is broken on 1.4.1, and stop point 2 cannot see it.** `tck-message-response` → JSON-RPC `-32006 INVALID_AGENT_RESPONSE` (curl repro): `sut_agent.py:71-72` enqueues a Task first, then `:112-113` a Message. Step 2 tests only `tck-complete-task`. The roadmap's phase 1 / plan lesson 01 expects "a Message or a Task".
*Fix:* step 2's e2e test sends every prefix the lessons will use. Define stop 2 as "any such prefix returns an SDK error". The owner records now, in a register row, whether lessons may show a Message reply.

**M4. D1's pins cannot import the executor.** `sut_agent.py:11 import uvicorn`; uvicorn is not in `a2a-sdk[http-server]` (`ModuleNotFoundError` when loading by path). Once added, the load works (side effect: `logging.basicConfig(INFO)` on stderr, `:47`).
*Fix:* D1 also pins `uvicorn` (0.58.0 worked), ruff and mypy (dev group). Otherwise a literal builder trips stop 2 falsely.

**M5. The TCK env on 3.15 compiles grpcio from C++ source.** The TCK lock pins grpcio 1.78.0, which has wheels only up to cp314; librt 0.7.8 and markupsafe 3.0.3 are also sdist-only. `uv sync --locked` ran 8 min 20 s and was still in `cc1plus` when my timeout ended it. This hits bootstrap (needs `c++`, unchecked), M2 wall time, J1, and every CI run.
*Fix:* bootstrap checks `c++`; CI caches uv (`setup-uv` `enable-cache`, key on `vendor/tck/uv.lock`); budget the time in M2. Or, by a register row amending R4: build `.tck-venv` on 3.12 from `uv export --locked` (worked here).

**M6. Writes into `vendor/` are invisible to C1 and C9.**
- `UV_PROJECT_ENVIRONMENT=.tck-venv uv sync --project vendor/tck` created `vendor/tck/.tck-venv`: a relative path resolves against the project.
- `run_tck.py` must run from the TCK root, and it writes `reports/` and `.pytest_cache` there (`run_tck.py:24,65,150`).
- `git status --porcelain` stayed empty throughout (the TCK `.gitignore` covers both, and uv writes `*` into the venv). So C1 and C9 pass while D3 ("nothing written inside the submodule") and D4 ("reports under `runs/`") are false.
- C9 also lives in G4, so the gate runs a test that runs the gate, and that test fails in any tree with uncommitted work.

*Fix:* absolute `UV_PROJECT_ENVIRONMENT="$ROOT/.tck-venv"`; G5 appends `-p no:cacheprovider --junitxml= --html= --compatibility-report=` under `runs/…` (verified; an empty `vendor/tck/reports/` still appears). C1 and C9 assert `git -C vendor/<x> status --porcelain --ignored` is empty. C9 runs as a CI step after `gate.sh`, not inside it.

**M7. The roadmap exit contradicts D3.** `roadmap.md:85`: "bootstrap.sh checks out the pinned spec and TCK"; `requirements.md:59`: "it checks out nothing itself". A binary exit cannot satisfy both.
*Fix:* the roadmap reads "from a `git clone --recurse-submodules`", and the README says so.

**M8. Claims with no check.** D3 "only step that uses the network", D5 "uploads `runs/` on failure" (the sister-repo lesson D5 cites), the D7 pre-push hook, D2 SIGINT, and E's listener condition (violated, see B1).
*Fix:* a C row sampling listeners during G5 (`/proc/net/tcp*`, non-127.0.0.1 → fail); M2 runs the gate with the network off; a J row "CI seen red once, artifact downloaded, run ID"; a test that the hook rejects a commit with a `runs/` file.

## Minor (not blocking; most verified by reading)

- **m1** `run_tck.py` requires `--sut-host` (`:106-110`); D4 omits it and the cwd rule.
- **m2** A plain uvicorn 0.58 `Server.serve()` launcher exits **143** on SIGTERM (reproduced). C4 catches it; add a one-line hint to D2.
- **m3** C2's method is unspecified. A connect to 127.0.0.1 also passes for a 0.0.0.0 bind. *Fix:* assert the socket's local address and refuse a connection via a non-loopback host address.
- **m4** G6's "home-directory path" is undefined. `.claude/skills/a2a-handoff/SKILL.md:29` contains `~/.claude/usage_snapshot.json`; if `~/` counts, C7's `test_repository_passes` fails on day one.
- **m5** `tech-stack.md:146-147` says "no mutation testing of the lab's own tooling", but the validation makes G6/G7 claim code (C7, C8). Field guide §7 sides with the validation; amend tech-stack (needs a row, per R8).
- **m6** Field guide §13 says build gates when first violated. G6 and G7 are pre-emptive (sister-repo incidents), but no register row records that.
- **m7** Unspecified for the builder: free-port choice and `--port 0`, the timeout for the ready line, how `gate.sh` stops the launcher (trap), the uv version for CI (local is 0.13.7), and the record format for "each gate seen failing once".
- **m8** Scope: D6 serves only optional phase 4 (R6 go/no-go). Moving it to phase 4's start saves phase 0 a gRPC-serving agent copy. Confidence medium; the risk is a phase 4 go/no-go without its cost known.

Aside for phase 1: with no `A2A-Version` header, the SDK returns `-32009 VERSION_NOT_SUPPORTED` ("0.3 … not supported"). It does not silently get 0.3.

## Verified

**By running:** points 1-3 of the brief; B1, M1-M6, m2. All processes I started were stopped, heavy scratch was deleted, and the repo is untouched.

**By reading:** M7, M8, m1, m3-m8; A1-A5 are traced (R1-R12, all asks covered); G-numbering is consistent; the constitution is 168 lines.

**Not checked:**
- The TCK on real 3.15 end to end (build unfinished).
- mypy `--strict` over a by-path import.
- GitHub runner behaviour (compiler, cache, user namespaces).
- The `.claude/skills` content.
- D6 feasibility.
- SHOULD/MAY results.
