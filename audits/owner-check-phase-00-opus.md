# Owner check, phase 0: stand-in answers (Opus, xhigh)

- Date: 2026-12-22
- Commit: `fa9c364` (`phase-00-setup`), in a fresh clone. The phase 1 spec was read at `8741f1e`.
- These are an AI agent's answers, given at the owner's request. They are not the owner's answers.

**How the predictions were made.** I read the README, `labagent/`, the executor and the phase 0 specs,
then wrote my predictions before running anything. R18 and phase 0 D2 already name the `-32006`
error, so I read that number and did not work it out. I did not run the full gate. Task IDs and
timestamps are trimmed below.

## Q1. Three prefixes, and why the card URL matters

**Answer**

| `messageId` prefix | What `SendMessage` returns (HTTP 200 each time) |
| --- | --- |
| `tck-complete-task` | `result.task`, `TASK_STATE_COMPLETED`, with the agent message "Hello from TCK" in its status |
| `tck-input-required` | `result.task`, `TASK_STATE_INPUT_REQUIRED`, no agent message; the task stays open |
| `tck-message-response` | no `result`; JSON-RPC `error` `-32006`, `INVALID_AGENT_RESPONSE` |

The URL in the card is where a client sends its messages. A tap sees them only if the card names the
tap. Otherwise it records only the card fetch, while the client still succeeds.

**Ran**

```text
$ .venv/bin/python -m labagent --port 0
$ curl -s <url>/ -H 'Content-Type: application/json' -H 'A2A-Version: 1.0' -d '{"jsonrpc":"2.0",
  "id":1,"method":"SendMessage","params":{"message":{"messageId":"tck-complete-task-1",
  "role":"ROLE_USER","parts":[{"text":"hi"}]}}}'          # then the other two prefixes
{"result":{"task":{…"status":{"state":"TASK_STATE_COMPLETED","message":{…"Hello from TCK"…
{"result":{"task":{…"status":{"state":"TASK_STATE_INPUT_REQUIRED","timestamp":…
{"error":{"code":-32006,"message":"Received Message object in task mode. Use TaskStatusUpdateEvent
  or TaskArtifactUpdateEvent instead.","data":[{…"reason":"INVALID_AGENT_RESPONSE"…
```

- `ListTasks` afterwards showed three tasks. The one from `tck-message-response` was
  `TASK_STATE_FAILED`.
- A second message with the input-required task's `taskId` completed that task. A third got `-32004`,
  "is in terminal state".
- I put a small throwaway TCP relay in front of the agent as a stand-in tap, and gave its URL to the
  SDK client:

| Card URL | The relay saw | The agent saw |
| --- | --- | --- |
| default (the agent) | `GET` card | `GET` card, `POST /` |
| `--public-url` = the relay | `GET` card, `POST /` | `GET` card, `POST /` |

**Rationale**
- For a new task, `sut_agent.py` first enqueues a Task (`if context.current_task is None:`), then looks
  at the prefix.
- `tck-complete-task` and `tck-input-required` then send a status update, which is allowed after a Task.
- `SendMessage` waits by default for a final or an interrupted state, and input-required is an
  interrupted one (`vendor/spec/docs/specification.md`, "Blocking").
- `tck-message-response` sends a bare Message after the Task. The SDK refuses the mix
  (`a2a/server/agent_execution/active_task.py`, `_handle_message_event`), and `_write_failed_status`
  marks the task as failed. A Message reply is legal in A2A; sending it after a Task is what breaks.
- Clients "**MUST**" select an interface from the card and "Use the correct URL for the selected
  transport" (specification §8.3.2).

**Prediction:** right on all three replies. **Wrong** on the leftover task: I expected it to stay
`SUBMITTED`, and it is `FAILED`.

