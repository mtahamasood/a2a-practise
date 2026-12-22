# Owner check, phase 1: stand-in answers (Opus, xhigh)

- Date: 2026-12-23
- Commit: `7c859a3`, a fresh clone of `phase-01-spec`
- These are an agent's answers, given at the owner's request. They are not the owner's.

How to read this: every "Before the runs" part was written first and not edited afterwards.
Before writing I had read the README, lesson 01, its walkthrough and parts of `vendor/spec`.
I had run only `scripts/bootstrap.sh` and the `--help` of the tap and the agent.

## Question 1: explain

### Before the runs

**What happens.** The agent reads the version before it does any work. There is no header, so it
takes the version to be 0.3. Its one interface is 1.0. So it refuses, and never looks at the message.

**Who broke a rule.** The client. Spec §3.6.1: "Clients MUST send the `A2A-Version` header with
each request". The exemption, "except for 0.3 Clients", does not cover this client. Its method is
`SendMessage`, a 1.0 name; 0.3 says `message/send` (`docs/whats-new-v1.md`).

**Who followed the spec.** The agent, twice, both in §3.6.2:

- "Agents MUST interpret empty value as 0.3 version."
- "If the version is not supported by the interface, agents MUST return a `VersionNotSupportedError`".

The clause says "empty value", not "missing header". The step from missing to empty is a reading.
§3.6.1 supports it: "0.3 will be assumed for empty header".

**Why -32009.** §5.4 maps the error once per binding: JSON-RPC `-32009`, gRPC
`FAILED_PRECONDITION`, HTTP `400 Bad Request`.

**Why 200 and not 400.** The `400` belongs to the HTTP+JSON binding. Compare the two bindings:

- JSON-RPC, §9.5: "**Error Code**: Mapped to `error.code` (numeric JSON-RPC error code)".
- HTTP+JSON, §11.6: "**Error Code**: Mapped to the HTTP status code and the `error.code` field".

Only the second one names the HTTP status. In JSON-RPC, HTTP is the carrier: 200 says "your call
was delivered and here is its reply", and the reply says the call failed.
But I find no clause that *requires* 200 for a JSON-RPC error. So 200 is a convention that fits the
spec, not a rule of it. The agent would break no clause I can find if it sent another status.

**What the lesson had already told me.** Nearly all of it: both agent rules, the client rule, the
exemption, `message/send`, and that 400 is for HTTP+JSON. That is weak evidence of understanding.
My own additions: the §9.5 and §11.6 contrast, "empty" against "missing", and that no clause
requires 200.

**Predictions to test the explanation** (not in the lesson):

- P1a. `A2A-Version: 0.3` sent openly gives the same -32009 and the same text as no header.
- P1b. An empty header (`A2A-Version;` in curl) gives the same again.
- P1c. A true 0.3 call, `message/send` with no header, also gets -32009, not "method not found".
- P1d. `A2A-Version: 1.0.1` is a guess: §3.6 says patch numbers "MUST not be considered", so it
  should succeed.
- P1e. `?A2A-Version=1.0` in the URL with no header: §3.6.1 allows a request parameter, §9.2 says
  JSON-RPC MUST use headers. I guess the agent ignores it and answers -32009.

### After the runs
- P1a, P1b, P1e held: each got the same -32009 and "A2A version '0.3' is not supported".
- **P1c was wrong.** `message/send` with no header got `-32601 Method not found`. So "before it does
  any work" is wrong too. The SDK looks up the method first, then reads the params, then checks the
  version (`server/routes/jsonrpc_dispatcher.py`). `SendMessage` gets -32009 because 1.0 knows it.
- P1d held, but proves less than I thought. The SDK compares only the major number: `1.7` and `1` also get a
  completed task; `2.0`, `0.9` and `abc` get -32009.

**Recommendation.** In step 2, cite §9.5 and §11.6 for the 200, and say that no clause sets it.
*Pro:* the reason gets a source; both quotes occur once in the file. *Con:* two more citations in a
dense paragraph. *Rationale:* the reason is right, but a learner cannot check it as written.

## Question 2: change one thing and predict

### Before the runs

**Which frames.** Two: `card request`, then `card reply HTTP 200`, both on conn 0. No
`SendMessage` frame of any kind. The reply body is 516 B, as in the lesson, because port 9986 has
as many digits as 9998.

**Does the client get its task?** Yes: HTTP 200 and `TASK_STATE_COMPLETED`. The agent works. The
client talks to it directly, on 9986.

**What `labtap.check` says.** Exit status 1 and:
`check: only the card fetch was recorded; the card sends clients to http://127.0.0.1:9986, and this tap is http://127.0.0.1:9987`

**Why.** The agent was not told about the tap, so its card names its own port. §8.3.2 tells clients
to "Use the correct URL for the selected transport". A correct client leaves the tap after the card.

**What the lesson had already told me.** All of this. It is the lesson's first experiment with other
ports. Beyond the lesson I predict only these:

- P2a. `labtap.show` prints two frames and no warning that anything is missing.
- P2b. `labtap.show --notes` prints the walkthrough's note, "Here the `url` is the tap's, not the
  agent's". For this trace that note is false.

### After the runs
All of it held: two frames on conn 0, 0 B and 516 B; the client got HTTP 200 and
`TASK_STATE_COMPLETED`; the check printed the predicted line, exit status 1. P2a and P2b held.

**Recommendation.** Reword the walkthrough's note on the card reply: "In the lesson's trace the `url`
is the tap's. If it names the agent, the rest goes round the tap." *Pro:* true for every trace, and
it points at the fault. *Con:* the lesson's expected output must change too, or G9 fails.
*Rationale:* the note is wrong in the case where a learner most needs it.

