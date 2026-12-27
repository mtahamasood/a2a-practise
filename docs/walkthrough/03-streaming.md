# Lesson 03: notes on each frame

`python -m labtap.show --by-connection --notes` prints `## <label> #<n>` under the n-th frame with
that label in this view, and `## <label>` under the first one that has no note of its own.
For what `spec:` and the other citation prefixes mean, see Step 2 of `docs/lessons/01-first-message.md`.

## SendStreamingMessage request A2A-Version=1.0 #1

Step 1. The same `params` as `SendMessage`. Only the method asks for a stream.
`spec:docs/specification.md` "Sends a message and subscribes to real-time updates via Server-Sent Events."

## SendStreamingMessage stream start #1

The reply's status line and headers, before any event. The reply stays open from here on.
`spec:docs/topics/streaming-and-async.md` "This HTTP connection remains open for the server to push events to the client."

## SendStreamingMessage event task TASK_STATE_SUBMITTED #1

The first event is the task itself, as it was when it was made.
`spec:docs/specification.md` "the stream MUST begin with the Task object"

## SendStreamingMessage event statusUpdate TASK_STATE_WORKING #1

A `statusUpdate` holds the task's new status, not the whole task.
`spec:specification/a2a.proto` "An event sent by the agent to notify the client of a change in a task's status."

## SendStreamingMessage event artifactUpdate #1

The result, sent as an event of its own. Here it comes in one piece.
`spec:specification/a2a.proto` "A task delta where an artifact has been generated."

## SendStreamingMessage event statusUpdate TASK_STATE_COMPLETED

The task has ended.
`spec:specification/a2a.proto` "Indicates that a task has finished successfully. This is a terminal state."

## SendStreamingMessage stream end

The agent closed the reply. The task had ended, so the stream had to.
`spec:docs/specification.md` "The stream MUST close when the task reaches a terminal state"

## SendStreamingMessage request A2A-Version=1.0 #2

Step 2. The start of the `messageId` makes this test agent send its artifact piece by piece.
`lab:labagent/executor.py` "await self._stream(context, updater, event_queue, task_id)"

## SendStreamingMessage stream start #2

A second reply is open, on a connection of its own.
`spec:docs/specification.md` "The operation MUST establish a streaming connection for real-time updates."

## SendStreamingMessage event task TASK_STATE_SUBMITTED #2

A new task. Its `id` is what you need to find it again.
`spec:specification/a2a.proto` "Indicates that a task has been successfully submitted and acknowledged."

## SendStreamingMessage event statusUpdate TASK_STATE_WORKING #2

The agent is busy with it.
`spec:specification/a2a.proto` "Indicates that a task is actively being processed by the agent."

## SendStreamingMessage event artifactUpdate #2

The first piece: one part of the artifact `answer`, with no `append` and no `lastChunk`.
`lab:labagent/executor.py` "which it sends piece by piece."

## SendStreamingMessage stream cut by client

Not a message. The tap saw that `curl` closed the connection before the agent had ended the reply.
No request to cancel went with it.
`spec:docs/specification.md` "The task lifecycle is independent of any individual stream's lifecycle"

## SendMessage request A2A-Version=1.0 #1

Step 3. `referenceTaskIds` names the task of step 2. This message is not part of that task.
`spec:specification/a2a.proto` "A list of task IDs that this message references for additional context."

## SendMessage reply message #1

A direct answer, sent once the second piece was saved. No open stream of yours carried that piece.
`lab:labagent/executor.py` "await saved(lambda task: _parts(task) >= 2)"

## SubscribeToTask request A2A-Version=1.0 #1

Step 4. It names the task by its `id`, and asks for a stream.
`spec:docs/specification.md` "Establishes a streaming connection to receive updates for an existing task."

## SubscribeToTask stream start

A new reply, open again.
`spec:docs/topics/streaming-and-async.md` "the client is able to attempt to reconnect to the stream using the `SubscribeToTask` RPC method"

## SubscribeToTask event task TASK_STATE_WORKING

The snapshot: the task as it is now. Its artifact holds two parts, the one you got and the one you
did not.
`spec:docs/specification.md` "MUST return a `Task` object as the first event in the stream"

## SubscribeToTask event artifactUpdate

The third piece, made after you came back. `append` adds it to the artifact `answer`, and
`lastChunk` says that the artifact is complete.
`spec:specification/a2a.proto` "If true, this is the final chunk of the artifact."

## SubscribeToTask event statusUpdate TASK_STATE_COMPLETED

The end of the task, told to the stream that is open now.
`spec:docs/specification.md` "Events MUST be broadcast to all active streams for that task"

## SubscribeToTask stream end

The agent closed the reply, because the task ended.
`spec:docs/specification.md` "The stream MUST terminate when the task reaches a terminal state"

## SendMessage request A2A-Version=1.0 #2

The second `lab-next` of step 4. You sent it after the snapshot had come. It stands below the
piece it let go, because this view keeps each connection together.
Inside one stream the order is fixed; between two it is not.
`spec:docs/specification.md` "All implementations MUST deliver events in the order they were generated."

## SendMessage reply message #2

The answer to `lab-next-2`. Your terminal did not show it, but the tap kept it.
`lab:labagent/executor.py` "return any(await asyncio.gather(*steps))"

## GetTask request A2A-Version=1.0

Step 5. Not a stream: one request, one JSON reply.
`spec:specification/a2a.proto` "The resource ID of the task to retrieve."

## GetTask reply task TASK_STATE_COMPLETED

The task holds one artifact with all three parts, the pieces in the order they were made.
`spec:specification/a2a.proto` "A set of output artifacts for a `Task`."

## SubscribeToTask request A2A-Version=1.0 #2

Step 6. The same method as step 4, for the same task.
`spec:docs/specification.md` "can be used with any task that is not in a terminal state"

## SubscribeToTask reply error -32004

An ordinary JSON reply, with no stream. The task has ended.
`spec:docs/specification.md` "The operation is attempted on a task that is in a terminal state"