**Options for the tap**
- *The card names the tap* (`--public-url`, the lab's choice). For: bytes stay unchanged. Against: a
  wrong URL fails silently.
- *Rewrite the card in flight.* For: works with any agent. Against: the tap then changes bytes.

**Recommendation:** keep the design. Phase 1's trace check (D7) covers exactly the silent failure
above. Add one sentence to lesson 01's `tck-message-response` experiment: the call returns an error,
but it leaves a failed task that the error does not identify. Phase 2 can show it with `ListTasks`.

**Confidence:** high. The replies and the relay were run; the reasons come from reading the source.

## Q2. The card says `http://127.0.0.1:9/`

**Answer.** The agent starts normally on its real port. A client that follows the card gets
"connection refused": no HTTP status and no JSON-RPC error, because no server was reached. A client that
ignores the card and posts to the bound address gets a completed task.

**Ran**

```text
$ .venv/bin/python -m labagent --port 0 --public-url http://127.0.0.1:9/
ready http://127.0.0.1:36669
card:            "url":"http://127.0.0.1:9/"
curl, card URL:  curl: (7) Failed to connect to 127.0.0.1 port 9        (exit 7)
SDK, card URL:   A2AClientError: Network communication error: All connection attempts failed
agent log:       two GETs of the card, no POST
curl, bound URL: HTTP 200, TASK_STATE_COMPLETED
```

**Rationale.** In `labagent/__main__.py`, `url = args.public_url or …` goes only into
`build_card(url)`. The socket is bound from `--port`, and the ready line prints the bound port. Nothing
compares a request with the card.

**Prediction:** right on every point.

**Options**
- *Accept any URL* (today). For: phase 1 needs a URL the agent does not own, and the wrong-URL
  experiment needs a bad one. Against: a typo shows up only in the client.
- *Check the URL at startup.* For: catches typos. Against: the tap may not be listening yet, and the
  experiment would become impossible.

**Recommendation:** no change to the launcher. When a client cannot connect but the agent is up,
compare the card's URL with the ready line first.

**Confidence:** high for `curl` and the Python SDK; other clients are inferred.

## Q3. `git -C vendor/spec checkout HEAD~1`

**Answer.** Bootstrap stops at once with one line on stderr, nothing on stdout, and exit code 1:

```text
bootstrap: vendor/spec is at cd87b9341bc0, pinned at 3303592588e3; run: git submodule update --init
```

It changes nothing. `vendor/spec` stays at the wrong commit, and the timestamps I compared (`pyvenv.cfg`
in both environments, the pre-push hook, `uv.lock`) were the same before and after. The fix is the command it
prints; then run bootstrap again.

**Rationale.** `scripts/bootstrap.sh` compares `git -C "$path" rev-parse HEAD` with
`git rev-parse HEAD:$path` before its first `uv` command, and its help says "It checks out nothing
itself."

**Fixes compared (all run)**

| Fix | Result | For and against |
| --- | --- | --- |
| `git submodule update --init` | fixed | Covers both submodules at once; also the script's hint for a missing one (not run). Follows the *index*, not `HEAD`. |
| `git -C vendor/spec checkout <pin>` or `v1.0.1` | fixed | Works, but you must supply the right commit. |
| `git checkout --recurse-submodules -- vendor/spec` | fixed | Easy to get wrong: see the next row. |
| `git checkout -- vendor/spec` | **exit 0, not fixed** | Looks like success. |

**A gap in the hint.** If the moved submodule was also staged (`git add vendor/spec`, or `git add -A`),
the printed command does nothing, exits 0, and bootstrap prints the same line again. Bootstrap reads
the pin from `HEAD`, while `git submodule update` reads it from the index. This worked:

```text
$ git restore --staged vendor/spec && git submodule update --init
Submodule path 'vendor/spec': checked out '3303592588e3…'
```

If the wrong commit is *committed*, bootstrap should pass, because `HEAD` is then wrong too. This is
inferred from the script; I made no commit. I found no gate that compares the pins with
`specs/tech-stack.md`; only the pickup skill asks for that comparison.

**Prediction:** right, including the staged case. I had not predicted that `git checkout --` would
report success and do nothing.

**Restored.** `git status --short` prints nothing, both submodules have 0 changed or ignored files, and:

```text
 3303592588e388e62e0f69f701af531d2f4e3991 vendor/spec (v0.3.0-246-g33035925)
 5e6f37c2d38eb3d7684686243c34d365c83df49b vendor/tck (0.3.0.beta3-229-g5e6f37c)
```

**Recommendation:** keep "check and stop"; an automatic checkout could discard someone's work. Make one
small fix: when `git rev-parse :vendor/spec` differs from the `HEAD` pin, put `git restore --staged` in
the hint, with a test. It need not hold up the phase.

**Confidence:** high for what was run, medium-high for the committed case.

## Q4. Close phase 0, build under an exception, or wait?

**Answer: (c), wait for the owner's own answers.** If the owner will not wait, choose (b), with a
register row. Do not choose (a) on the strength of this report.

**Rationale**
- **What the check is for.** `specs/mission.md` says the lab is "for its owner" and that success is "a
  reader who … can predict, read and explain every message". The owner check is the only close item that
  tests this in a person. J1, the learner walk, already used an agent.
- **What my answers show.** The questions can be answered from the repo, what I ran matches the docs,
  and bootstrap has one small gap. They say nothing about what the owner understands. I
  also had the specs open, which name one of the answers.
- **What the rules say.** The roadmap lists "a 15-minute owner check" among the items "never deferred
  (R7)", and `validation.md` says "J2: open, the owner's."
- **(b) breaks more than R7.** The roadmap starts a phase "only when the previous one is closed". R24
  allows building "once phase 0 is closed". Phase 1 D13 makes G7 fail while an earlier phase is open, yet
  its build order wants the gate to pass after every step. G7 already fails on `phase-01-spec` (I ran it:
  exit 1, checks not written yet), and D13 would keep it failing until phase 0 closes.
- **Cost.** Waiting costs about 15 minutes of the owner's time. Phase 1 is planned to fill one 5-hour
  window.

| Option | For | Against |
| --- | --- | --- |
| (a) close and tag | Unblocks everything now | The public record would show a check that did not happen; a pushed tag is awkward to withdraw; later phases could copy it |
| (b) build under an exception | Work continues; low technical risk, since CI is green on `main` (run 50915055336) and the review and walk are done | Needs exceptions to R7, R24 and D13 before any phase 1 code; a gate that stays red hides real failures |
| (c) wait | Record stays true; no rule changes; cheapest | Phase 1 waits for one person |

The owner may change the rule. The honest way is a register row, repeated under J2, saying that agents
answered at the owner's request and that the owner's understanding was not checked. No agent's answer
should be logged as "Owner approved".

**Recommendation**
1. Keep phase 0 `open`, with no `phase-00` tag. Record the two agent reports as extra evidence, not as J2.
2. The owner answers Q1 to Q3 **before reading either report**. If they have read one, change the
   questions: another three prefixes, another URL, and `vendor/tck` as the broken pin.
3. Meanwhile, do only phase 0 work, such as the bootstrap hint.
4. If (b) is chosen: write the register row first, name R7, R24 and D13 in it, allow no merge to `main`
   and no tag, and set a limit, such as the owner check before phase 1's build step 2.

**Confidence:** high that (a) is wrong as asked; about 85% for (c) over (b). If (c) is wrong, the
cost is a short delay. If (a) is wrong, the lab's first closed phase rests on a check nobody did.
