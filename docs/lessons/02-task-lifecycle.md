# Lesson 02: the life of a task

## Goal

Take tasks through their states with `curl`, then read the trace. This goes on from [lesson 01](01-first-message.md).
A *task* is the agent's record of one piece of work, and its *state* says how far the work is.
A *message* is one turn of the talk: its `role` says who sent it, and its `parts` hold what was said.
A `contextId` is an id that groups the tasks and messages of one conversation.
An *artifact* is a result that a task produced, such as a text or a file.
Some states of a task and some of the moves between them, without `TASK_STATE_`. Most tasks here are `SUBMITTED` for a moment first:

```mermaid
stateDiagram-v2
    [*] --> WORKING
    [*] --> INPUT_REQUIRED
    [*] --> COMPLETED
    INPUT_REQUIRED --> COMPLETED
    INPUT_REQUIRED --> CANCELED
    WORKING --> CANCELED
    WORKING --> FAILED
    COMPLETED --> [*]
    FAILED --> [*]
    CANCELED --> [*]
```

## Predict

You will send these ten requests. Each step uses `SendMessage`, unless it names another method.

1. A first message.
2. A message that asks for work which this agent refuses.
3. A message after which the agent has a question for you.
4. Your answer. It names the task of step 3 by its `taskId`, and it sends no `contextId`.
5. `GetTask`, which fetches one task: step 3's. It asks for `historyLength` 1.
6. A message with step 3's `contextId` and no `taskId`, for work that takes until you stop it.
7. `GetTask` on the task of step 6.
8. `CancelTask`, which asks the agent to stop that task.
9. `ListTasks`, which asks for the tasks that have step 3's `contextId`.
10. One more message to the task of step 3.

A task's *history* holds the messages in it that the agent kept. `historyLength` says how many of them you want
at most. Write your answers down before you run anything.

- **predict-message**: `SendMessage` returns a Task or a Message. Does step 1's reply hold a task?
- **predict-refusal**: The agent refuses in step 2. Is the reply an error or a task?
- **predict-context**: Step 4 sends no `contextId`. Does the task stay in its conversation?
- **predict-artifact**: After step 5's `historyLength` 1, is the artifact of step 4 still there?
- **predict-list**: How many tasks does step 9 list?
- **predict-finished**: What does step 10 return?

## Run

You need the same setup and two terminals at the repo root, as in [lesson 01](01-first-message.md).
This command starts the tap and, behind it, the agent. Run it in the first terminal and leave it
running. Type everything else in the second terminal.

<!-- run: background -->
```sh
.venv/bin/python -m labtap --port 9998 --agent --trace runs/lesson-02.jsonl
```

<!-- expect -->
```text
ready http://127.0.0.1:9998
```

The agent reads the start of each `messageId` to pick what it does. That is a habit of this test
agent only. In A2A the `messageId` names the message, and an agent may use it to spot a message
that it got twice: `spec:docs/specification.md` "Agents may utilize the messageId to detect duplicate messages."
It does not choose what an agent does.

To repeat a step, or after a mistake, stop the tap, start it again and go on from step 1. An extra
call shifts the numbered notes, and may change an answer.

### Step 1: a first message

<!-- run -->
```sh
curl -sS -w '\nHTTP %{http_code}\n' http://127.0.0.1:9998/ \
  -H 'Content-Type: application/json' -H 'A2A-Version: 1.0' \
  -d '{"jsonrpc":"2.0","id":1,"method":"SendMessage","params":{"message":
       {"role":"ROLE_USER","messageId":"lab-message-1","parts":[{"text":"hello"}]}}}'
```

<!-- expect -->
```text
{"result":{"message":{"messageId":"…","contextId":"…","role":"ROLE_AGENT","parts":[{"text":"A direct answer, with no task."}]}},"id":1,"jsonrpc":"2.0"}
HTTP 200
```

The reply holds a `message` and no `task`. The agent chooses between the two, and a simple request
needs no record of work:
`spec:docs/specification.md` "or MAY return a direct `Message` response for simple interactions."
There is no task to ask about later. You sent no `contextId`, so the agent made one, and it has to
tell you. Here it is a field of the `message`:
`spec:docs/specification.md` "If an agent generates a new `contextId`, it **MUST** be included in the response".

### Step 2: a refusal

<!-- run -->
```sh
curl -sS -w '\nHTTP %{http_code}\n' http://127.0.0.1:9998/ \
  -H 'Content-Type: application/json' -H 'A2A-Version: 1.0' \
  -d '{"jsonrpc":"2.0","id":2,"method":"SendMessage","params":{"message":
       {"role":"ROLE_USER","messageId":"lab-reject-1","parts":[{"text":"hello"}]}}}'
```

