# Owner check, phase 0: stand-in answers (Sonnet, high)

2026-12-22. Commit worked from: `fa9c364` (`phase-00-setup`), fresh clone.
These are an agent's answers, given at the owner's request. They are not the owner's.

**To the owner:** if you still mean to take the check, predict before you read on.

Predictions were written before anything ran, from the README, `labagent/`, `sut_agent.py`, `scripts/bootstrap.sh` and prior knowledge of the SDK. I read the specs afterwards; `mission.md` R18 and phase 0 D2 state part of Q1.

## Q1. Three prefixes, and why the card URL matters

**Prediction.** "A request without `A2A-Version: 1.0` is refused (-32009). With it: `tck-complete-task` gives a task, COMPLETED, 'Hello from TCK'; `tck-input-required` a task, INPUT_REQUIRED, no status message; `tck-message-response` a JSON-RPC error -32006, not a message (medium-low confidence). If the card names the agent's own port, the client bypasses the tap."

**Run.** `.venv/bin/python -m labagent --port 0`, then for each prefix:

```sh
curl "$URL/" -H 'Content-Type: application/json' -H 'A2A-Version: 1.0' -d '{"jsonrpc":"2.0","id":1,"method":"SendMessage","params":{"message":{"messageId":"tck-complete-task-1","role":"ROLE_USER","parts":[{"text":"hi"}]}}}'
```

All replies were HTTP 200 (trimmed):

```
complete-task     result.task.status {state: TASK_STATE_COMPLETED, message: ROLE_AGENT "Hello from TCK"}; history: the user message
input-required    result.task.status {state: TASK_STATE_INPUT_REQUIRED}, no message
message-response  error -32006 INVALID_AGENT_RESPONSE "Received Message object in task mode. …"
no A2A-Version    error -32009 "A2A version '0.3' is not supported by this handler. Expected version '1.0'."
ListTasks, after a message-response call: one task, TASK_STATE_FAILED
```

**Answer and why.** `execute()` picks a branch with `message_id.startswith(...)`. For a new message it first enqueues a Task.

- `tck-complete-task` calls `updater.complete(...)` with an agent message.
- `tck-input-required` calls `updater.requires_input()`. The blocking call returns because the proto says it waits for a terminal "or interrupted (`INPUT_REQUIRED`, `AUTH_REQUIRED`) state".
- `tck-message-response` enqueues a Message after the Task. The SDK is then in task mode and raises (`a2a/server/agent_execution/active_task.py`, `_handle_message_event`).

The prediction was right. It missed that the failed call **leaves a FAILED task behind**.

**The card URL.** A client takes the endpoint from the card, not from where it fetched the card. I put a throwaway loopback forwarder in front of the agent and pointed the SDK client at it:

```
card names the agent (default)  -> tap saw: GET /.well-known/agent-card.json
card names the tap              -> tap saw: GET /.well-known/agent-card.json, POST /
```

Both clients got a completed task. So the failure is silent: everything works and the trace is nearly empty.

**Design options.**

| Option | For | Against |
| --- | --- | --- |
| Launcher `--public-url` (chosen) | Tap stays byte-exact; one visible setting | Must be set correctly |
| Tap rewrites the card | Works with any agent | The tap changes bytes (rejected in phase 1 D4) |
| Each client overrides the URL | No agent change | Every client must do it; hides discovery |

**Recommendation.** Keep `--public-url`. In lesson 01's note on `-32006`, add one sentence: the request fails and still leaves a `FAILED` task. Confidence: high (all run).

## Q2. `--public-url http://127.0.0.1:9/`

**Prediction.** "Ready line and card are still served at the bound address; the card says port 9. A following client fetches the card, then gets connection refused; the agent sees only the GET. A client posting to the bound address works normally."

**Run.** Nothing was listening on port 9.

```
ready http://127.0.0.1:44489
card: supportedInterfaces[0].url = http://127.0.0.1:9/
curl to the card's URL   -> (7) Failed to connect to 127.0.0.1 port 9
SDK create_client        -> succeeds; first send: A2AClientError: Network communication error: All connection attempts failed
curl to the bound address -> result.task (normal)
agent log: GET card, GET card, POST /   (the only POST is the last client's)
```

**Answer.** `--public-url` changes what the card *says*, not where the agent listens (`build_card(url)` against `listener.bind((HOST, args.port))`). The following client fails at its first send; the ignoring client works. The prediction was right.

| Choice | For | Against |
| --- | --- | --- |
| Accept any URL (now) | Simple; allows deliberate wrong-URL experiments | A typo shows up only at the client's first send |
| Validate (loopback only, or probe it) | Fails earlier | A probe cannot work when the tap starts after the agent; blocks the experiment |

