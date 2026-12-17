# Plan: an A2A wire lab, built on what mcps-practise taught (rev 2, after adversarial review)

## What the sister repo is, and how it went
- mcp-wire-lab: a tap records every byte between clients and a pinned reference server, and lessons in a fixed shape (predict, run, read the trace) explain each frame with spec citations that a gate checks.
- It started from a constitution plus the phase 1 spec on 2026-10-20. Phases 1-7 were built in 4 days; the process was made lighter twice under usage pressure.
- Phase 8, a "final pass" for checks that had been put off, took 49% of all commits over 5 weeks, added no lesson, and is still open. CI had been red at the phase 5-7 closes.

## Language and tools (chosen by objective, not copied)
- The lab runs on Python 3.12 with one uv lockfile and a2a-sdk 1.4.1. That SDK covers all three bindings and has a 0.3 compatibility layer, and Python is what most learners read.
- The TCK (the official conformance kit) runs from a pinned commit in its own uv project on Python 3.15, because it requires 3.15 (verified). The ITK, TCK and Inspector have no stable releases, so pin commits; the Inspector is optional.
- curl in lessons 01-03, with examples copied from recorded traces, never from the spec. The spec's own examples still show `A2A-Version: 0.3`.
- We write no Go. The interop peer is an agent from a2a-go, built from source at a pinned commit with a pinned Go toolchain. Docker is not used: the lesson's "read the source" step needs that agent's source on disk to cite, and an image would make it a black box. Learners need nothing beyond Go, and only for optional phase 6. Confidence: medium-high. If installing Go stalls the learner walks, run the same pinned commit as a Docker image instead.
- If the Python tap flakes under load (any failure in 20 runs under load), rewrite it in Go behind the same trace format.
- Schema check: generate Python classes from the pinned `a2a.proto` with `grpc_tools.protoc`, which ships its own compiler, and parse every frame strictly. Never validate with the SDK's own copy, since that would check the SDK against itself.

## Core lab: phases 0-3. Each closes with its lesson, tag, review, learner walk, a short owner check and a cited green CI run
0. Setup and charter: pin the spec (v1.0.1), the SDK and the TCK. CI is green from the first commit, and the mission is at most 2 pages. Exit: `run_tck.py --level must --transport jsonrpc` passes against a named agent, and the gRPC capture method is decided. Measure what this phase cost, then re-plan the sizes of phases 1-3.
1. The tap, the viewer, and a minimal deterministic lab agent. The agent takes a public base URL, so its card points clients at the tap. Without that, a client fetches the card through the tap and then talks to the agent directly, and the trace shows only the card fetch; a gate fails such a trace. Lesson 01: send `A2A-Version: 1.0` with the right media type. The first question to predict is what happens with no version header (the agent assumes 0.3). Then send one message, which comes back as either a Message or a Task.
2. The lab agent grows scripted skills and still uses no LLM. Lesson: the task lifecycle: working, input-required, completed; contextId across turns; artifacts; get, list and cancel. From here, the TCK's MUST level is a gate.
3. Async: SSE status and artifact updates. Resubscribing does not replay missed events: you get a snapshot of the task, then only new events, and the lesson predicts the gap. Push notifications: the tap gets a second listener in front of the webhook, and the push config points at it. Tests check order only within one channel and drop duplicate webhook deliveries, never assuming an order across channels.

## Optional phases 4-7, each with an explicit go/no-go
4. One conversation over three bindings, diffed, plus an edge lab: bad version, unknown method, wrong media type, missing auth, an unsupported required extension. gRPC is recorded through a relay built on grpcio's generic handlers and decoded with the pinned proto. That is message-level, not byte-level, and the lesson says so. If that proves too costly, gRPC goes to the backlog.
5. Trust: security schemes, AUTH_REQUIRED, the extended card, a signed card (JWS over JCS) verified by hand, the A2A-Extensions header.
6. Interop against the Go peer built from pinned source; a tour of one request through its source; the TCK run as a lesson; the Inspector (alpha) shown.
7. An era diff, 0.3 against 1.0, using the SDK's compatibility layer.
- Backlog: an agent calling another agent, and an A2A agent that uses an MCP tool (the bridge to the sister repo).

## Copy from mcps-practise
- The JSONL trace with show (`--explain`/`--mermaid`), check and diff; notes keyed to frame identity; the seven-section runnable lessons; the atlas; pinned sources that work offline.
- These gates: end-to-end tests, citations, runnable lessons, no run output in git, named tests existing (G5, G8, G9, G11, G12). A fresh-context lesson walker, and a reviewer on a different model.

## Do differently
- Nothing is deferred past its phase's close. If a phase overruns, cut its scope instead; work is never moved to a later phase.
- Fix the review profile in phase 0, with its lean fallback and the usage level that triggers it written down up front.
- Tests wait for events and never sleep. Set up the heavy-run lock before agents run in parallel.
- Citations use a path and a quoted fragment, with the line number only as a hint, plus a re-anchor tool. Watch upstream from phase 0: the SDK ships about every 10 days.
- Tests check structure (expect blocks, anchors, answer keys kept in data), never lesson prose.
- Lean records: about 15 C rows per phase (the sister repo's phases ran 6 to 29), decision rows of 3 lines at most, and no G1. Mutation testing is limited to one mutant per phase, against the tap's claim that it forwards traffic unchanged.

## Next
- You review this plan. Then I write the phase 0 spec in a fresh session on Opus at high effort; the final plan review is on Opus at xhigh, builds run on Sonnet at medium, and each review uses a different model from the build.
- Settled by you: the repo stays `a2a-practise`, public on GitHub, MIT licence. Docker is my call: not used, see above.
- The review report (Opus, high effort): `audits/plan-review.md`. It found 1 blocker, 5 majors and 8 minors; all are folded in, and I confirmed the blocker and the card-URL finding myself.
