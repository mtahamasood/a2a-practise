# Tech stack

Locked choices. Changing a row means a register row in `mission.md` first, with its reason.

| Area | Choice | Why |
| --- | --- | --- |
| Lab language | Python 3.12, uv, one `uv.lock` | R2: the official SDK and the TCK are Python; one toolchain keeps one set of gates. |
| SDK | `a2a-sdk` 1.4.1 from PyPI, extras `http-server`, `grpc`; `uvicorn` 0.58.0 | Reference implementation of all three bindings; uvicorn serves the launcher. |
| Spec | `vendor/spec`: submodule `a2aproject/A2A` at tag `v1.0.1` (`3303592`) | The normative `specification/a2a.proto`, offline, citable. |
| Conformance | `vendor/tck`: submodule `a2aproject/a2a-tck` at `5e6f37c`, own venv `.tck-venv` on Python 3.12 from the hashed `tools/tck-requirements.txt` | R13, R20. |
| Reference agent | `labagent/` launcher + the TCK's `TckAgentExecutor`, unchanged; a small lab executor in front of it answers `lab-` messages, and the lab's task store says when a task was saved | R3, R33, R38. |
| Trace parsing | `h11` 0.16.0 | R25: the HTTP/1.1 parser uvicorn already brings; it does no I/O, so the tap's recordings are parsed afterwards. |
| Schema check | `grpcio-tools` 1.86.1, `googleapis-common-protos` 1.76.0, `protobuf` 7.37.0 | R35: the protobuf compiler and types that the SDK already brings; they build the check from the pinned `a2a.proto`. |
| Tests | stdlib `unittest`; ruff; mypy `--strict` | No test framework to learn; same as the sister repo, where it worked. |
| CI | GitHub Actions, uv 0.13.7, `scripts/gate.sh` as the only entry point | Local and CI run the same thing. |
| Interop peer (phase 6) | a2a-go at a pinned tag, built with a pinned Go toolchain | R5. |

## Gates

`scripts/gate.sh` runs every gate; CI runs `scripts/gate.sh`. A gate is added in the phase whose
rule first needs it, together with a test that shows it failing.

- **G1** lint (ruff) and **G2** types (mypy `--strict`) over the lab's own code.
- **G3** unit tests. **G4** end-to-end tests against the real reference agent.
- **G5** conformance: the TCK's MUST tests over JSON-RPC against the reference agent, with a skip
  allowlist and a minimum pass count (R14, R22), and no non-loopback listener while it runs.
- **G6** no run output tracked: nothing under `runs/`, no TCK report, no home-directory path or
  secret-shaped string in tracked files; also a pre-push hook.
- **G7** named checks exist: every check a validation row names exists in the tree. While the
  highest-numbered phase is open, its missing checks are listed as pending (R26).
- **G8** citations resolve: every citation in `README.md`, `docs/` and the answers files names a
  file that holds its fragment exactly once (R28).
- **G9** lesson blocks run as written: every `run` block of every lesson prints what the lesson says
  (R28). It uses ports 9996-9998 and replaces `runs/lesson-01.jsonl`, `runs/lesson-01-bypass.jsonl`,
  `runs/lesson-02.jsonl`, `runs/lesson-02-experiments.jsonl`, `runs/lesson-03.jsonl` and
  `runs/lesson-03-experiments.jsonl`.
- The frame schema check (`labtap.schema`, phase 2) is no gate of its own: it runs in G4 over a
  recording of every behaviour, and in G9 as a block of lessons 02 and 03 (R35).

## Review profile (R8)

Per phase, fixed before phase 1:

- One adversarial review round on the phase's new code and docs, by a different model from the
  builder, reproducing each defect before rating it. Budget: at most a quarter of the phase's effort.
- Seen-to-fail: each C row marked *claim* is broken once by a hand-applied mutation and seen to
  fail; one line per row in the Result. Gate checks count as claim code (R16); no mutation tool.
- About 15 C rows per phase at most.
- Learner walk: a fresh agent with no project context follows the new lesson from the README in a
  clean clone; its list of stalls and wrong answers is committed, its log is not.
- Owner check: 15 minutes, explain one exchange, change one thing and predict, debug one fault.
  If the owner waives it, a lesson test takes its place (R36): one fresh agent that has read only the
  lessons predicts the answers in writing, then runs them.

**Lean fallback**, triggered when the 5-hour usage passes 75% during a phase or the phase runs 50%
over its estimate: the review reads the diff without reproducing minor findings, and the learner
walk covers the new lesson only. Everything else on the close list still happens (R7).

## Laws (earned in the sister repo)

- **Timing-free tests.** Wait for the event, never `sleep` for it; never accept two orders when
  the protocol fixes one, and never assume an order the protocol does not fix (across channels).
- **One heavy run at a time.** Gate, TCK and e2e runs take one shared lock once agents work in
  parallel (4 CPUs, 7 GB).
- **Citations** take the form `root:path "fragment"`. The fragment is unique: it occurs exactly
  once in that file. There is no line number and no re-anchor tool; after a re-pin, G8 names the
  citations that no longer resolve (R28).
- **Tests check structure, not prose**: expect blocks, anchors, and answer keys kept in data files;
  no test searches a lesson for a phrase.
- **Loopback only**: every listener binds 127.0.0.1.
- **A phase closes on CI**: a local green gate is not a close; the Result cites the passed run ID.