<!-- expect -->
```text
{"result":{"task":{"id":"…","contextId":"…","status":{"state":"TASK_STATE_REJECTED","message":{"messageId":"…","contextId":"…","taskId":"…","role":"ROLE_AGENT","parts":[{"text":"I will not do this."}]},"timestamp":"…"},"history":[{"messageId":"lab-reject-1","contextId":"…","taskId":"…","role":"ROLE_USER","parts":[{"text":"hello"}]}]}},"id":2,"jsonrpc":"2.0"}
HTTP 200
```

This is not an error. The reply has a `result` with a task, and the task's state is `REJECTED`:
`spec:specification/a2a.proto` "Indicates that the agent has decided to not perform the task."
The reason is in `status.message`, a message from the agent about the state:
`spec:specification/a2a.proto` "A message associated with the status."
`REJECTED` is *terminal*, which means that the task has ended:
`spec:specification/a2a.proto` "has determined it can't or won't proceed. This is a terminal state."
The diagram in the Goal left this state out, so that you could predict it.

### Step 3: the agent asks a question

<!-- run -->
```sh
curl -sS -w '\nHTTP %{http_code}\n' http://127.0.0.1:9998/ \
  -H 'Content-Type: application/json' -H 'A2A-Version: 1.0' \
  -d '{"jsonrpc":"2.0","id":3,"method":"SendMessage","params":{"message":
       {"role":"ROLE_USER","messageId":"lab-ask-1","parts":[{"text":"hello"}]}}}'
```

<!-- expect -->
```text
{"result":{"task":{"id":"…","contextId":"…","status":{"state":"TASK_STATE_INPUT_REQUIRED","message":{"messageId":"…","contextId":"…","taskId":"…","role":"ROLE_AGENT","parts":[{"text":"Which city?"}]},"timestamp":"…"},"history":[{"messageId":"lab-ask-1","contextId":"…","taskId":"…","role":"ROLE_USER","parts":[{"text":"hello"}]}]}},"id":3,"jsonrpc":"2.0"}
HTTP 200
```

The question is in `status.message`, and the state is `INPUT_REQUIRED`. The task has not ended.
It waits for you. The specification calls this state *interrupted*:
`spec:specification/a2a.proto` "the agent requires additional user input to proceed. This is an interrupted state."
Four states end a task: `COMPLETED`, `FAILED`, `CANCELED` and `REJECTED`
(`spec:docs/specification.md` "The operation MUST wait until the task reaches a terminal state (`TASK_STATE_COMPLETED`, `TASK_STATE_FAILED`, `TASK_STATE_CANCELED`, `TASK_STATE_REJECTED`)").

### Step 4: answer the question

The answer needs the task's id, which is new on every run. `labtap.value` reads it from the trace.
It takes the trace, a *label*, which is the name that the tap's viewer gives to a kind of request
or reply, and a JSON pointer, a path into the JSON of the body. It prints the value from the last
frame with that label. `-d @-` tells `curl` to read the body from the lines up to `EOF`, where the
shell puts the value in place of `$TASK`.

<!-- run -->
```sh
TASK=$(.venv/bin/python -m labtap.value runs/lesson-02.jsonl \
  'SendMessage reply task TASK_STATE_INPUT_REQUIRED' /result/task/id) &&
curl -sS -w '\nHTTP %{http_code}\n' http://127.0.0.1:9998/ \
  -H 'Content-Type: application/json' -H 'A2A-Version: 1.0' \
  -d @- <<EOF
{"jsonrpc":"2.0","id":4,"method":"SendMessage","params":{"message":
 {"role":"ROLE_USER","messageId":"tck-artifact-text-1","taskId":"$TASK","parts":[{"text":"Paris"}]}}}
EOF
```

<!-- expect -->
```text
{"result":{"task":{"id":"…","contextId":"…","status":{"state":"TASK_STATE_COMPLETED","timestamp":"…"},"artifacts":[{"artifactId":"…","parts":[{"text":"Generated text content"}]}],"history":[{"messageId":"lab-ask-1","contextId":"…","taskId":"…","role":"ROLE_USER","parts":[{"text":"hello"}]},{"messageId":"…","contextId":"…","taskId":"…","role":"ROLE_AGENT","parts":[{"text":"Which city?"}]},{"messageId":"tck-artifact-text-1","contextId":"…","taskId":"…","role":"ROLE_USER","parts":[{"text":"Paris"}]}]}},"id":4,"jsonrpc":"2.0"}
HTTP 200
```

It is the same task, now `COMPLETED`. You named the task and no conversation, and the reply still
has the task's `contextId`:
`spec:docs/specification.md` "Agents **MUST** infer `contextId` from the task if only `taskId` is provided".

The start of your `messageId` told this agent to finish with a text artifact, whatever the answer says:
`tck:sut/a2a-python/sut_agent.py` "if message_id.startswith('tck-artifact-text'):".

