# Newcomer walk: lesson 01

- Date: 2026-12-23
- Commit walked: 4b8b309 (branch phase-01-spec, fresh clone with submodules)
- Persona: knows JSON, HTTP, curl and a Linux terminal and can read Python; knows nothing about A2A or JSON-RPC; new to the repo
- Path: README Setup, "Take the first lesson", all of lesson 01 (walkthrough, both experiments, Check yourself), README "Run the gates"
- Reached the end: yes. Every command ran as written, every expected output matched, and the gate ended with `gate: all passed`.
- Stalls that stopped progress: none.

Deviations from the pages: the clone added `-b phase-01-spec` (the lesson is not merged yet); long-running commands ran as background processes and were stopped with SIGINT; the gate ran under a shared-machine lock with a timeout.

## Findings (most important first)

| ID | Kind | Location | What happened | Suggested fix |
|----|------|----------|---------------|---------------|
| F1 | missing | Lesson 01, "Step 2" onward, "Read the source", and the walkthrough | Citations read `spec:docs/specification.md`, `sdk:utils/version_validator.py`, `tck:sut/...`, `lab:labagent/__main__.py`. No page on the path says what the prefixes mean or where to open the files. `spec:` and `tck:` can be guessed from the README's mention of `vendor/`, and `lab:` seems to be the repo root. `sdk:` cannot be guessed: I had to run `find` and found it under `.venv/lib/python3.12/site-packages/a2a/`. | Add a short legend before the first citation: `spec:` = `vendor/spec/`, `tck:` = `vendor/tck/`, `sdk:` = the installed `a2a` package under `.venv/.../site-packages/`, `lab:` = the repo root. |
| F2 | unclear | Lesson 01, "The other kind of reply" | The call makes the experiment agent's terminal (port 9996) print `ERROR:a2a.server.agent_execution.active_task:Consumer[...]: Failed`, a multi-line Python traceback ending `InvalidAgentResponseError: Received Message object in task mode...`, then `WARNING:...Dispatcher task was cancelled or finished. Events may be lost.` The page explains the -32006 reply but does not mention this output, so it looks like the lab crashed. | Add one sentence: the agent's terminal prints a traceback and a warning here; this is expected and the agent keeps running. |
| F3 | unclear | Lesson 01, "The card bypasses the tap" (and README "Start the reference agent", same command form) | The expected output is only `ready http://127.0.0.1:9996`. The terminal first shows three `INFO:uvicorn.error:` lines, then `ready`, then one access line per request. Harmless, but it differs from what the page shows. The README section was not run; its wording "prints `ready ...` on stdout" may already allow for this. | Say that log lines also appear, or quieten them. |
| F4 | unclear | Lesson 01, "The other kind of reply" and "Step 2" | "The SDK refuses that": no page on the path says what "the SDK" is or that the test agent is built on it. A reader may connect it with `a2a-sdk` in the bootstrap output, but has to notice that line. | At first use: "the A2A Python SDK (`a2a-sdk`), the library this agent is built on". |

Nothing was found to be wrong: no instruction failed and no stated output or explanation disagreed with what I saw.

## Predict and Check yourself

| Question | My answer (before running) | Real answer | Result |
|----------|----------------------------|-------------|--------|
| predict-url | `http://127.0.0.1:9998` (the tap) | `http://127.0.0.1:9998` | right |
| predict-step-2 | fails | fails, version not supported | right, but contaminated: my task brief mentioned -32009 |
| predict-status | 400 | 200 (JSON-RPC carries the error in the body) | wrong |
| predict-step-3 | a `result`, probably a completed task | a Task already completed | right |
| check-code | -32009 | -32009, VersionNotSupportedError | right |
| check-version | 0.3 | 0.3 | right |

Score: 5 of 6. The answers tool agreed with my own trace on all six and exited 0.

Why step 2 got -32009, in my words: the request had no `A2A-Version` header. The agent must read a missing header as version 0.3, and it offers only 1.0, so it has to answer with VersionNotSupportedError. The client broke the rule: a 1.0 client must send the header with each request. Only 0.3 clients are exempt, and this was not one, since it used the 1.0 method name `SendMessage` (0.3 says `message/send`). The agent did what it should. The pages alone were enough for this: "Step 2" states both rules, who made the mistake and why the status is 200.

Note, not counted as a finding: both Check yourself questions are answered in the text of "Step 2" and in the frame notes just above them, so they test recall. Neither asks which side broke which rule.

## Time and effort per section

These are an automated agent's wall-clock times, not an estimate for a human reader. uv already had the packages cached, so bootstrap was much faster than a first install would be.

| Section | Wall time | Effort |
|---------|-----------|--------|
| Clone | 23 s | none |
| Setup (`bootstrap.sh`) | under 10 s | none; it says what to do next |
| Lesson: Goal, Predict, Run steps 1-3 | about 25 s | low; all three matched |
| Lesson: Read the trace, walkthrough, Read the source | about 15 s | low, except locating the cited files (F1) |
| Lesson: both experiments | 20 s | low; the traceback needed a second look (F2) |
| Lesson: Check yourself and stopping the tap | about 10 s | none |
| README: Run the gates, then `--list` | gate 128 s including any lock wait | none |
| Total, clone to last check | about 4 min | |

## What worked well

- Every `curl` block could be pasted as written, and the expected outputs matched, including body sizes, the frame table, the sequence diagram, both check results and the `ListTasks` lines.
- The lesson defines its terms where it first needs them (JSON-RPC request, agent card, tap, trace, frame, task, Message).
- Step 2 explains a deliberate failure fully: the rules, who broke which, and why HTTP says 200.
- `--full --notes` puts the raw headers and bodies next to the explanation, so the missing header in frame 3 is easy to see.
- The first experiment shows a trace that looks fine but is incomplete, and the check says exactly why.
- The warnings before the gate (stop the tap, ports, the trace gets replaced) were accurate: the gate replaced `runs/lesson-01.jsonl`.
- The README's gate claims matched: `gate: all passed`, 76 passed, overall 65.7% ("near 66%"), many skips and a manual-check list; `--list` showed the checks without running them.
- Afterwards the clone's `git status` was clean and nothing was left listening on ports 9996-9999.

## Outcome

Added by the controlling session, 2026-12-23. All four findings fixed in `3641b7a`. The brief given
to the learner named `-32009`, which the page does not say before Predict. So the right answer to
`predict-step-2` is no evidence that the page prepares a learner for it. The walk ran on `4b8b309`;
the texts changed after it only by these four fixes.
