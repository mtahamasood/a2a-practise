# Adversarial review: A2A wire lab plan

Reviewer: adversarial subagent (Opus), 2026-12-18. Scope: `plan-for-review.md`. Contract: owner request, the "choose by objective" meta-rule, short Markdown with no tables.

Counts: 1 blocker, 5 major, 8 minor.

## Blocker

**B1. Phase 0 cannot pass as written: the TCK requires Python 3.15.** The plan says the lab uses Python 3.12 with one lockfile that the TCK, ITK and samples share.
- a2a-tck `pyproject.toml` has `requires-python = ">=3.15"` (commit 104a7b4a, 2026-11-06), and the TCK has no releases.
- The helloworld sample pins `a2a-sdk==1.1.0`, not 1.4.1.
- The ITK needs the toolchain of every peer it uses.
- Local Python is 3.12.3; uv can fetch 3.15.2.

Fix: say "the lab runs on Python 3.x. The TCK runs from a pinned commit in its own uv project, on 3.15." Change the phase 0 exit to "`run_tck.py --level must --transport jsonrpc` passes against the named agent".

## Major

**M1. The agent card sends clients around the tap.**
- The helloworld card advertises `url='http://127.0.0.1:9999'`.
- The SDK `ClientFactory` connects to `selected_interface.url` (client_factory.py:389), not to the URL the card was fetched from.
- So a reverse-proxy tap records the card fetch and then nothing.

Fix: the lab agent takes a configurable public base URL and points the card at the tap; the tap never rewrites traffic. Lesson 01 predicts it; a gate fails a trace holding only the card fetch.

**M2. Sending curl without the version header silently gets 0.3.**
- Spec §3.6.1 (line 712): "0.3 will be assumed for empty header".
- The plan teaches the bad `A2A-Version` case only in phase 4.
- The spec's own examples show `A2A-Version: 0.3` and `"method": "category/action"` inside the 1.0 document.

Fix: lesson 01 sends `A2A-Version: 1.0` and the right media type (`application/a2a+json` for HTTP+JSON). Its first prediction is "what happens with no header?" Build curl examples from recorded traces, never copy them from the spec.

**M3. Push notifications break "tests wait for events in order".**
- The webhook is a separate POST from the agent to the client. Every binding uses the HTTP+JSON payload (§3.5.3, §4.3.3).
- Order is guaranteed only within one stream (§3.5.2).
- "Clients SHOULD process notifications idempotently, as duplicate deliveries may occur."
- A tap in front of the agent never sees the webhook.

Fix: give the tap a second listener in front of the webhook, and point the push config URL at it. Tests check order within each channel and remove duplicate webhook events; they never assume an order across channels.

**M4. gRPC capture has no design.**
- The phase 1 tap handles HTTP and SSE only, but phase 4 diffs all three bindings.
- curl cannot speak gRPC, and grpcurl, go, protoc and buf are all missing on this machine.

Fix: decide in phase 0 how gRPC gets recorded. One option is a relay built on grpcio's generic handlers: it records the raw message bytes and decodes them with the pinned proto. That gives a message-level trace, not a byte-level one; say so. The other option is to move gRPC to the backlog.

**M5. Eight phases, each with six close obligations, repeat the overreach.**
- In the sister repo, the lean profile (LP5/LP7) moved learner walks, J rows, the atlas and mutation testing into phase 8, because closing each phase was expensive.
- This plan puts all of that back in every phase and adds an owner check. "Fits in one usage window" has not been measured.

Fix: declare phases 0-3 (card, message, lifecycle, streaming and push) the core lab. Each of phases 4-7 needs an explicit go/no-go. If a phase overruns, cut its scope and never defer work. Re-plan after measuring what phase 0 actually cost.

## Minor

- **m1. Generating a schema from the proto needs a non-Python toolchain.** The official `a2a.json` is an uncommitted build artifact made by `protoc-gen-jsonschema` through buf remote plugins (network). Fix: generate `a2a_pb2` from the pinned `a2a.proto` with `grpc_tools.protoc` (it ships its own protoc), then validate frames with a strict `json_format.Parse`. Do not validate with the SDK's own `a2a_pb2`, which would check the SDK against itself.
- **m2. Phase 1 names no agent.** Phase 2 builds the lab agent, but lesson 01 already needs one. Fix: build a minimal deterministic agent in phase 1. Also run the TCK `--level must` as a gate against it from phase 2.
- **m3. Go is not installed.** The ITK container has every toolchain, and a2a-go ships an ITK agent (`itk/main.go`). Fix: use that pinned agent in Docker as the peer and write no Go. Give the "rewrite the tap in Go" fallback a measurable trigger.
- **m4. Resubscribe does not replay missed events.** The v1.0 spec has no Last-Event-ID or replay: `SubscribeToTask` returns the current Task, then only new events. Fix: the lesson predicts that events during the gap are lost and only the snapshot remains.
- **m5. "About 30 C rows per phase" is not lean.** Sister phases had 6, 9, 12, 13, 16, 19 and 29 C rows. Fix: cap at about 15.
- **m6. "No mutation testing" goes too far the other way.** Fix: the reviewer runs one mutant per phase against the tap's "forwarded unchanged" claim.
- **m7. Some facts need precision.**
  - The Inspector is at v1.0.0-alpha.2: pin it and mark it optional.
  - The TCK and ITK have no releases: pin commits.
  - The SDK released 10 times since 2026-09-08, about every 10 days, not weekly.
  - The TCK has no "smoke test" mode.
- **m8. The review profile is "fixed" in phase 0 with no pressure valve.** The sister repo renegotiated its profile twice. Fix: define the lean fallback and the trigger for it up front.

## What I checked

Spec v1.0.1 (version header, media type, ordering, push payload, replay, `kind` migration); A2A repos' releases; TCK and ITK pyproject and READMEs; SDK v1.4.1 tree, compat, push validator, `client_factory`; helloworld sample; local toolchains; sister repo dates, tags, roadmap, C rows.

## Not checked

SDK push-sender concurrency; SSE buffering in a Python tap; the Inspector offline; a2a-cli for gRPC; the ITK Python agent; a2a-sdk on 3.15; the sister repo's race audits and its 49% and 45% figures. Nothing was run.