The result is in `artifacts`. Messages are for talking, and artifacts are for results:
`spec:docs/specification.md` "Results SHOULD BE returned using Artifacts associated with a Task."
`history` now holds both sides: your first message, the agent's question and your answer. In step 3
the question was only in `status.message`. This agent keeps every message; another may not:
`spec:docs/specification.md` "not all Messages are guaranteed to be persisted in the Task history".

### Step 5: fetch the task, with less history

`GetTask` takes the task's `id`. Its `result` is the task itself, with no `task` key around it:
`spec:specification/a2a.proto` "rpc GetTask(GetTaskRequest) returns (Task)".

<!-- run -->
```sh
TASK=$(.venv/bin/python -m labtap.value runs/lesson-02.jsonl \
  'SendMessage reply task TASK_STATE_INPUT_REQUIRED' /result/task/id) &&
curl -sS -w '\nHTTP %{http_code}\n' http://127.0.0.1:9998/ \
  -H 'Content-Type: application/json' -H 'A2A-Version: 1.0' \
  -d @- <<EOF
{"jsonrpc":"2.0","id":5,"method":"GetTask","params":{"id":"$TASK","historyLength":1}}
EOF
```

<!-- expect -->
```text
{"result":{"id":"…","contextId":"…","status":{"state":"TASK_STATE_COMPLETED","timestamp":"…"},"artifacts":[{"artifactId":"…","parts":[{"text":"Generated text content"}]}],"history":[{"messageId":"tck-artifact-text-1","contextId":"…","taskId":"…","role":"ROLE_USER","parts":[{"text":"Paris"}]}]},"id":5,"jsonrpc":"2.0"}
HTTP 200
```

`history` now holds one message, the last one:
`spec:docs/specification.md` "Return at most this many recent messages from the task's history".
The artifact is still there, because `historyLength` limits the history only.

### Step 6: more work in the same conversation

This message has a `contextId` and no `taskId`, so it starts a new task in the old conversation.

The work does not end by itself. By default, `SendMessage` answers only when the task has ended or
is interrupted: `spec:docs/specification.md` "Operations are blocking by default".
`curl` would wait. `returnImmediately` asks for the reply at once:
`spec:docs/specification.md` "MUST return immediately after creating the task".
Elsewhere the specification reads as if every call returned at once
(`spec:docs/specification.md` "return immediately with either task information or response message");
follow the rule about blocking.

<!-- run -->
```sh
CONTEXT=$(.venv/bin/python -m labtap.value runs/lesson-02.jsonl \
  'SendMessage reply task TASK_STATE_INPUT_REQUIRED' /result/task/contextId) &&
curl -sS -w '\nHTTP %{http_code}\n' http://127.0.0.1:9998/ \
  -H 'Content-Type: application/json' -H 'A2A-Version: 1.0' \
  -d @- <<EOF
{"jsonrpc":"2.0","id":6,"method":"SendMessage","params":{"message":
 {"role":"ROLE_USER","messageId":"lab-work-1","contextId":"$CONTEXT","parts":[{"text":"hello"}]},
 "configuration":{"returnImmediately":true}}}
EOF
```

<!-- expect -->
```text
{"result":{"task":{"id":"…","contextId":"…","status":{"state":"TASK_STATE_WORKING","timestamp":"…"},"history":[{"messageId":"lab-work-1","contextId":"…","taskId":"…","role":"ROLE_USER","parts":[{"text":"hello"}]}]}},"id":6,"jsonrpc":"2.0"}
HTTP 200
```

The task's `id` is new and the `contextId` is step 3's. The state is `WORKING`: the agent is busy.

### Step 7: ask again

Asking again and again how a task is doing is called *polling*:
`spec:docs/specification.md` "It is the caller's responsibility to poll for updates using".

<!-- run -->
```sh
WORK=$(.venv/bin/python -m labtap.value runs/lesson-02.jsonl \
  'SendMessage reply task TASK_STATE_WORKING' /result/task/id) &&
curl -sS -w '\nHTTP %{http_code}\n' http://127.0.0.1:9998/ \
  -H 'Content-Type: application/json' -H 'A2A-Version: 1.0' \
  -d @- <<EOF
{"jsonrpc":"2.0","id":7,"method":"GetTask","params":{"id":"$WORK"}}
EOF
```

<!-- expect -->
```text
{"result":{"id":"…","contextId":"…","status":{"state":"TASK_STATE_WORKING","timestamp":"…"},"history":[{"messageId":"lab-work-1","contextId":"…","taskId":"…","role":"ROLE_USER","parts":[{"text":"hello"}]}]},"id":7,"jsonrpc":"2.0"}
HTTP 200
```

### Step 8: cancel it

`CancelTask` asks the agent to stop. An agent may be unable to:
`spec:docs/specification.md` "The server will attempt to cancel the task, but success is not guaranteed".
This one can.