**Recommendation.** No change to the launcher. For phase 1: a dead URL fails loudly, the agent's own URL fails silently, so phase 1's trace check (D7) is worth keeping. Its build should also say how D7 compares URLs: a trailing slash, or `localhost` against `127.0.0.1`, should not cause a false failure (inferred from the spec text; no tap code exists). Confidence: high on behaviour.

## Q3. `git -C vendor/spec checkout HEAD~1`

**Prediction.** "stderr: `vendor/spec is at <12 hex>, pinned at 3303592588e3; run: git submodule update --init`; exit 1; submodule, environments and hook untouched; no network. Fix: that command. Committing the moved gitlink would silence it but moves the pin."

**Run.**

```
$ scripts/bootstrap.sh        # exit 1, nothing on stdout
bootstrap: vendor/spec is at cd87b9341bc0, pinned at 3303592588e3; run: git submodule update --init
$ git status --short
 M vendor/spec
```

Hashes and timestamps of the hook, `uv.lock` and both environments, and both submodule HEADs, were identical before and after. It stops before `uv sync`, at the first wrong submodule.

**Fixes.**

| Fix | Result | For | Against |
| --- | --- | --- | --- |
| `git submodule update --init vendor/spec` | Restored, with the network cut | Uses the recorded commit; matches the hint | Fails if the move is staged (below) |
| `git -C vendor/spec checkout -` | Restored | Short | Only if the bad checkout was the last one |
| `git -C vendor/spec checkout <pin>` | Restored | Explicit | You must copy the pin |
| Commit the new gitlink (not run) | Would silence bootstrap | None here | Changes a locked pin; needs a register row |

**The prediction was right but incomplete.** After `git add vendor/spec`, the hint is a dead end:

```
$ git submodule update --init     # exit 0, no output, still at cd87b9341bc0
$ scripts/bootstrap.sh            # same message, exit 1
$ git restore --staged vendor/spec && git submodule update --init   # fixed
```

`submodule update` restores from the index; bootstrap compares against `HEAD`.

**Restored:** after a final bootstrap (exit 0), `git status --porcelain` and each submodule's `status --porcelain --ignored` were empty, at `3303592588e3` and `5e6f37c2d38e`. (`git submodule status` labels the spec `v0.3.0-246-g…`; it is still the commit tagged `v1.0.1`.)

**Recommendations.**

1. Small fix: when the index differs from `HEAD`, have the message say `git restore --staged <path>` first, with a test. Confidence: high.
2. Decide whether the local gate should check pins. A search shows only bootstrap, its test and CI look at them, so after a moved checkout `gate.sh` would not notice, and phase 1's citation gate would read the wrong spec. CI would still be correct. Inferred; I did not run the gate on a moved pin.

## Q4. Close phase 0 on stand-in answers?

**Answer: (c). Wait for the owner's own answers.** This is judgement, from reading the specs; confidence medium-high.

**What the check is for.** Agents built phase 0, an agent reviewed it and an agent did the learner walk. The owner check is the one item that tests whether the owner understands the result, and `mission.md` measures success "in learning value". Two agents answering it shows the questions are answerable from the repo. The learner walk already tests that kind of thing. It says nothing about the owner. `validation.md` says "J2: open, the owner's."

| Option | For | Against |
| --- | --- | --- |
| (a) Close and tag on stand-ins | Unblocks phase 1. CI is green, and phase 0 has no lesson | Records a human check that did not happen; sets the pattern for lesson phases, where it matters most |
| (b) Keep open, build phase 1 off `main` | Code moves; phase 0 stays honestly open | Breaks "A phase starts only when the previous one is closed", R7 and R24 ("once phase 0 is closed"). D13 makes G7 fail while an earlier phase is open, so the build cannot pass its gate without more exceptions |
| (c) Wait | Honest; no rule changes; about 15 minutes | Phase 1 waits for the owner |

**Recommendation.** Take the check before closing. So this report does not give the answers away, use variants: `tck-reject-task` and `tck-stream-artifact-chunked`; a card naming the agent's own URL; a moved `vendor/tck` pin that has been staged.

If the owner decides not to take it, that is the owner's right, but it should be an explicit waiver, not a pass: a dated register row, and a Result line such as "J2: not taken by the owner; replaced by two agents' answers (row Rnn)". Then (a) with that wording is better than (b). Nothing should read "J2 passed".

## Limits

I did not run `scripts/gate.sh`, so I have not re-verified phase 0's gate or CI results.
