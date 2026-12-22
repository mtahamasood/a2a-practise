# Phase 2 — The task lifecycle: requirements

Facts were read on 2026-12-23 from the pins in `tech-stack.md`. Those marked *(run)* were reproduced
that day with throwaway code: an agent as in D1, behind the phase 1 tap. The spec review,
`audits/spec-review-phase-02.md`, is folded in.

## Objective

A learner takes tasks through their states with `curl`, predicts each reply, and reads in the trace
what identifies a task, what groups tasks, what ends one, and where its results are.

## Scope

In: the lab executor (D1), labels for replies that hold a bare Task or a list (D2), notes for
a repeated label (D3), reading a value from the trace (D4), the schema check (D5),
lesson 02 with its walkthrough and answers (D6, D7). Out: `SUBMITTED` and the other steps inside a
call (phase 3, where a stream shows them); `AUTH_REQUIRED` (phase 5); `referenceTaskIds`; paging of
`ListTasks` beyond one mention; streaming and push (phase 3).

Two faults of `a2a-sdk` 1.4.1, recorded here and not shown in the lesson:
- A message to a task that is `WORKING` gets no reply until the first call has ended, even with
  `returnImmediately` *(run: none in 8 s)*. The proto and §3.2.2 say that the operation then
  returns at once. Phase 3 may show it.
- The error for a missing field carries an `ErrorInfo` whose `metadata.errors` is a list *(run)*;
  `google.rpc.ErrorInfo` allows only strings there. Phase 4's edge lab may show it.

### D1 — The lab executor: four behaviours, and everything else goes to the TCK's
A new module `labagent/executor.py` holds `LabExecutor`. A `messageId` that starts with `lab-` picks
one of its behaviours. Every other message, and every cancel, goes to the unchanged
`TckAgentExecutor`. The choice is made for each message, so one task can meet both.

| `messageId` starts with | what it does |
| --- | --- |
| `lab-message` | sends one Message and creates no task |
| `lab-ask` | task, then `INPUT_REQUIRED` with a question in `status.message` |
| `lab-reject` | task (if there is none yet), then `REJECTED` with a reason in `status.message` |
| `lab-work` | creates the task already `WORKING`, and works until it is canceled |

Any other `lab-` prefix ends the task as `FAILED`, with a message that names the four.
- **On a task that exists, no behaviour creates one.** `lab-ask` and `lab-reject` set the state;
  `lab-work` calls `start_work` and then waits. If it sent a new Task instead, the reply would say
  `WORKING` and `GetTask` `INPUT_REQUIRED` *(run)*. `lab-message` with a `taskId` is refused by the
  SDK (`-32006`) and ends that task as `FAILED` *(run)*, as the TCK's own Message does. Accepted: the
  lesson does not do it.
- **The Message has a `contextId` and no `taskId`.** The spec asks for the first
  (`spec:docs/specification.md` "**MUST** be included in the response (either"). The SDK's helper
  also sets a `taskId`, of a task that does not exist *(run)*, so the executor clears it.
- **`lab-work` never sleeps.** It waits on an event that nothing sets, and the SDK cancels it. With
  `returnImmediately` the reply says `WORKING` and the cancel says `CANCELED`, 100 times of 100
  *(run)*. If the task started as `SUBMITTED`, the next `GetTask` would race the agent.
- An agent with such a task still open stops with exit 0, in 0.3 s *(run)*.
- The card does not change, so lesson 01's output does not either. G5 runs against this agent, with
  its allowlist and minimum unchanged. No TCK `messageId` starts with `lab-`.

*Reason:* R27 asks for the Message and `rejected`. The other two are added because the TCK's
`tck-input-required` asks nothing, so a learner cannot see what to answer, and its only task that
stays `WORKING` does so for 4 seconds, too short to type in and a race for a gate. *Rejected:* a
second agent program (two agents to start); editing the TCK's executor (R3). *Source:* R21, R27.

### D2 — Labels for a bare Task and for a list
`GetTask` and `CancelTask` return the Task itself, not `{"task": …}`, so today their label is
`GetTask reply HTTP 200` *(run)*, which hides the state. Two rules join phase 1's D5, before its
rule for a result with one key:
- a `result` with a string at `status.state` gives `task <state>`: `GetTask reply task
  TASK_STATE_WORKING`;
- a `result` with a list at `tasks` gives `tasks <count>`: `ListTasks reply tasks 2`.