<!-- run -->
```sh
WORK=$(.venv/bin/python -m labtap.value runs/lesson-02.jsonl \
  'SendMessage reply task TASK_STATE_WORKING' /result/task/id) &&
curl -sS -w '\nHTTP %{http_code}\n' http://127.0.0.1:9998/ \
  -H 'Content-Type: application/json' -H 'A2A-Version: 1.0' \
  -d @- <<EOF
{"jsonrpc":"2.0","id":8,"method":"CancelTask","params":{"id":"$WORK"}}
EOF
```

<!-- expect -->
```text
{"result":{"id":"…","contextId":"…","status":{"state":"TASK_STATE_CANCELED","timestamp":"…"},"history":[{"messageId":"lab-work-1","contextId":"…","taskId":"…","role":"ROLE_USER","parts":[{"text":"hello"}]}]},"id":8,"jsonrpc":"2.0"}
HTTP 200
```

The reply is the task, now `CANCELED`.

A task that waits for your answer can be canceled in the same way.

### Step 9: list the conversation

`ListTasks` returns the tasks that match a filter, here your `contextId`:
`spec:specification/a2a.proto` "Array of tasks matching the specified criteria."

<!-- run -->
```sh
CONTEXT=$(.venv/bin/python -m labtap.value runs/lesson-02.jsonl \
  'SendMessage reply task TASK_STATE_INPUT_REQUIRED' /result/task/contextId) &&
curl -sS -w '\nHTTP %{http_code}\n' http://127.0.0.1:9998/ \
  -H 'Content-Type: application/json' -H 'A2A-Version: 1.0' \
  -d @- <<EOF
{"jsonrpc":"2.0","id":9,"method":"ListTasks","params":{"contextId":"$CONTEXT"}}
EOF
```

<!-- expect -->
```text
{"result":{"tasks":[{"id":"…","contextId":"…","status":{"state":"TASK_STATE_CANCELED","timestamp":"…"},"history":[{"messageId":"lab-work-1","contextId":"…","taskId":"…","role":"ROLE_USER","parts":[{"text":"hello"}]}]},{"id":"…","contextId":"…","status":{"state":"TASK_STATE_COMPLETED","timestamp":"…"},"history":[{"messageId":"lab-ask-1","contextId":"…","taskId":"…","role":"ROLE_USER","parts":[{"text":"hello"}]},{"messageId":"…","contextId":"…","taskId":"…","role":"ROLE_AGENT","parts":[{"text":"Which city?"}]},{"messageId":"tck-artifact-text-1","contextId":"…","taskId":"…","role":"ROLE_USER","parts":[{"text":"Paris"}]}]}],"pageSize":50,"totalSize":2,"nextPageToken":""},"id":9,"jsonrpc":"2.0"}
HTTP 200
```

Two tasks: the one from step 6 and the one from steps 3 and 4. The refused task of step 2 is not
there, because it has a `contextId` of its own. Step 1 made no task.

The order is by last update, newest first, not by creation:
`spec:docs/specification.md` "Tasks MUST be sorted by last update time in descending order."
Here both orders give the same list, so your trace cannot show which of the two the agent used.

The completed task has no `artifacts`. It did not lose them. You did not ask for them, and then
`spec:docs/specification.md` "the artifacts field MUST be omitted entirely".
`GetTask`, or `"includeArtifacts":true` here, shows them.

### Step 10: write to a finished task

<!-- run -->
```sh
TASK=$(.venv/bin/python -m labtap.value runs/lesson-02.jsonl \
  'SendMessage reply task TASK_STATE_INPUT_REQUIRED' /result/task/id) &&
curl -sS -w '\nHTTP %{http_code}\n' http://127.0.0.1:9998/ \
  -H 'Content-Type: application/json' -H 'A2A-Version: 1.0' \
  -d @- <<EOF
{"jsonrpc":"2.0","id":10,"method":"SendMessage","params":{"message":
 {"role":"ROLE_USER","messageId":"tck-complete-task-1","taskId":"$TASK","parts":[{"text":"hello"}]}}}
EOF
```

<!-- expect -->
```text
{"error":{"code":-32004,"message":"Task … is in terminal state: TASK_STATE_COMPLETED","data":[{"@type":"type.googleapis.com/google.rpc.ErrorInfo","reason":"UNSUPPORTED_OPERATION","domain":"a2a-protocol.org","metadata":{}}]},"id":10,"jsonrpc":"2.0"}
HTTP 200
```

A finished task stays finished. Error -32004 is `UnsupportedOperationError`:
`spec:docs/specification.md` "| `UnsupportedOperationError` | `-32004` |".
Section 3.1.1 of the specification lists it, under Errors, for a message to a task in a terminal
state, so the agent is right. To go on, start a new task in the same conversation, as step 6 did:
`spec:docs/topics/life-of-a-task.md` "must initiate a new task within the same `contextId`".

## Read the trace

The tap kept everything. In the notes file, `## <label> #<n>` is the note for the n-th frame with
that label.

