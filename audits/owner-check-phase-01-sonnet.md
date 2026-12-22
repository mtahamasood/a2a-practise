# Owner check, phase 1: stand-in answers (Sonnet, high)

Date: 2026-12-23. Commit: 7c859a3.
These are an agent's answers, given at the owner's request. They are not the owner's.

## Part 1: answers and predictions, written before any lab program ran

Read so far: README, lesson 01, the walkthrough and vendor/spec. Not yet: specs/, audits/, lab code.

### Q1. Why -32009 with HTTP 200

- The request has no `A2A-Version` header. The agent must read that as 0.3. It serves only 1.0, so it must refuse.
- The client broke §3.6.1: "Clients MUST send the `A2A-Version` header with each request".
- That clause exempts 0.3 clients. This client is not one: `SendMessage` is the 1.0 name (0.3 used `message/send`).
- The agent followed §3.6.2: "Agents MUST interpret empty value as 0.3 version." and "If the version is not supported by the interface, agents MUST return a VersionNotSupportedError".
- The code is from §5.4: "`VersionNotSupportedError` | `-32009`".
- HTTP 200: JSON-RPC carries the error in `error`, in the body. The HTTP request itself was carried fine.
- The "400 Bad Request" in the §5.4 row is for HTTP+JSON. §6 shows 400 for that binding, on `POST /message:send`.
- My addition: I found no A2A clause that requires 200 for a JSON-RPC error. §9.5 sets `code`, `message` and `data`, and no HTTP status. So 200 is the SDK's choice and common practice, not a rule.
- My addition: §3.6.1 also says a client "MAY provide the `A2A-Version` as a request parameter instead of a header". §9.2 says service parameters "MUST be transmitted using standard HTTP request headers". For JSON-RPC these disagree.
- Extra prediction E1: `?A2A-Version=1.0` on the URL, with no header, gets -32009 from this agent.
- Told by the lesson: nearly all of this, including both rules and the reason for 200. Weak evidence. Only the two "my addition" points are mine.

### Q2. Agent on 9976, tap on 9977, client follows the card

- The agent gets no `--public-url`, so its card names `http://127.0.0.1:9976`.
- runs/owner.jsonl gets two frames: card request, and card reply HTTP 200. Nothing about the message.
- The client gets its completed task, straight from the agent.
- `labtap.check` exits 1: "only the card fetch was recorded; the card sends clients to http://127.0.0.1:9976, and this tap is http://127.0.0.1:9977".
- `labtap.show` prints the two frames only.
- Told by the lesson: all of it. Its first experiment is this setup with other ports. Very weak evidence.

### Q3. A trace with only the card, and a client that says it got a task

- Most likely the client did what the card said, and the card sent it around the tap.
- What the trace shows: the card's `url` differs from the address the client used to reach the tap.
- What it does not show: that a message was sent, or that a task completed. The trace cannot prove the client's claim. It only shows a way the claim can be true.
- To prove the task, ask the agent: `ListTasks`, and look for the `messageId`.
- Other causes to rule out: the tap was restarted and began a new trace; the client used a stored URL; the trace was copied too early.
- Fixes: (a) start the agent with `--public-url http://127.0.0.1:9977`; (b) let the tap start the agent with `--agent`; (c) make the client ignore the card and post to 9977; (d) have the tap rewrite the card.
- I prefer (a). It is one flag on question 2's setup, and the client still behaves like a real client. (c) stops testing the card. (d) breaks "every byte unchanged".
- Prediction: with (a), four frames (card, card reply, `SendMessage` with 1.0, completed task) and `check: ok`.
- Extra prediction E2: `check: ok` also passes a trace whose only message got -32009. It checks that traffic was recorded, not that it worked.
- Told by the lesson and README: the cause, `--agent` and `--public-url`. Weak evidence. The limit on what the trace proves is mine.

### Q4. Close phase 1?

The specs may be read only after the runs, so the real answer is in part 2.
First view, from the README alone: stand-in answers can test the lesson, but not what the owner learned.

## Part 2: what happened

Ports 9976 and 9977. Every program was stopped with SIGINT, and both ports were free afterwards. scripts/gate.sh was not run.

### Q1 and E1

- -32009 with HTTP 200, naming version '0.3': as the lesson shows.
- E1 held. `?A2A-Version=1.0` with no header got -32009. The phase 1 requirements already say this and leave it to phase 4.
- The SDK sets the 200 itself: `a2a/server/routes/jsonrpc_dispatcher.py` builds the error reply with `status_code=200`.