*Rejected:* labels made from the pinned proto (the viewer must read traces that break it).
*Source:* phase 1 D5, amended by R34.

### D3 — Notes for a label that occurs more than once
Lesson 02 sends `SendMessage` six times, and phase 1's viewer has one note for all of them.
- In a notes file, `## <label> #<n>` is the note for the n-th frame with that label, and wins over
  `## <label>`. The plain note is printed once, under the first frame that has no note of its own,
  and counts for all of them. If every such frame has its own, the plain note is listed as not used.
- `<n>` is a whole number from 1. A label never holds `#` (phase 1 D5), so no label can be mistaken
  for this. A note whose frame does not exist is listed under `notes not used`.

Lesson 01's notes stay as they are and pass. Answers files do not change: each reply that lesson 02
asks about has a label of its own. *Rejected:* frame numbers (any extra call shifts them; `#<n>`
shifts only for calls with the same label). *Source:* phase 1 D6, amended by R34.

### D4 — Reading an id from the trace
`python -m labtap.value <trace> <label> <pointer>` prints one value, from the **last**
frame with that label: a learner who repeats a step wants the newest id. The pointer is a JSON
pointer, as in the answers file. A string is printed without quotes, anything else as JSON. If the
label or the pointer finds nothing, it prints one line on stderr, nothing on stdout, and exits 1; a
file that is no trace gives exit 2.

A later step needs the task's id from an earlier reply, and G9 runs each block in its own shell:
```sh
TASK=$(.venv/bin/python -m labtap.value runs/lesson-02.jsonl \
  'SendMessage reply task TASK_STATE_INPUT_REQUIRED' /result/task/id)
```
The reply is in the trace before `curl` has it (phase 1 D3), so this cannot race. *Rejected:* copying
the id by hand (G9 cannot); `jq` (a new thing to install); a shell variable kept between blocks (G9
would no longer run each block by itself). *Source:* phase 1 D12.

### D5 — The schema check, built from the pinned proto
`python -m labtap.schema <trace>` checks each frame against `vendor/spec/specification/a2a.proto`,
the normative definition (`spec:docs/specification.md` "is the single authoritative normative
definition of all protocol data objects"). It prints `schema: ok (<n> frames)`, or one line per
fault, `frame <number>, <label>: <pointer>: <fault>`, and exits 1; no trace gives exit 2.

**How it is built.** `grpc_tools.protoc` compiles the proto in memory of the process and a temporary
folder, in 0.07 s *(run)*, into a descriptor pool of its own. Nothing generated is committed. The
SDK's own classes are not used: the check must not agree with the agent by construction. (Today they
agree: the fields and enums are the same *(run)*.) `grpcio-tools` and `googleapis-common-protos` are
already in `uv.lock` through the SDK, as is `protobuf`; all three become direct dependencies, at the
locked versions.

**What is checked where.** The service in the proto gives each method its two message types.
- A card reply is an `AgentCard`.
- A request has `jsonrpc` `"2.0"`, an `id`, a `method` that the service has, and `params` of the
  method's input type.
- A reply or an event has `jsonrpc` `"2.0"`, the `id` of its request, and either a `result` of the
  method's output type or an `error` with an integer `code`, a string `message` and, if there is
  `data`, a list of objects that each have `@type` (§9.5). Error details are not checked further.
- A card request, `stream start`, `stream end` and an event with no data hold nothing to check and
  pass. Any other frame (cut, no reply, no connection, unparsed, not JSON, another path) is a fault:
  a frame that could not be checked must not look checked.

**The rules inside a message.** Google's parser alone lets much through, so the check walks the JSON
beside the descriptor, and then parses it as well (types, ranges, bytes).
- A key must be the field's camelCase name; no other key may occur; no value may be `null`, except
  inside `metadata` and `data`, which hold any JSON.
- A field marked `REQUIRED` must be there, and a required list must not be empty
  (`spec:docs/specification.md` "Arrays marked as required **MUST** contain at least one element").
  **One exception:** `ListTasksResponse.tasks` may be `[]`. No task matched, and there is no other
  way to say so; the agent sends that *(run)*.
- A `oneof` has exactly one of its fields. An enum is one of its names, and not `…_UNSPECIFIED`.
- A timestamp ends in `Z`. Its precision is a SHOULD and is not checked.
- A required string may be `""`: §3.1.4 demands that of `nextPageToken` on the last page.
- An `optional` field is a `oneof` of one field in the descriptor (`_history_length`), and is not a
  `oneof` here. The keys of a `map` are free; its values are checked.
