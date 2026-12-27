# Roadmap

One phase at a time. A phase starts only when the previous one is closed, and its spec
(`requirements.md`, `validation.md`) is committed and owner-approved before any of its code.
Exit criteria are binary. Every phase from 1 on ships its lesson and walkthrough and closes with
a `lesson-NN` tag. Every phase closes with all of the following, never deferred (R7): its review
round, its seen-to-fail records, a learner walk of its lesson in a clean clone, a 15-minute owner
check (explain, change, debug) or, if the owner waives it, a lesson test (R36), and a passed GitHub CI run whose ID its Result cites.

Phases 0-3b are the core lab (R37); 3b needs no go/no-go. Lesson 04 belongs to 3b, so phase 4 ships
lesson 05. Phases 4-7 each start only on an owner go/no-go (R6), taken at
the previous close with that phase's measured cost in hand.

## Terms

- **Tap**: the lab's recorder between a client and an agent.
- **Agent card**: the JSON document in which an agent describes itself.
- **Trace**: the file the tap writes, holding the bytes each side sent.
- **Frame**: one request, one reply, or one event of a stream, worked out from a trace.
- **Viewer**: the program that shows a trace as frames.
- **Walkthrough**: the notes that explain a lesson's frames one by one.
- **Citation**: a file and a short quote that occurs exactly once in it, used to back a claim.
- **TCK**: the official A2A conformance kit, pinned under `vendor/tck`.
- **G1-G9**: the gates, the checks `scripts/gate.sh` runs; defined in [`tech-stack.md`](tech-stack.md).
- **R1, R2, ...**: rows of the decision register in [`mission.md`](mission.md).
- **SSE**: Server-Sent Events, an HTTP reply that stays open and delivers events one by one.
- **JWS, JCS**: JSON Web Signature, and the JSON Canonicalization Scheme that fixes the bytes
  to be signed.
- **Constitution**: the three governing specs, `mission.md`, this file and `tech-stack.md`.

## Phases

| # | Phase | Exit criteria (all must hold) |
| --- | --- | --- |
| 0 | **Setup and charter** | Constitution and phase 0 spec approved; from a `git clone --recurse-submodules`, `scripts/bootstrap.sh` checks the pins and builds both Python environments, writing nothing inside `vendor/`; the lab launcher serves the reference agent over JSON-RPC on 127.0.0.1 with a card URL it is given; the TCK's MUST tests over JSON-RPC pass against it under G5's rules (R14) with no non-loopback listener; `scripts/gate.sh` passes locally and in CI; the phase's cost is recorded and phases 1-3 re-sized from it. |
| 1 | **Tap, viewer, the card and one message** | The tap records every HTTP exchange (requests, replies, SSE events) between client and agent while forwarding bytes unchanged; the viewer shows a trace as a timeline, a Mermaid diagram, and with walkthrough notes inline; a trace holding only the card fetch fails a check; lesson 01 (curl: fetch the card, send one message with and without `A2A-Version`) runs as written and is explained frame by frame. |
| 2 | **The task lifecycle** | Lesson 02 drives the reference agent through working, input-required, completed and cancel, with `contextId` across turns, artifacts, `GetTask` and `ListTasks`; a small lab executor supplies the Message reply and `rejected`, and lesson 02 shows both; the TCK's executor stays unchanged (R27); every frame passes the schema check built from the pinned proto; the TCK MUST level stays a gate. |
| 3 | **Streaming** | Lesson 03 covers SSE status and artifact updates and `SubscribeToTask` after a dropped stream (no replay: snapshot then new events); tests check order only within one channel. |
| 3b | **Push and the raw client** | Lesson 04 covers push notifications to a local webhook behind a second tap listener; tests check order only within one channel and tolerate duplicate webhook deliveries; a raw Python client (no SDK) runs the lesson 01-04 tour, push included. |
| 4 | **Three bindings and the edge lab** (go/no-go) | Starts with the gRPC capture spike (R17); one conversation recorded over JSON-RPC, HTTP+JSON and gRPC and diffed; edge experiments (no or bad `A2A-Version`, unknown method, wrong media type, missing auth, unsupported required extension) recorded and explained against the spec. |
| 5 | **Trust and extensions** (go/no-go) | Security schemes on the card, `AUTH_REQUIRED`, the extended card, a signed card verified by hand (JWS over JCS), and the `A2A-Extensions` header, each recorded and explained. |
| 6 | **SDKs and interop** (go/no-go) | The raw client and the Python SDK client run the same tour and the diff is explained; an a2a-go agent built from pinned source is the peer for the same tour; one request is followed through its source; the TCK run is itself a lesson. |
| 7 | **The 0.3 era** (go/no-go) | The same tour in 0.3 via the SDK's compat layer, diffed against 1.0 message by message. |

## Backlog — parked, not promised

- An agent calling another agent (multi-hop), and an A2A agent that uses an MCP tool (bridge to
  the sister repo).
- The A2A Inspector (alpha) as a lesson aside; an HTML trace viewer; a `--markdown` output of the
  trace viewer (phase 1 review, m1).
- The a2a-itk instruction-driven agents as peers.

## Upstream watch

Pins (`tech-stack.md`) move only through a phase of their own: spec first, re-pin, fix the
citations that G8 names as no longer resolving, gate, review. Check at each phase close and at least monthly: the A2A releases page,
`a2a-sdk` on PyPI (it ships about every 10 days), the TCK's main branch. Record each check as one
dated line under this heading.

- 2026-12-18: spec v1.0.1 (2026-05-28) is latest; `a2a-sdk` 1.4.1 (2026-12-08); TCK main
  `5e6f37c` (2026-11-18), no releases.
- 2026-12-22 (phase 0 close): no change; spec v1.0.1, `a2a-sdk` 1.4.1 and TCK main `5e6f37c` are
  still the latest.
- 2026-12-23 (phase 1 close): no change; spec v1.0.1, `a2a-sdk` 1.4.1 and TCK main `5e6f37c` are
  still the latest.
- 2026-12-27 (phase 2 close): no change; spec v1.0.1, `a2a-sdk` 1.4.1 and TCK main `5e6f37c` are
  still the latest.
- 2026-12-27 (phase 3 close): no change; spec v1.0.1, `a2a-sdk` 1.4.1 and TCK main `5e6f37c` are
  still the latest.