Improvement, minor. The lesson says "The status is 200 because JSON-RPC carries the error in the body." The answers file and the requirements say the same.
No A2A clause sets the status for a JSON-RPC error. (From my own knowledge, not checked here: JSON-RPC 2.0 says nothing about HTTP.)
Recommendation: say "This agent answers 200: the error travels in the JSON-RPC body. The A2A spec sets no HTTP status for it."
- Pro: the learner does not take a habit of this SDK for a rule. Con: one more sentence, and G9 and G8 must be run again.
- Rationale: the lab's mission is to explain each exchange against the spec.

### Q2: every part of the prediction held

```text
  1     4127.567 ms  client  card request               0 B  conn 0
  2     4138.438 ms  agent   card reply HTTP 200      516 B  conn 0
check: only the card fetch was recorded; the card sends clients to http://127.0.0.1:9976, and this tap is http://127.0.0.1:9977
exit 1
```

The client got `TASK_STATE_COMPLETED` from port 9976. The raw file also holds `start`, `open` and `end` records. `start` names the tap's `listen` address.

Improvement: this question is the lesson's first experiment with other ports, so it tests reading more than understanding.
Recommendation: from phase 2, have the owner check change something the lesson did not run. Changing it for phase 1 needs the owner, as it edits J2.
- Pro: the answer has to be worked out. Con: harder, and may not fit in 15 minutes.

### Q3: the prediction held

With `--public-url http://127.0.0.1:9977` on the agent:

```text
  1     6921.880 ms  client  card request                                       0 B  conn 0
  2     6924.621 ms  agent   card reply HTTP 200                              516 B  conn 0
  3     7094.414 ms  client  SendMessage request A2A-Version=1.0              150 B  conn 1
  4     7108.972 ms  agent   SendMessage reply task TASK_STATE_COMPLETED      634 B  conn 1
check: ok
```

The proof in the failing trace is two addresses: the card's `url` (port 9976) and the request's `Host` header or the `start` record (port 9977).

- Alternative (b), `labtap --agent`, also works. It started the agent with `--port 0 --public-url http://127.0.0.1:9977`, and `check` said ok.
- E2 held. A trace with only the card and one refused message gets `check: ok`. That matches C11: the lesson's own trace has a refused message.
- Extra run, no prediction. A card naming 9976, a message sent round the tap, and an unrelated `GET /favicon.ico` through it: `check` still failed, naming both URLs. Good.

Improvement, optional: the lesson's bypass experiment shows the fault but not the repair for two separate programs.
Recommendation: add one line naming `--public-url`. Do it after the owner check, or it gives away more of J2.
- Pro: the learner can repair a real setup. Con: more lesson text, or another block for G9 if it is run.

### Q4: keep phase 1 open and wait for the owner

Read after the runs: validation.md, mission.md R7 and R29.

- R29 waived the owner check for phase 0 only: "later owner checks stay the owner's".
- R7 says every phase closes complete. So "close now, check later" is not open either.
- A stand-in cannot show what the owner understands. Here it shows even less: the lesson and README already give most answers.
- At 7c859a3 other close items are missing too. The Result holds only `Status: open`: no seen-to-fail lines, M1, M2 or CI run. The learner walk file that J1 names is not committed. R30 waits for the owner's confirmation. (This is about that commit only, not about later work.)

Recommendation: finish everything else, then ask the owner for J2. Use these answers only as one more test of the lesson.
The owner should answer before reading this file, which is bound for a public repo. Better: commit it after J2.
- Pro: keeps R7, R29 and the point of the lab. Con: the phase and tag `lesson-01` wait on about 15 minutes of the owner's time.
- Other choice: the owner waives J2 again. That needs a new register row in the owner's words, saying their understanding was not checked. I advise against: two waivers make it the habit.
- Rationale: the mission names the owner as the first learner.

### Faults hit

No fault found in the tools on the paths I ran. One wording point in the lesson (Q1).
`labtap.answers` on my `--agent` trace exits 1 for `predict-url`, only because I used port 9977 and it expects 9998. That is correct.
A note for phase 4: the frame label reads only the header. A request with `?A2A-Version=1.0` shows as "no A2A-Version".
That is right for this agent, but would mislead for an agent that accepts the parameter.
Reproduction: start `labtap --port 9977 --agent --trace runs/q.jsonl`, fetch the card, POST step 3's body to `/?A2A-Version=1.0` with no version header, stop, run `labtap.show`.