- The walk also checks the type of plain values, because Google's parser gives no pointer. A fault
  that the walk has named is not printed again from the parser.

This is stricter than an agent may be: `spec:docs/specification.md` "**SHOULD** ignore unrecognized
fields". It checks what the lab sends and records, not what an agent must refuse.

**Where it is enforced.** Lesson 02 runs it on its own trace, so G9 does. G4 records lesson 01's
calls, all four `lab-` behaviours, a stream, the three task methods, and every prefix in the TCK's
executor but `test-resubscribe-message-id`, which sleeps 4 s; the three that answer with an error are
in. It checks every frame *(run: 190 frames, no fault)*. `tech-stack.md` says so in place of "Later: frame schema check".
There is no tenth gate. *Rejected:* a G10 over the files in `runs/` (they may be the learner's own,
or old); JSON Schema (the pinned repo has none; it would need a generator and one more dependency).
On the draft's 68 frames the prototype named exactly the four that broke a rule on purpose or need
the exception *(run)*. *Source:* roadmap phase 2; tech-stack gates.

### D6 — Lesson 02 with curl
`docs/lessons/02-task-lifecycle.md`, with lesson 01's sections and rules. Before Predict it says in
at most five lines what a task, a `contextId` and an artifact are, and shows the states as one small
Mermaid diagram (not `expect`ed). **Run** starts `labtap --port 9998 --agent --trace
runs/lesson-02.jsonl`. Every request has `A2A-Version: 1.0`. Bodies with an id use `-d @- <<EOF`.
Before step 1 the lesson says: to repeat a step, or after a mistake, stop the tap, start it again and
go on from step 1. An extra call shifts the numbered notes and the answers.

| Step | Request | Reply *(run)* | What it shows |
| --- | --- | --- | --- |
| 1 | `SendMessage` `lab-message-1` | `message` | an answer with no task |
| 2 | `SendMessage` `lab-reject-1` | task `REJECTED` | a refusal is a task's end, not an error |
| 3 | `SendMessage` `lab-ask-1` | task `INPUT_REQUIRED` | the question is in `status.message` |
| 4 | `SendMessage` `tck-artifact-text-1` with step 3's `taskId` and no `contextId` | the same task, `COMPLETED` | the agent infers the context; the result is an artifact; `history` holds both sides |
| 5 | `GetTask` with `historyLength` 1 | `COMPLETED` | one message left, the artifact stays |
| 6 | `SendMessage` `lab-work-1` with step 3's `contextId`, `returnImmediately` | a new task, `WORKING` | the same conversation, another task |
| 7 | `GetTask` | `WORKING` | polling |
| 8 | `CancelTask` | `CANCELED` | |
| 9 | `ListTasks` with the `contextId` | 2 tasks, the last updated first | steps 4 and 6, no artifacts, the rejected task is not there |
| 10 | `SendMessage` `tck-complete-task-1` with step 3's `taskId` | error `-32004` | a finished task stays finished |

**Read the trace** has four `run` blocks: `labtap.show --notes docs/walkthrough/02-task-lifecycle.md`,
`labtap.show --mermaid`, `labtap.check`, `labtap.schema`. **Check yourself** ends with
`labtap.answers`, then says to stop the tap before the gate.

What the texts must get right:
- `INPUT_REQUIRED` is not an end: the task waits. The four ends are `COMPLETED`, `FAILED`,
  `CANCELED` and `REJECTED`. The spec calls `INPUT_REQUIRED` interrupted.
- The `messageId` picks what this test agent does. In A2A it names the message, and an agent may use
  it to spot a duplicate (§3.3.1); it never chooses what the agent does.
- `ListTasks` sorts by the last update, not by creation (§3.1.4). In this lesson both give the same
  order, so the text says which one it is.
- Step 6 needs `returnImmediately`, or `curl` would wait until the task ends or needs input. §3.2.2
  and the proto say so: `spec:docs/specification.md` "Operations are blocking by default". §3.1.1's
  "MUST return immediately" is the loose sentence; the lesson cites §3.2.2 and gives §3.1.1 one line.
- The artifact is missing in step 9 because the client did not ask for it
  (`spec:docs/specification.md` "the artifacts field MUST be omitted entirely"). It is not lost.
- `-32004` is right for step 10: §3.1.1 lists it for a task in a terminal state.

Experiments, through a second tap (`--port 9997 --agent --trace runs/lesson-02-experiments.jsonl`):
- **The wrong context.** `lab-ask-2`, then an answer with its `taskId` and another `contextId`:
  `-32602` *(run)*. The task still waits.
