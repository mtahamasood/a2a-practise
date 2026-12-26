# Mission

**a2a-practise** is a public learning lab for the Agent2Agent (A2A) protocol, for its owner (a
protocol-implementation engineer who thinks from first principles) and for anyone who wants to
understand A2A below the SDKs. It lets a learner see every exchange between A2A clients and a real
pinned agent, predict it, record it, and explain it against the normative spec and the source on
both sides. Success is measured in learning value: a reader who follows the lessons can predict,
read and explain every message, and can check that claim against the running system. Lessons
assume JSON, HTTP, a terminal and reading Python; nothing about A2A or JSON-RPC.

It follows the spec-driven method of `agent-clinic/SDD-FIELD-GUIDE.md` (the same method as the
sister repo `mcps-practise`), sized as a small project (field guide §13): spec before code,
binary exits, a dated decision register, seen-to-fail checks, one adversarial review per phase.

## Stakeholder asks

The owner's asks, verbatim (typos kept). Every requirement traces to one of these or to a dated
register row.

- **A1** (2026-12-18): "I want you to see the way the sister repo mcps-practise is organized , how it started , what is its purpose , how it progressed , with respect to the mcp protocol , and plan doing the same for a2a protocol ( https://a2a-protocol.org/latest/#explore-further) in this repo. Use any learnings in the mentioned sister repos history for doing better here if possible"
- **A2** (2026-12-18): "you do not have to use the same programming language as is used in the sister repo. use whateveer best serves the objectives of learning a2a handson , mentioning this explicitly just in case if it is not clear to you as a meta lesson"
- **A3** (2026-12-18): "repo name let it remain what it is. yes it is public on github with mit license. not sure about docker , decide based on the value of learning and alignment with this project objectives"
- **A4** (2026-12-18): "make sure you are using the spec driven development , are you?"
- **A5** (2026-12-18): "i do , i also want to have specific handoff and pickup skill for this repo" (answering whether the phase 0 spec is approved and may be committed)
- **A6** (2026-12-18): "yes" (answering whether the amended phase 0 spec, after its review, is approved and may be committed)
- **A7** (2026-12-22): "yes" (answering whether the phase 1 spec, after its review, is approved, including register rows R24-R28)
- **A8** (2026-12-22): "for the answers , open two agents : 1 with opus xhigh and 2nd with sonnet high  , ask it these quesrtions and get their answers with recommendations, pros and cons , rationale and recommendations , log their answers to git . Then evaluate the answers yourself and act on them as if they both are together placeholders for me having answered them" (on the phase 0 owner check; A7 approves the phase 1 spec and arrives with it)
- **A9** (2026-12-23): "use yourselef as a controller and keep the context bloat in control. delegate tasks and get work done through sub agents of optimal type, model and effort . OPtimize for context , efficiency , correctness and clock time to completion of gate . you may use up to 10 sub agents simultaneously. In this session, do not ask me about recommendations that are high confidence and low risk , and decide them yourself but do log them and their rationale." (for that session only; the log is `audits/decisions-phase-01.md`)
- **A10** (2026-12-23): "open two agents to answer these like last time" (on the phase 1 owner check, J2; "last time" is A8)
- **A11** (2026-12-23): "R30 confirmed, move main once CI is green" (answering whether R30 is confirmed, and whether `main` may be moved to the phase 1 branch and `lesson-01` tagged)
- **A12** (2026-12-23): "use yourselef as a controller and keep the context bloat in control. delegate tasks and get work done through sub agents of optimal type, model and effort . OPtimize for context , efficiency , correctness and clock time to completion of the work in this session .  you may use up to 10 sub agents simultaneously. In this session, do not ask me about recommendations that are high confidence and low risk , and decide them yourself but do log them and their rationale." (for that session only; the log is `audits/decisions-phase-02.md`)
- **A13** (2026-12-23): "yes" (answering whether the phase 2 spec, after its review, is approved with rows R32-R35, and whether `phase-02-spec` may be pushed)
- **A14** (2026-12-27): "use yourselef as a controller and keep the context bloat in control. delegate tasks and get work done through sub agents of optimal type, model and effort . OPtimize for context , efficiency , correctness and clock time to completion of the work in this session .  you may use up to 10 sub agents simultaneously. In this session, do not ask me about recommendations that are high confidence and low risk , and decide them yourself but do log them and their rationale." (for that session only; the log is `audits/decisions-phase-02.md`)
- **A15** (2026-12-27): "in this session wherever you neeed my input , spawn two agents : one at opus xhigh and the other as sonnet high , assume they are both me , and ask them , whatever they return with , llog to git and evaluaate yourselef and decide in best interest of project objectives without waiting interactively for me" (for that session only; it came after the owner was asked to do phase 2's owner check or to waive it)
- **A16** (2026-12-27): "insstead of me approving , simulate me by two agents : one on opus xhigh and other on sonnet high and have ethem go through it and provide feedback then you evaluate the feedback and incorporarate everything aligned with project obkectives , do not wait for my interactive repsonse" (answering that the phase 3 spec, after its review, would be brought to the owner for approval)
- **A17** (2026-12-27): "proceed with the phase 3 build once the stand-ins approve" (after A16)

## Domain nouns

These nine nouns are the whole system; anything that touches none of them is out of scope until a
spec says otherwise.

1. **Agent card**: the agent's self-description, fetched from `/.well-known/agent-card.json`.
2. **Binding**: JSON-RPC, HTTP+JSON or gRPC, the three ways one operation reaches the wire.
3. **Exchange**: one request and its reply, or one stream, or one webhook delivery, as recorded.
4. **Task**: the unit of work, with its lifecycle states, `contextId`, messages and artifacts.
5. **Reference agent**: the pinned, deterministic agent the lessons talk to (no LLM).
6. **Client**: the learner's curl, the lab's raw client, or an SDK client.
7. **Tap**: the recorder between client and agent (and in front of the push webhook).
8. **Trace**: the recording a tap writes, on the learner's machine only.
9. **Lesson**: a runnable walk through one part of the protocol, with its walkthrough notes.

## Non-goals

- Building an agent or client anyone would ship, or any LLM-backed agent.
- A2A versions other than 1.0 (pinned v1.0.1), except the 0.3 era diff of phase 7.
- Agent frameworks (ADK, LangGraph and the like), registries, gateways, and experimental
  extensions not in the pinned spec.
- Committing run output of any kind: traces, TCK reports and logs stay on the machine that made
  them (lesson from the sister repo's A5).
- Hosting anything on a network interface: everything listens on 127.0.0.1.

## Decision register

Append-only. Rows are at most three lines. "Plan rev 2" (`audits/plan-rev2.md`) is the reviewed
plan the owner approved with "go ahead" on 2026-12-18. Its adversarial review (Opus, high;
`audits/plan-review.md`) found 1 blocker, 5 majors and 8 minors, all folded in.

| Date | Id | Decision | Source |
| --- | --- | --- | --- |
| 2026-12-18 | R1 | Spec-driven per the field guide; constitution = this file, `roadmap.md`, `tech-stack.md`. | A1, A4 |
| 2026-12-18 | R2 | Lab language Python 3.12 (one uv lockfile, `a2a-sdk` 1.4.1); curl in lessons 01-03; no Go written by the lab. Reason: the Python SDK covers all three bindings and a 0.3 compat layer, and the TCK and samples are Python. | A2; plan rev 2 |
| 2026-12-18 | R3 | Reference agent: a lab launcher running the TCK's own deterministic agent logic (`vendor/tck/sut/a2a-python/sut_agent.py`, `TckAgentExecutor`), on 127.0.0.1, with a card URL that can point at the tap. | A1; phase 0 D2 |
| 2026-12-18 | R4 | The TCK runs from a pinned commit in its own uv project on Python 3.15 (it requires >=3.15). | plan rev 2 (review B1) |
| 2026-12-18 | R5 | No Docker. The phase 6 interop peer is an a2a-go agent built from pinned source, so its code can be read and cited; Docker image only if Go install stalls the learner walks. | A3 |
| 2026-12-18 | R6 | Core lab = phases 0-3; phases 4-7 each need an explicit owner go/no-go. | plan rev 2 (review M5) |
| 2026-12-18 | R7 | No final pass: every phase closes complete. If a phase overruns, cut its scope; never defer its close obligations. | A1 (sister repo phase 8) |
| 2026-12-18 | R8 | Review profile and its lean fallback are fixed in `tech-stack.md` before phase 1 and change only by a new row. | A1 (sister repo renegotiated twice) |
| 2026-12-18 | R9 | Repository stays `a2a-practise`, public on GitHub, MIT licence. | A3 |
| 2026-12-18 | R10 | No automated provenance gate (the sister's G1 matched words, not meaning); the phase reviewer checks provenance. | A1 |
| 2026-12-18 | R11 | Owner approved the constitution and the phase 0 spec (`specs/phases/00-setup/`); phase 0 may be built. | A5 |
| 2026-12-18 | R12 | Repo skills `a2a-handoff` and `a2a-pickup` (`.claude/skills/`); the resume pointer stays in private memory, not in this public repo; it also keeps the cost log that phase Results cite. | A5 |
| 2026-12-18 | R13 | Amends R4: the TCK env is built on Python 3.12 from `uv export --locked` (works; on 3.15 its lock compiles grpcio from C++ for 8+ min). Watch for TCK code needing 3.13+. | spec review M5 |
| 2026-12-18 | R14 | G5 excludes `TestPushNotificationDelivery` (its webhook binds 0.0.0.0; it skips anyway with push off) and fails on skips outside an allowlist or fewer than 76 passes. | spec review B1, M2 |
| 2026-12-18 | R15 | G6 and G7 are built in phase 0, before their rule is first broken here (field guide §13), because both rules were broken in the sister repo (run output, a C row naming unwritten tests). | spec review m6 |
| 2026-12-18 | R16 | Gate checks (G5 verdict and listener sampling, G6, G7) are claim code: seen failing once like any claim row. Still no mutation tool on the lab's tooling. Amends `tech-stack.md`. | spec review m5 |
| 2026-12-18 | R17 | The gRPC capture spike moves from phase 0 to the start of phase 4; phase 4's go/no-go may include a one-hour spike. | spec review m8 |
| 2026-12-18 | R18 | Known defect: on `a2a-sdk` 1.4.1 the executor's `tck-message-response` returns `-32006` (Task enqueued before its Message). Phase 0 records it; phase 1's spec decides how lesson 01 shows a Message reply. | spec review M3 |
| 2026-12-18 | R19 | Owner approved the amended phase 0 spec (R13-R18 folded in); phase 0 may be built. | A6 |
| 2026-12-19 | R20 | Owner approved. Amends R13 and phase 0 D3: the TCK env installs from a committed hashed lock, `tools/tck-requirements.txt` (the TCK lock's exact versions, 3.12 hashes), with `--require-hashes`; `uv venv` takes `--clear` so bootstrap can be rerun. Reason: the TCK lock resolves for >=3.15, so its hashed export builds `grpcio`, `markupsafe` and `rpds-py` from source on 3.12 (`rpds-py` needs Rust). Regenerate at every TCK re-pin. | phase 0 build step 1 |
| 2026-12-19 | R21 | Owner approved. Two more known defects of the executor on `a2a-sdk` 1.4.1, recorded as R18 is: `tck-stream-artifact-chunked` returns `-32006` (first chunk sent with `append=True`), and `tck-reject-task` returns `-32603` (bare `A2AError`, no rejected state). The executor stays unchanged. The phase 2 spec must say how `rejected` is shown (its exit criteria need it), and the phase 3 spec how chunked artifacts are. | phase 0 build step 2 stop point |
| 2026-12-20 | R22 | Owner approved. Amends R14 and phase 0 D4: G5 also accepts two known-defect skips, each matched by exact test name and exact reason. (1) `TestMessageResponse::test_returns_message_with_text_part[jsonrpc]`: the R18 defect. (2) `TestJsonRpcErrorCodeMappings::test_content_type_not_supported_error`: the JSON-RPC dispatcher of `a2a-sdk` 1.4.1 never checks the request's `Content-Type`. The test expects `-32005`, but the spec defines that error for the media types of message parts; for JSON-RPC it only says requests use `application/json`. The launcher, the executor and the TCK stay unchanged: a check in the launcher would hide what the released SDK does, which phase 4's wrong-media-type experiment shows. Re-check both at every SDK or TCK re-pin. | phase 0 build step 3 stop point |
| 2026-12-22 | R23 | Phases 1-3 re-sized from phase 0's cost (about 7 hours over several sessions; about 1,900 lines of code and tests). Each is planned to fit one 5-hour usage window, close included. Phase 1 is not split: its draft estimates 1,400 lines, and names what is cut first at 60% usage. Phase 2 grows by a small lab executor, which `rejected` needs (R21). Phase 3 (streaming, push, raw client) is the likeliest to need a split; its spec decides, from phase 1's cost. | phase 0 D8 |
| 2026-12-22 | R24 | Owner approved the phase 1 spec; phase 1 may be built once phase 0 is closed. Replaces R23's figure of 1,400 lines for phase 1 with about 2,200, or 2,650 if tests run as long as phase 0's (the review counted them). Still not split: on 2026-12-22 phase 0's fixes and learner walk, the phase 1 draft and its review together moved the 5-hour window from 11% to 19%. At 60% before steps 1-4 are done, the owner is asked for a split. | A7; phase 1 spec |
| 2026-12-22 | R25 | The tap relays raw bytes; frames are parsed afterwards with `h11` 0.16.0, now a direct dependency (new `tech-stack.md` row). | A7; phase 1 D1, D5 |
| 2026-12-22 | R26 | G7 lists missing checks as pending for the highest-numbered phase while its Status is `open`, and fails if an earlier phase is not `closed` (D13). Amends phase 0 D4. | A7; phase 1 D13 |
| 2026-12-22 | R27 | The Message reply moves to phase 2, with one lab executor for it and for `rejected`; the TCK's executor stays unchanged. Settles R18's question; amends R3 and phase 2's exit. | A7; phase 1 D9 |
| 2026-12-22 | R28 | G8 and G9 as in D11 and D12. A citation has a unique fragment and no line number, so there is no re-anchor tool. Amends the citation law. | A7; phase 1 D11, D12 |
| 2026-12-22 | R29 | Phase 0's owner check (J2) is waived by the owner and replaced by two agents' answers, evaluated by the controlling session (`audits/owner-check-phase-00.md`). The owner's own understanding was not checked. An exception to R7 for phase 0 only: later owner checks stay the owner's. (R24-R28 arrive with the phase 1 spec.) | A8; phase 0 J2 |
| 2026-12-23 | R30 | Decided by the controlling session under A9 and confirmed by the owner (A11). Two clarifications of the phase 1 spec that its review round needed. D3: a trace may hold `data` from a side after its `lost`, because the relay now keeps a reply that the agent sent before it closed. D5: after a client half-close, a reply that the agent then cuts short is still named `cut by client`. No scope, label or claim changes. | A9, A11; phase 1 review T1, T2 |
| 2026-12-23 | R31 | Phase 1's owner check (J2) is waived by the owner, as phase 0's was (R29), and replaced by two agents' answers, evaluated by the controlling session (`audits/owner-check-phase-01.md`). The owner's own understanding was not checked. An exception to R7 for phase 1 only. | A10; phase 1 J2 |
| 2026-12-23 | R32 | Owner approved the phase 2 spec; phase 2 may be built. About 3,000 lines, scaled from phase 1's real size (5,501 against 2,200 planned); not split. | A13; phase 2 spec |
| 2026-12-23 | R33 | The lab executor has four behaviours: R27's Message and `rejected`, and `lab-ask` and `lab-work`, because the TCK's task that needs input asks nothing and its working task lasts 4 seconds. Everything else goes to the unchanged TCK executor. | A13; phase 2 D1 |
| 2026-12-23 | R34 | Labels `task <state>` for a bare Task and `tasks <count>` for a list; `#<n>` in a notes file for the n-th frame with a label. Amends phase 1 D5 and D6. | A13; phase 2 D2, D3 |
| 2026-12-23 | R35 | The frame schema check, built from the pinned proto, runs inside G4 and G9 and is no gate of its own. `grpcio-tools`, `googleapis-common-protos` and `protobuf`, already locked through the SDK, become direct dependencies. | A13; phase 2 D5 |
| 2026-12-27 | R36 | The owner is asked to take the owner check (J2) at every close, as before. If the owner waives it, a lesson test replaces it, with no new exception each time: one fresh agent that has read only the lessons predicts the phase's three questions in writing, names the lesson line behind each answer, and then runs them. A wrong answer, or one with no lesson line behind it, is a fault of the lesson and is fixed before the close. **This is weaker than an owner check: no person's understanding is checked, and a model may know A2A already, so its right answers prove little.** The Result then says "lesson tested, the owner's understanding not checked", never "passed". It quotes the owner's words that waive the check: a stand-in cannot waive it. Amends R7 and R8. Decided by the controlling session under A15, on the advice of two agents standing in for the owner; **not yet confirmed by the owner in person**. | A15; phase 2 J2 |
| 2026-12-27 | R37 | Phase 3 spec approved under A16: two agents standing in for the owner gave feedback, and the controlling session weighed it and decided. **The owner has not read or approved it in person.** Phase 3 may be built (A17). Phase 3 is split: 3 is streaming (lesson 03, about 1,500 lines), and 3b is push and the raw client (lesson 04, its own spec and close, no go/no-go). Amends R6: the core lab is phases 0-3b. Phase 4 ships lesson 05. Settles R23's question and amends the roadmap's row 3. | A16, A17; phase 3 spec |
| 2026-12-27 | R38 | The lab executor gets `lab-stream` and `lab-next`, and the agent's in-memory store says when a task was saved. Chunked artifacts are shown with `lab-stream`; the TCK's broken `tck-stream-artifact-chunked` is shown once, as an error inside a stream. Amends R33, settles R21's question for phase 3. | A16; phase 3 D1 |
| 2026-12-27 | R39 | `labtap.show --by-connection`: the protocol fixes no order between connections, so lessons with two at once print them one after the other, and the diagram names each. Amends phase 1 D6. | A16; phase 3 D2 |
| 2026-12-27 | R40 | The schema check passes a stream that the client left, if no event in it is unended. After a half-close by the client the label cannot tell who cut (R30), so such a stream passes too. Amends phase 2 D5 and R35. | A16; phase 3 D3 |
