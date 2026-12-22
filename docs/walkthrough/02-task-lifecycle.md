# Lesson 02: notes on each frame

`python -m labtap.show --notes` prints `## <label> #<n>` under the n-th frame with that label, and
`## <label>` under the first one that has no note of its own.
For what `spec:` and the other citation prefixes mean, see Step 2 of `docs/lessons/01-first-message.md`.

## SendMessage request A2A-Version=1.0 #1

Step 1. A message with no `contextId` and no `taskId`: it starts something new.
`spec:specification/a2a.proto` "Optional. The context id of the message. If set, the message will be associated with the given context."

## SendMessage reply message

The `result` holds a `message` and no `task`. It has a `contextId` and no `taskId`.
`spec:docs/specification.md` "or MAY return a direct `Message` response for simple interactions."

## SendMessage request A2A-Version=1.0 #2

Step 2. The same kind of message. Only its `messageId` makes this test agent refuse.
`spec:specification/a2a.proto` "The unique identifier (e.g. UUID) of the message. This is created by the message creator."

## SendMessage reply task TASK_STATE_REJECTED

A `result`, not an `error`: the refusal is how this task ends. `status.message` gives the reason.
`spec:specification/a2a.proto` "has determined it can't or won't proceed. This is a terminal state."

## SendMessage request A2A-Version=1.0 #3

Step 3. A message for which the agent needs more from you.
`spec:docs/specification.md` "Agents can request additional input mid-processing by transitioning a task to the `input-required` state"

## SendMessage reply task TASK_STATE_INPUT_REQUIRED

The task waits, and `status.message` holds the question. `id` and `contextId` name the task and
its conversation.
`spec:specification/a2a.proto` "the agent requires additional user input to proceed. This is an interrupted state."

## SendMessage request A2A-Version=1.0 #4

Step 4. The `taskId` says which task this answers. There is no `contextId`.
`spec:docs/specification.md` "Clients **MAY** use `taskId` (with or without `contextId`) to continue or refine a specific task"

## SendMessage reply task TASK_STATE_COMPLETED

The same `id` and `contextId`. The result is in `artifacts`; `history` holds your two messages and
the question between them.
`spec:docs/specification.md` "Agents **MUST** infer `contextId` from the task if only `taskId` is provided"

## GetTask request A2A-Version=1.0 #1

Step 5. `params.id` is the task's id, and `historyLength` asks for one message at most.
`spec:specification/a2a.proto` "The resource ID of the task to retrieve."

## GetTask reply task TASK_STATE_COMPLETED

The `result` is the task itself. `history` is cut to the last message; `artifacts` is whole.
`spec:docs/specification.md` "Return at most this many recent messages from the task's history"

## SendMessage request A2A-Version=1.0 #5

Step 6. An old `contextId`, no `taskId`, and `configuration.returnImmediately`.
`spec:docs/specification.md` "Clients **MAY** use `contextId` without `taskId` to start a new task within an existing conversation context"

## SendMessage reply task TASK_STATE_WORKING

A new task, still busy. The reply did not wait for it to end.
`spec:docs/specification.md` "MUST return immediately after creating the task"

## GetTask request A2A-Version=1.0 #2

Step 7. Polling: the client asks how the task is doing.
`spec:docs/specification.md` "It is the caller's responsibility to poll for updates using"

## GetTask reply task TASK_STATE_WORKING

Still `WORKING`. Nothing has changed, and nothing will until the task is canceled.
`spec:specification/a2a.proto` "Indicates that a task is actively being processed by the agent."

## CancelTask request A2A-Version=1.0

Step 8. It names the task and nothing else.
`spec:docs/specification.md` "The server will attempt to cancel the task, but success is not guaranteed"

## CancelTask reply task TASK_STATE_CANCELED

The task, after the cancel. `CANCELED` is one of the four ends.
`spec:specification/a2a.proto` "Indicates that a task was canceled before completion. This is a terminal state."

## ListTasks request A2A-Version=1.0

Step 9. `params.contextId` keeps only the tasks of one conversation.
`spec:specification/a2a.proto` "Filter tasks by context ID to get tasks from a specific conversation or session."

## ListTasks reply tasks 2

Two tasks, the last updated first, without their artifacts. `totalSize` counts all that match.
`spec:docs/specification.md` "Tasks MUST be sorted by last update time in descending order."
`spec:docs/specification.md` "the artifacts field MUST be omitted entirely"

## SendMessage request A2A-Version=1.0 #6

Step 10. A message to the task that step 4 completed.
`spec:specification/a2a.proto` "Optional. The task id of the message. If set, the message will be associated with the given task."

## SendMessage reply error -32004

`UnsupportedOperationError`: a task in a terminal state takes no more messages.
`spec:docs/specification.md` "| `UnsupportedOperationError` | `-32004` |"