<!-- run -->
```sh
.venv/bin/python -m labtap.show --notes docs/walkthrough/02-task-lifecycle.md runs/lesson-02.jsonl
```

<!-- expect -->
```text
  1  … ms  client  SendMessage request A2A-Version=1.0                   152 B  conn 0
      Step 1. A message with no `contextId` and no `taskId`: it starts something new.
      `spec:specification/a2a.proto` "Optional. The context id of the message. If set, the message will be associated with the given context."
  2  … ms  agent   SendMessage reply message                             221 B  conn 0
      The `result` holds a `message` and no `task`. It has a `contextId` and no `taskId`.
      `spec:docs/specification.md` "or MAY return a direct `Message` response for simple interactions."
  3  … ms  client  SendMessage request A2A-Version=1.0                   151 B  conn 1
      Step 2. The same kind of message. Only its `messageId` makes this test agent refuse.
      `spec:specification/a2a.proto` "The unique identifier (e.g. UUID) of the message. This is created by the message creator."
  4  … ms  agent   SendMessage reply task TASK_STATE_REJECTED  … B  conn 1
      A `result`, not an `error`: the refusal is how this task ends. `status.message` gives the reason.
      `spec:specification/a2a.proto` "has determined it can't or won't proceed. This is a terminal state."
  5  … ms  client  SendMessage request A2A-Version=1.0                   148 B  conn 2
      Step 3. A message for which the agent needs more from you.
      `spec:docs/specification.md` "Agents can request additional input mid-processing by transitioning a task to the `input-required` state"
  6  … ms  agent   SendMessage reply task TASK_STATE_INPUT_REQUIRED  … B  conn 2
      The task waits, and `status.message` holds the question. `id` and `contextId` name the task and
      its conversation.
      `spec:specification/a2a.proto` "the agent requires additional user input to proceed. This is an interrupted state."
  7  … ms  client  SendMessage request A2A-Version=1.0                   199 B  conn 3
      Step 4. The `taskId` says which task this answers. There is no `contextId`.
      `spec:docs/specification.md` "Clients **MAY** use `taskId` (with or without `contextId`) to continue or refine a specific task"
  8  … ms  agent   SendMessage reply task TASK_STATE_COMPLETED  … B  conn 3
      The same `id` and `contextId`. The result is in `artifacts`; `history` holds your two messages and
      the question between them.
      `spec:docs/specification.md` "Agents **MUST** infer `contextId` from the task if only `taskId` is provided"
  9  … ms  client  GetTask request A2A-Version=1.0                       116 B  conn 4
      Step 5. `params.id` is the task's id, and `historyLength` asks for one message at most.
      `spec:specification/a2a.proto` "The resource ID of the task to retrieve."
 10  … ms  agent   GetTask reply task TASK_STATE_COMPLETED  … B  conn 4
      The `result` is the task itself. `history` is cut to the last message; `artifacts` is whole.
      `spec:docs/specification.md` "Return at most this many recent messages from the task's history"
 11  … ms  client  SendMessage request A2A-Version=1.0                   237 B  conn 5
      Step 6. An old `contextId`, no `taskId`, and `configuration.returnImmediately`.
      `spec:docs/specification.md` "Clients **MAY** use `contextId` without `taskId` to start a new task within an existing conversation context"
 12  … ms  agent   SendMessage reply task TASK_STATE_WORKING  … B  conn 5
      A new task, still busy. The reply did not wait for it to end.
      `spec:docs/specification.md` "MUST return immediately after creating the task"
 13  … ms  client  GetTask request A2A-Version=1.0                        98 B  conn 6
      Step 7. Polling: the client asks how the task is doing.
      `spec:docs/specification.md` "It is the caller's responsibility to poll for updates using"
 14  … ms  agent   GetTask reply task TASK_STATE_WORKING  … B  conn 6
      Still `WORKING`. Nothing has changed, and nothing will until the task is canceled.
      `spec:specification/a2a.proto` "Indicates that a task is actively being processed by the agent."
 15  … ms  client  CancelTask request A2A-Version=1.0                    101 B  conn 7
      Step 8. It names the task and nothing else.
      `spec:docs/specification.md` "The server will attempt to cancel the task, but success is not guaranteed"
 16  … ms  agent   CancelTask reply task TASK_STATE_CANCELED  … B  conn 7
      The task, after the cancel. `CANCELED` is one of the four ends.
      `spec:specification/a2a.proto` "Indicates that a task was canceled before completion. This is a terminal state."
 17  … ms  client  ListTasks request A2A-Version=1.0                     107 B  conn 8
      Step 9. `params.contextId` keeps only the tasks of one conversation.
      `spec:specification/a2a.proto` "Filter tasks by context ID to get tasks from a specific conversation or session."
 18  … ms  agent   ListTasks reply tasks 2  … B  conn 8
      Two tasks, the last updated first, without their artifacts. `totalSize` counts all that match.
      `spec:docs/specification.md` "Tasks MUST be sorted by last update time in descending order."
      `spec:docs/specification.md` "the artifacts field MUST be omitted entirely"
 19  … ms  client  SendMessage request A2A-Version=1.0                   200 B  conn 9
      Step 10. A message to the task that step 4 completed.
      `spec:specification/a2a.proto` "Optional. The task id of the message. If set, the message will be associated with the given task."
 20  … ms  agent   SendMessage reply error -32004                        283 B  conn 9
      `UnsupportedOperationError`: a task in a terminal state takes no more messages.
      `spec:docs/specification.md` "| `UnsupportedOperationError` | `-32004` |"
frames: 20; without a note: 0; notes not used: none
```

