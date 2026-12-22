# Phase 1 review, part 3: the lesson texts

- Reviewer: independent adversarial reviewer (Claude Opus 5.6); did not write these texts
- Date: 2026-12-23
- Commit: c1e37db, branch `phase-01-spec`
- Scope: `docs/lessons/01-first-message.md` and its answers, `docs/walkthrough/01-first-message.md`,
  the two tests added in c1e37db, and commit 1e32d82 (README, `gate.sh`, roadmap, tech-stack)
- Contract: phase 1 `requirements.md` D8-D12 and build step 6; `validation.md` C12, C13, J, E;
  `mission.md` R18, R21, R24-R28

## What I ran

- All 14 `run` blocks of the lesson, extracted with the repo's own parser, with ports moved to
  9981-9983 and traces in a scratch folder. Every block matched its expected output.
- `labtap.show --full --notes` on that trace.
- `python -m tools.citations --list`, and each quoted line read in its source.
- Probes: the lesson parser on edited copies of the lesson; the answers block's match against a wrong
  output; a tap restart between steps 2 and 3; a new terminal outside the repo root; the agent with
  `?A2A-Version=1.0`, with 0.3's `message/send`, and with a repeated `messageId`.
- Not run: `scripts/gate.sh` and `python -m tools.lessons`, as told.

## Counts

Blocker 0, major 0, minor 11. No normative protocol sentence was found to be false. L1-L3 are claims
that go further than their source, or have none.

## Findings

### L1 (minor) `docs/lessons/01-first-message.md:116` - the reason for HTTP 200 has no source, and the spec's error table shows 400

Claim: "The status is 200 because JSON-RPC carries the error in the body, not in the HTTP status."
The outcome is right (200, reproduced), and D8 settles the sentence. But it is the only protocol
explanation in step 2 without a citation, and I found no sentence in `docs/specification.md` that
gives an HTTP status for a JSON-RPC error. Section 5.4, where a learner looks up -32009, has:

    | `VersionNotSupportedError` | `-32009` | `FAILED_PRECONDITION` | `400 Bad Request` |

The last column belongs to the HTTP+JSON binding. A learner who predicted 400 from this table is told
nothing about it. `predict-status` asks exactly this.

Proposed text:

> The status is 200 because JSON-RPC carries the error in the body, not in the HTTP status. The
> specification's table gives this error a code for each way A2A can travel:
> `spec:docs/specification.md` "| `VersionNotSupportedError` | `-32009` |". The `400 Bad Request` in
> the same row is for the HTTP+JSON way, which this agent does not offer.

This fragment resolves exactly once (checked with `tools.citations` on a copy). It also closes L2 for
the lesson. Test: G8.

### L2 (minor) `docs/walkthrough/01-first-message.md:25`, `docs/lessons/01-first-message.md:309` - the two error codes are named without a citation

"-32009 is `VersionNotSupportedError`" and "-32006, `InvalidAgentResponseError`" are both true
(section 5.4). No citation attached to either holds the code: the two under the -32009 note support
the version rules only. D10 asks for the clause that explains the frame.

Proposed: add under the -32009 note

> `spec:docs/specification.md` "| `VersionNotSupportedError` | `-32009` |"

and after "`InvalidAgentResponseError`" in the lesson

> (`spec:docs/specification.md` "| `InvalidAgentResponseError` | `-32006` |")

Both resolve exactly once. The lesson's expected `--notes` output (lines 164-167) needs the same new
line. Test: G8, G9.

### L3 (minor) `docs/walkthrough/01-first-message.md:8` - "Its path is fixed, so a client only needs to know the server's address" is stronger than the clause cited

Section 8.2 says clients "can find Agent Cards through" three mechanisms: the well-known URI,
registries, and "Direct Configuration: Pre-configured Agent Card URLs or content". The path is fixed
for the first one only. A learner would conclude that every card is at this path.

Proposed text:

> The client asks for the Agent Card, a JSON file that describes the agent.
> This is the well-known path: a client that knows the server's address can look for the card here.

Change line 153 of the lesson to match. Test: G9 for the match; the wording is a reader's check.

### L4 (minor) `docs/lessons/01-first-message.md:114` - what 0.3 calls the method is not cited

"it says `SendMessage`, where 0.3 says `message/send`" carries the argument that the 0.3 exemption
does not apply, so that the client is at fault. It is true, but the string `message/send` is not in
`docs/specification.md`, so a learner who looks there finds nothing. It is in the pinned
`docs/whats-new-v1.md`, line 52.