- **Cancel twice.** `CANCELED`, then `-32002` *(run)*. §3.3.1 calls cancel idempotent ("multiple
  cancellation requests have the same effect") and §3.1.5 lists "already completed, failed, or
  canceled" as not cancelable. Both hold: the task's state is the same, the reply is not.
- **A field the protocol does not have.** A message with `"colour":"red"`: the agent answers as if it
  were not there *(run)*, and `labtap.schema` names it and exits 1.

*Source:* roadmap phase 2; R2.

### D7 — Walkthrough and answers
As phase 1's D10. `docs/walkthrough/02-task-lifecycle.md` has a note for every frame of the lesson,
with `#<n>` where frames that share a label need different ones. In
`docs/lessons/02-task-lifecycle.answers.json`, **Predict** asks:
1. does step 1's reply hold a task; 2. is a refusal an error or a task; 3. step 4 sends
no `contextId`; does the task stay in its conversation (evidence: in step 9's reply,
`/result/tasks/1/status/state` is `TASK_STATE_COMPLETED`, so the list for step 3's context holds step
4's task);
4. after step 5's `historyLength` 1, is the artifact still there; 5. how many tasks does step 9 list;
6. what does step 10 return. **Check yourself** asks which message step 5 kept, and what state step 8
returned.

Lesson 01's last words on the Message reply now point at lesson 02, and `README.md` names it.
`README.md`, `tech-stack.md` (G9) and the ends of both lessons name the ports and every file that the
gate replaces: `runs/lesson-02.jsonl` and `runs/lesson-02-experiments.jsonl` join. *Source:* tech-stack laws.

## Build order

Sonnet-medium agents build, test first. The gate passes at the end of every step.

1. The branch gets the approved spec and the register rows; the three dependencies with `uv.lock`;
   `ignore_missing_imports` in `pyproject.toml` for `google.protobuf`, `google.api` and `grpc_tools`,
   which `mypy --strict` rejects *(run)*; a `call(url, method, params)` helper in `tests/launcher.py`;
   and `tech-stack.md` rows for the lab executor and the schema check.
2. In parallel, no shared file: **(a)** D1 in `labagent/` (C1, C2), and `tests.test_executor` in the
   `e2e` list of `gate.sh`; **(b)** D2-D4 in `labtap/` (C3-C5), and `tests/traces.py`; **(c)** D5's
   checker (C6, C7, and C8's `SourceTest`), with its made-up frames in its own test file.
3. D5 against the real agent (C8); `tests.test_schema_e2e` joins the `e2e` list. **Stop point:** a frame from the SDK or the TCK's executor breaks
   the schema, other than D5's exception. Report it; do not loosen a rule.
4. D6, D7 and the documents (C9). **Stop point:** real output contradicts a fact marked *(run)*, or
   two runs of the lesson give different labels.
5. Seen-to-fail lines, review round, learner walk, owner check (J2). Then the close as in phase 1:
   `- Status: closed`, a green CI run of `main` on it, its ID in the Result, tag `lesson-02`.

**Size:** about 1,000 lines of code, 1,100 of tests and 900 of lesson text, 3,000 in all. Phase 1
came to 5,501 against an estimate of 2,200: its code was 3.5 times the estimate and its tests ran to
37 lines a method. So the bare count for this phase, 350 lines of code, is almost tripled, the 30 or
so new test methods are counted at 37, and the review's draft lesson had 467 lines before any prose. No split: the parts without lesson 02 teach nothing alone. If
5-hour usage passes 60% before step 3 is done, finish the step, hand off, and go on in a new window.

**Stop condition:** a stop point above, or a lesson that cannot run as written in a clean clone.

## Register rows

To be added to `mission.md` when the owner approves:
- **R32** Owner approves the phase 2 spec and its size (about 3,000 lines, not split).
- **R33** The lab executor has four behaviours: R27's two, `lab-ask` and `lab-work` (D1).
- **R34** Labels `task <state>` and `tasks <count>`, and `#<n>` in a notes file for the n-th
  frame with a label. Amends phase 1 D5 and D6 (D2, D3).
- **R35** The frame schema check runs inside G4 and G9, not as a gate of its own; `grpcio-tools`,
  `googleapis-common-protos` and `protobuf` become direct dependencies (D5).

What replaces the owner check if it is waived again is not part of this approval (J2 in
`validation.md`).