The same frames as a sequence diagram:

<!-- run -->
```sh
.venv/bin/python -m labtap.show --mermaid runs/lesson-02.jsonl
```

<!-- expect -->
```mermaid
sequenceDiagram
    Client->>Agent: SendMessage request A2A-Version=1.0
    Agent->>Client: SendMessage reply message
    Client->>Agent: SendMessage request A2A-Version=1.0
    Agent->>Client: SendMessage reply task TASK_STATE_REJECTED
    Client->>Agent: SendMessage request A2A-Version=1.0
    Agent->>Client: SendMessage reply task TASK_STATE_INPUT_REQUIRED
    Client->>Agent: SendMessage request A2A-Version=1.0
    Agent->>Client: SendMessage reply task TASK_STATE_COMPLETED
    Client->>Agent: GetTask request A2A-Version=1.0
    Agent->>Client: GetTask reply task TASK_STATE_COMPLETED
    Client->>Agent: SendMessage request A2A-Version=1.0
    Agent->>Client: SendMessage reply task TASK_STATE_WORKING
    Client->>Agent: GetTask request A2A-Version=1.0
    Agent->>Client: GetTask reply task TASK_STATE_WORKING
    Client->>Agent: CancelTask request A2A-Version=1.0
    Agent->>Client: CancelTask reply task TASK_STATE_CANCELED
    Client->>Agent: ListTasks request A2A-Version=1.0
    Agent->>Client: ListTasks reply tasks 2
    Client->>Agent: SendMessage request A2A-Version=1.0
    Agent->>Client: SendMessage reply error -32004
```

`labtap.check`, as in lesson 01:

<!-- run -->
```sh
.venv/bin/python -m labtap.check runs/lesson-02.jsonl
```

<!-- expect -->
```text
check: ok
```

Last, a check that is new here. `labtap.schema` compares every frame with the protocol's
definition, the file `vendor/spec/specification/a2a.proto`: field names, required fields, types and
state names. The specification says of that file that it
`spec:docs/specification.md` "is the single authoritative normative definition of all protocol data objects".

<!-- run -->
```sh
.venv/bin/python -m labtap.schema runs/lesson-02.jsonl
```

<!-- expect -->
```text
schema: ok (20 frames)
```

## Read the source

The terms of the Goal:

* task: `spec:specification/a2a.proto` "`Task` is the core unit of action for A2A."
* `contextId`: `spec:docs/specification.md` "A `contextId` is an identifier that logically groups multiple related"
* message: `spec:specification/a2a.proto` "Identifies the sender of the message." and "Parts is the container of the message content."
* artifact: `spec:specification/a2a.proto` "A set of output artifacts for a `Task`."

All the states are one list in the definition: `spec:specification/a2a.proto` "enum TaskState {".
The diagram in the Goal leaves out three of them: `SUBMITTED`, `REJECTED` and `AUTH_REQUIRED`. It
shows `FAILED`, though nothing in this lesson reaches it. This agent creates each task as `SUBMITTED`,
except for `lab-work`, and moves it on before it replies, so your trace never shows that state.

What the test agent does for `lab-` messages:

* the question: `lab:labagent/executor.py` "await updater.requires_input(question)"
* the refusal: `lab:labagent/executor.py` "await updater.reject(reason)"
* the work that never ends by itself: `lab:labagent/executor.py` "await asyncio.Event().wait()"

## Experiments

Leave the first tap running. Open one more terminal at the repo root and start a second tap
there, on port 9997, with an agent of its own. Type the `curl` commands in the second terminal.
To repeat a call here, stop this second tap, start it again and go back to the section
"The wrong context": an extra call changes the frame number at the end.

<!-- run: background -->
```sh
.venv/bin/python -m labtap --port 9997 --agent --trace runs/lesson-02-experiments.jsonl
```

<!-- expect -->
```text
ready http://127.0.0.1:9997
```

### The wrong context

Make a task that waits:

<!-- run -->
```sh
curl -sS -w '\nHTTP %{http_code}\n' http://127.0.0.1:9997/ \
  -H 'Content-Type: application/json' -H 'A2A-Version: 1.0' \
  -d '{"jsonrpc":"2.0","id":1,"method":"SendMessage","params":{"message":
       {"role":"ROLE_USER","messageId":"lab-ask-2","parts":[{"text":"hello"}]}}}'
```

<!-- expect -->
```text
{"result":{"task":{"id":"…","contextId":"…","status":{"state":"TASK_STATE_INPUT_REQUIRED","message":{"messageId":"…","contextId":"…","taskId":"…","role":"ROLE_AGENT","parts":[{"text":"Which city?"}]},"timestamp":"…"},"history":[{"messageId":"lab-ask-2","contextId":"…","taskId":"…","role":"ROLE_USER","parts":[{"text":"hello"}]}]}},"id":1,"jsonrpc":"2.0"}
HTTP 200
```

Answer it, but name another conversation:

<!-- run -->
```sh
TASK=$(.venv/bin/python -m labtap.value runs/lesson-02-experiments.jsonl \
  'SendMessage reply task TASK_STATE_INPUT_REQUIRED' /result/task/id) &&
curl -sS -w '\nHTTP %{http_code}\n' http://127.0.0.1:9997/ \
  -H 'Content-Type: application/json' -H 'A2A-Version: 1.0' \
  -d @- <<EOF
{"jsonrpc":"2.0","id":2,"method":"SendMessage","params":{"message":
 {"role":"ROLE_USER","messageId":"tck-complete-task-2","taskId":"$TASK","contextId":"another","parts":[{"text":"hello"}]}}}
EOF
```

<!-- expect -->
```text
{"error":{"code":-32602,"message":"Context another does not match context … of task …","data":[{"@type":"type.googleapis.com/google.rpc.ErrorInfo","reason":"INVALID_PARAMS","domain":"a2a-protocol.org","metadata":{}}]},"id":2,"jsonrpc":"2.0"}
HTTP 200
```

Error -32602 means that the parameters are not valid:
`spec:docs/specification.md` "| `-32602` | `InvalidParamsError` |".
The agent has to refuse:
`spec:docs/specification.md` "Agents **MUST** reject messages containing mismatching `contextId` and `taskId`".
The refused answer changed nothing. The task still waits:

<!-- run -->
```sh
TASK=$(.venv/bin/python -m labtap.value runs/lesson-02-experiments.jsonl \
  'SendMessage reply task TASK_STATE_INPUT_REQUIRED' /result/task/id) &&
curl -sS -w '\nHTTP %{http_code}\n' http://127.0.0.1:9997/ \
  -H 'Content-Type: application/json' -H 'A2A-Version: 1.0' \
  -d @- <<EOF
{"jsonrpc":"2.0","id":3,"method":"GetTask","params":{"id":"$TASK"}}
EOF
```

<!-- expect -->
```text
{"result":{"id":"…","contextId":"…","status":{"state":"TASK_STATE_INPUT_REQUIRED","message":{"messageId":"…","contextId":"…","taskId":"…","role":"ROLE_AGENT","parts":[{"text":"Which city?"}]},"timestamp":"…"},"history":[{"messageId":"lab-ask-2","contextId":"…","taskId":"…","role":"ROLE_USER","parts":[{"text":"hello"}]}]},"id":3,"jsonrpc":"2.0"}
HTTP 200
```

A `taskId` that the agent never gave out is refused too, with error -32001, `TaskNotFoundError`:
`spec:docs/specification.md` "if the provided `taskId` does not correspond to an existing task".
No task is made. Only the agent makes task ids:
`spec:docs/specification.md` "Client-provided `taskId` values for creating new tasks is **NOT** supported".

### Cancel twice

Start work, then cancel it two times and fetch it:

<!-- run -->
```sh
curl -sS -w '\nHTTP %{http_code}\n' http://127.0.0.1:9997/ \
  -H 'Content-Type: application/json' -H 'A2A-Version: 1.0' \
  -d '{"jsonrpc":"2.0","id":4,"method":"SendMessage","params":{"message":
       {"role":"ROLE_USER","messageId":"lab-work-2","parts":[{"text":"hello"}]},
       "configuration":{"returnImmediately":true}}}'
```

<!-- expect -->
```text
{"result":{"task":{"id":"…","contextId":"…","status":{"state":"TASK_STATE_WORKING","timestamp":"…"},"history":[{"messageId":"lab-work-2","contextId":"…","taskId":"…","role":"ROLE_USER","parts":[{"text":"hello"}]}]}},"id":4,"jsonrpc":"2.0"}
HTTP 200
```