## Question 3: debug one fault

### Before the runs

**What happened.** The client did what the card told it. The card named the agent's own address, so
the message and its reply went straight to the agent. Client and trace can both be right.

**What in the trace proves it.** Frame 2, the card's body: `supportedInterfaces[0].url` is not the
address the tap listened on. Compare it with the tap's address, for example the `Host` header of
frame 1.

**What the trace does not prove.** It shows where a correct client *would* go. It cannot show that
a message was sent, or that a task completed. For that, ask the agent: `ListTasks`, or its log.
And if the card's `url` *is* the tap's, this explanation is wrong. Then the client sent nothing,
used another address, or this trace is from another run.

**What I would change.** Tell the agent which address to put on its card:
`python -m labagent --port 9986 --public-url http://127.0.0.1:9987`. The tap command stays the same.

| Alternative | For | Against |
|---|---|---|
| `labagent --public-url <tap>` (my choice) | One flag; tap still changes no byte | Two values must agree; clients fail if the tap is down |
| `labtap --agent` | Cannot be set wrongly; one command | Works only for the lab's own agent |
| Client ignores the card, posts to the tap | No change to the agent | Client breaks §8.3.2; does not test the real path |
| Tap rewrites the card | Works for any agent | Trace is no longer what was sent; breaks a signed card (§8.4) |
| Packet capture on both ports | Sees everything | Needs root; no use with TLS |

**Prediction.** Four frames: card request, card reply, `SendMessage request A2A-Version=1.0`,
`SendMessage reply task TASK_STATE_COMPLETED`. `labtap.check` prints `check: ok`, exit status 0.

**What the lesson had already told me.** The cause, and the `--agent` fix. The README names
`--public-url`, but not for this use. My own: what the trace does not prove, and the table.

**Predictions to test the checker** (not in the lesson):

- P3a. Card names the tap, but no message is sent: still not `ok`, with a different sentence.
- P3b. Card names `http://localhost:9987` and the client follows it: four frames and `check: ok`.

### After the runs
The prediction held: four frames, `check: ok`, exit status 0. `labtap --agent` gave the same.
I had missed the best proof. Line 1 of question 2's trace holds `listen` (9987) and `to` (9986). The
card's `url` equals `to`, so it names the agent behind the tap.

- **P3a was wrong.** It fails as predicted, but with the same sentence: "the card sends clients to
  http://127.0.0.1:9987, and this tap is http://127.0.0.1:9987".
- P3b held. If the client ignores a card that names the agent and posts to the tap, there are four
  frames, but the check rightly fails: the next client would go round.
- `check: ok` does not prove that everything was recorded. I sent a second message straight to 9986:
  the trace had one message, `ListTasks` had two tasks, and the check said `ok`.

**Recommendation.** When the card names the tap, let the check say so: "the card names this tap, but
nothing else came through it". Add one lesson sentence on what `ok` does not prove. *Pro:* two different
faults get two different lines. *Con:* D7 fixes the wording, so the spec changes too. *Rationale:*
now the reader must compare two equal URLs to learn that the card is not to blame.

## Question 4: judge

### Before the runs

I may not read `specs/` yet, so this is only a first view. Stand-ins can show that the lesson can be
answered from the lesson. They cannot show that the owner understood it.

### After reading the specs
**Wait for the owner, and finish everything else meanwhile.** Do not close on these answers.

- R29 waived phase 0's check "for phase 0 only: later owner checks stay the owner's". R7 says never
  to defer a close obligation. Asking for stand-ins is not yet a waiver; that needs a new row.
- These answers are weak evidence. The lesson itself answers all three J2 questions. Right answers
  from agents show that the lesson is complete, not that a person understood it.
- The owner is needed anyway: R30 is "not yet confirmed by the owner".
- J2 is not the only open item. At this commit the Result holds only `Status: open`: no seen-to-fail
  lines, no phase 1 code review or learner walk in `audits/`, no CI run of `main`.

**Change the inputs,** so that the lesson does not give the answers. I got 1 and part of 2 wrong.

1. `message/send` with no version header: which error, and why not -32009?
2. The card names the tap and no message is sent: what does the check say, and who is at fault?
3. The check says `ok`, but the client says a second message is missing. How do you find out?

*Pros:* R7 and R29 stay true; the check measures understanding; it takes about 15 minutes.
*Cons:* phase 2's code waits. Its spec can be drafted now, as phase 1's was before phase 0 closed.
*If the owner waives again:* add a row for phase 1 only, write "waived, not passed" in the Result, and
say what replaces the rule, because two waivers in a row mean that it is not being kept.
*Confidence:* high. If I am wrong, the cost is a short wait.

## Faults found, with how to see them
| # | Where | What | Reproduce |
|---|---|---|---|
| F1 | Walkthrough, minor | The note says the `url` is the tap's when it is the agent's | Question 2, then `labtap.show --notes docs/walkthrough/01-first-message.md runs/owner.jsonl` |
| F2 | `labtap.check`, minor | Reads as if the card were to blame, though both URLs are equal | Question 3's fix, fetch only the card, then `labtap.check` |
| F3 | SDK 1.4.1, for phases 4 and 7 | A 0.3 call gets -32601; §3.6.2 says agents MUST return `VersionNotSupportedError` | `curl` to the agent, `-d` `{"jsonrpc":"2.0","id":1,"method":"message/send","params":{}}`, no version header |
| F4 | SDK 1.4.1, already in `audits/spec-review-phase-01.md` | `A2A-Version: 1.7` is accepted; §3.6.2 matches `Major.Minor` | Step 3 with `1.7` |

The tap and the agent exited 0 on SIGTERM and left no process. I did not run the whole lesson.