Proposed text:

> But this request is a 1.0 one: it says `SendMessage`, where 0.3 says `message/send`
> (`spec:docs/whats-new-v1.md` "Operation named `message/send`").

It resolves exactly once. Test: G8.

### L5 (minor) `docs/lessons/01-first-message.md:13-18` - Predict uses three terms that are explained later or never

"Card" is explained at line 41 and `SendMessage` at line 88. `A2A-Version` is never explained in the
lesson: line 118 only says "say which version you speak". `predict-url` asks for a URL before the
reader has met the tap (line 24) or any port, so there is nothing to predict from. D10 fixes the
questions, and D8's five-line limit covers the text before Predict, not Predict itself.

Proposed: replace line 13 with

> Four things to know first. The agent's *card* is a JSON file in which it describes itself.
> `SendMessage` is the method that gives an agent a message. `A2A-Version` is an HTTP header in which
> a client names the protocol version it speaks. A recorder, the *tap*, will listen on
> `http://127.0.0.1:9998` and pass everything on to the agent, which has a port of its own.
> Write your answers down before you run anything.

Test: the learner walk (J1).

### L6 (minor) `docs/lessons/01-first-message.md:22`, `:230-231` - the lesson needs four terminals, and the new ones are not sent to the repo root

Line 22 says "two terminals, both at the repo root". The first experiment starts two more programs
that stay up, each in "its own terminal", while the first tap still runs. Nothing says those
terminals must be at the repo root. Reproduced: the experiment's first command, from another folder,
gives `.venv/bin/python: No such file or directory`, exit 127.

Proposed for line 22:

> You need the clone set up with `scripts/bootstrap.sh`, and two terminals at the repo root. The first
> experiment needs two more.

Proposed for lines 230-231:

> Start an agent that does not know about any tap, and a second tap in front of it. Both stay
> running, so open two more terminals at the repo root, one for each. Type the `curl` commands in the
> second terminal.

Test: the learner walk (J1).

### L7 (minor) `docs/lessons/01-first-message.md:26` - nothing warns that restarting the tap erases the trace

An existing trace is removed at start (D3). Reproduced: tap started, step 2 sent, tap stopped and
started again, step 3 sent. `labtap.answers` then printed "not found: no frame has the label
SendMessage reply error -32009" for four of the six questions and exited 1. The lesson says only
that exit 1 means "your trace shows something else". A learner who takes a break has no hint.

Proposed, after "Run it in the first terminal and leave it running.":

> If you stop it and start it again, it begins a new trace: go back to step 1.

Test: the learner walk (J1).

### L8 (minor) `docs/lessons/01-first-message.md:141-142`, `:351-366` - the answers block is looser than what varies, and the meaning given to `…` is untrue there

Lines 141-142 say "In this lesson `…` stands for what differs between runs." In the last block it
hides the answers, which are the same on every run. That sentence also comes after `…` was first
used, at line 130.

Five of the six entries end in a bare `…` line, which stands for any number of lines. Reproduced: an
output with no `answer:` and no `in your trace:` line for those five questions still matches. The
exit status and the unit tests limit the damage, so this is not more than minor.

Proposed: use the form of the last entry for all six,

    predict-url: …
        answer: …
        in your trace: …

and before the block: "Here `…` hides the answers, so that you can try first." This form matched the
real output and rejected the wrong one. Move the sentence of lines 141-142 to step 3, before line
128, as "In expected output, `…` stands for what differs between runs." Test: G9.

### L9 (minor) `docs/lessons/01-first-message.md:5` - the Goal promises "every byte", but no command in the lesson shows one

The Goal says "then read every byte that crossed the wire". The three `run` blocks show one line per
frame, notes, a diagram and `check: ok`. The headers and bodies appear only with `--full`, which line
179 mentions without a command, so a learner who follows the blocks never sees the recorded
`A2A-Version` header. `--full` also indents the JSON, so it does not show the bytes as sent. D8 fixes
the three blocks, so the Goal and line 179 are what can change.

Proposed for line 5:

> Send three requests to an A2A agent with `curl`, then read, frame by frame, what crossed the wire.

"Frame" is explained at line 139; "message by message" avoids the term. Proposed for line 179:

> Run the same command once more with `--full` before `--notes`. It adds each frame's headers and
> body. Find the `A2A-Version` header in frame 5; frame 3 has none.

Test: the learner walk (J1).

### L10 (minor) `README.md:45-46` - "The lesson starts the tap and the agent for you" is false, and bootstrap points past the lesson

The learner types the command that starts the tap. It is the tap, with `--agent`, that starts the
agent, and in the first experiment the learner starts an agent by hand. Also, `scripts/bootstrap.sh`
still ends with `next, see "Start the reference agent" in README.md`, which is now the section after
"Take the first lesson".

Proposed for the README:

> The lesson gives you one command that starts the tap, and the tap starts the agent.

Proposed last line of `scripts/bootstrap.sh`:

> echo 'bootstrap: done; next, see "Take the first lesson" in README.md'

`tests/test_bootstrap.py:133` compares that line, so it changes with it. Test: the learner walk (J1).

### L11 (minor) `tests/test_lessons.py:82-87` - the C12 test does not notice that the lesson's own `labtap.check` block is gone

The test looks for `labtap.check ` in any `run` block. The bypass experiment has one too, on another
trace. Reproduced with the test's own condition: with the whole "check: ok" block (lines 202-210)
removed from a copy, all four commands are still found. D8 requires that block on
`runs/lesson-01.jsonl`. G9 would not notice either, because a removed block is not run.

Proposed:

    for command in (
        "show --notes docs/walkthrough/01-first-message.md runs/lesson-01.jsonl",
        "show --mermaid runs/lesson-01.jsonl",
        "check runs/lesson-01.jsonl",
        "answers docs/lessons/01-first-message.answers.json runs/lesson-01.jsonl",
    ):
        wanted = f"labtap.{command}\n"

Seen-to-fail: remove lines 202-210.

## What held

- Step 2's account: the agent is right, and the client broke 3.6.1. Both rules of 3.6.2 (spec lines
  737, 739) and the 0.3 exemption (line 712) say what the lesson says. Nothing calls -32009 a defect.
- 3.6.1 also allows a request parameter in place of the header. The lesson leaves it out, which is
  not an error: 9.2 requires headers for JSON-RPC, and the requirements move it to phase 4. The agent
  still answers -32009 to `/?A2A-Version=1.0` (run).
- "This agent offers only 1.0": the card says so, 0.3 support is off by default in the SDK and the
  launcher does not turn it on, and 0.3's `message/send` gets -32601 (run).
- All 20 citations resolve, and each supports its sentence, apart from L3. L1, L2 and L4 are missing
  citations.
- The Message reply: -32006, the Task sent before the Message (`sut_agent.py`, lines 71-72 and
  112-114), the SDK's refusal, and the task left as `TASK_STATE_FAILED` are all as written. The lesson
  shows no Message that no agent sent. R18 and R27 are kept.
- `ListTasks` order: the SDK sorts by last update, newest first, so the expected order is fixed.
- D8: the seven sections are in order; Goal is five lines; three blocks read the trace; both
  experiments are there; the lesson ends by saying to stop the tap before the gate.
- D10: one note for each of the six recorded labels, none unused, each with a citation. The answers'
  ids, questions, pointers and values are those D10 names, and all are correct.
- No Predict answer is given before its question. The two check questions repeat facts stated in
  step 2; D10 chose them.
- Expected blocks other than L8: only ids, times, `ms` and the size of frame 6 are `…`. The sizes
  516, 158 and 273 are fixed. A frame 6 label with extra words is rejected.
- `test_repository_passes` runs the real G8 check on the repository and needs a walkthrough citation.
- `gate.sh`: G8 and G9 are in the list, the titles and the runner.
- README ports, the replaced trace and the gate descriptions are true. Roadmap phase 2's exit matches
  R27, and the roadmap's terms and tech-stack's G8, G9 and citation law match R28. No live `G1-G7`
  or re-anchor promise is left in the README or `specs/*.md`.

## Not covered

- The code of the tap, viewer, answers tool and gate tools (the other two reviewers).
- How GitHub draws the diagram (J3), and a walk by a fresh learner (J1).
- G9 on ports 9996-9998 and the full gate (the controller).
- `curl` versions other than 8.5.0, and a system other than Linux.

## Outcome

Added by the controlling session, 2026-12-23. All 11 findings fixed in `4b8b309`, with the texts
proposed above.