<!-- run -->
```sh
WORK=$(.venv/bin/python -m labtap.value runs/lesson-02-experiments.jsonl \
  'SendMessage reply task TASK_STATE_WORKING' /result/task/id) &&
for n in 5 6; do
curl -sS -w '\nHTTP %{http_code}\n' http://127.0.0.1:9997/ \
  -H 'Content-Type: application/json' -H 'A2A-Version: 1.0' \
  -d @- <<EOF
{"jsonrpc":"2.0","id":$n,"method":"CancelTask","params":{"id":"$WORK"}}
EOF
done &&
curl -sS -w '\nHTTP %{http_code}\n' http://127.0.0.1:9997/ \
  -H 'Content-Type: application/json' -H 'A2A-Version: 1.0' \
  -d '{"jsonrpc":"2.0","id":7,"method":"GetTask","params":{"id":"'"$WORK"'"}}'
```

<!-- expect -->
```text
{"result":{"id":"…","contextId":"…","status":{"state":"TASK_STATE_CANCELED","timestamp":"…"},"history":[{"messageId":"lab-work-2","contextId":"…","taskId":"…","role":"ROLE_USER","parts":[{"text":"hello"}]}]},"id":5,"jsonrpc":"2.0"}
HTTP 200
{"error":{"code":-32002,"message":"Task cannot be canceled","data":[{"@type":"type.googleapis.com/google.rpc.ErrorInfo","reason":"TASK_NOT_CANCELABLE","domain":"a2a-protocol.org","metadata":{}}]},"id":6,"jsonrpc":"2.0"}
HTTP 200
{"result":{"id":"…","contextId":"…","status":{"state":"TASK_STATE_CANCELED","timestamp":"…"},"history":[{"messageId":"lab-work-2","contextId":"…","taskId":"…","role":"ROLE_USER","parts":[{"text":"hello"}]}]},"id":7,"jsonrpc":"2.0"}
HTTP 200
```

The first reply is the task and the second is error -32002, `TaskNotCancelableError`:
`spec:docs/specification.md` "| `TaskNotCancelableError` | `-32002` |".
The specification calls cancel *idempotent*, which means that doing it twice is like doing it once:
`spec:docs/specification.md` "multiple cancellation requests have the same effect."
It also says which tasks cannot be canceled:
`spec:docs/specification.md` "The task is not in a cancelable state (e.g., already completed, failed, or canceled)."
Both hold here. The last reply is the first one again, with the same `timestamp`: the second cancel
changed nothing in the task. Only its reply was different.

### A field that the protocol does not have

Send a message with `"colour":"red"`, then check the trace. The check fails, so `|| echo` prints
its exit status.

<!-- run -->
```sh
curl -sS -w '\nHTTP %{http_code}\n' http://127.0.0.1:9997/ \
  -H 'Content-Type: application/json' -H 'A2A-Version: 1.0' \
  -d '{"jsonrpc":"2.0","id":8,"method":"SendMessage","params":{"message":
       {"role":"ROLE_USER","messageId":"tck-complete-task-3","colour":"red",
        "parts":[{"text":"hello"}]}}}'
.venv/bin/python -m labtap.schema runs/lesson-02-experiments.jsonl || echo "exit status $?"
```

<!-- expect -->
```text
{"result":{"task":{"id":"…","contextId":"…","status":{"state":"TASK_STATE_COMPLETED","message":{"messageId":"…","contextId":"…","taskId":"…","role":"ROLE_AGENT","parts":[{"text":"Hello from TCK"}]},"timestamp":"…"},"history":[{"messageId":"tck-complete-task-3","contextId":"…","taskId":"…","role":"ROLE_USER","parts":[{"text":"hello"}]}]}},"id":8,"jsonrpc":"2.0"}
HTTP 200
frame 15, SendMessage request A2A-Version=1.0: /params/message/colour: no such field in Message
exit status 1
```

The agent answered as if the field were not there. That is allowed:
`spec:docs/specification.md` "Implementations **SHOULD** ignore unrecognized fields in messages".
So a reply without an error does not show that your request was right. `labtap.schema` is stricter
than an agent has to be, and names the field.

Press Ctrl-C in the terminal of this second tap.

## Check yourself

- **check-history**: Which message did step 5 keep in the history?
- **check-cancel**: Which state did step 8 return?

This command prints each question of the lesson, its answer, and the value in your own trace, as in
[lesson 01](01-first-message.md). Here `…` hides the answers, so that you can try first.

<!-- run -->
```sh
.venv/bin/python -m labtap.answers docs/lessons/02-task-lifecycle.answers.json runs/lesson-02.jsonl
```

<!-- expect -->
```text
predict-message: …
…
    in your trace: …
```

Now press Ctrl-C in the first terminal to stop the tap. Do this before you run `scripts/gate.sh`:
the gate runs the lessons, needs ports 9996-9998, and replaces `runs/lesson-01.jsonl`,
`runs/lesson-01-bypass.jsonl`, `runs/lesson-02.jsonl`, `runs/lesson-02-experiments.jsonl`,
`runs/lesson-03.jsonl` and `runs/lesson-03-experiments.jsonl`.

Next: [lesson 03](03-streaming.md), where a task's changes reach you as they happen.
