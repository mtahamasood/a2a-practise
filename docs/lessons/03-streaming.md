# Lesson 03: streaming

## Goal

Get a task's changes as they happen, lose the connection on purpose, come back, and read the trace.
This goes on from [lesson 02](02-task-lifecycle.md). The words *task*, *state* and *artifact* mean
what they meant there.

In lessons 01 and 02 each request got one JSON reply. Some work takes long, or makes its result piece
by piece. A *stream* is one HTTP reply that the server keeps open and writes to bit by bit. An *event*
is one of those bits: here, one piece of JSON. A *snapshot* is a copy of the whole task as it is at
one moment.

Over JSON-RPC, which you use here, A2A sends a stream in the form called *Server-Sent Events* (SSE).
Over gRPC, another way of carrying A2A, it uses gRPC's own streams:
`spec:docs/specification.md` "gRPC streaming uses server streaming RPCs for real-time updates."

Two methods have a stream as their reply. `SendStreamingMessage` sends a message, as `SendMessage`
does, and asks for a stream. `SubscribeToTask` asks for a stream of a task that exists.

`lab-stream` is a habit of this test agent: a message whose `messageId` starts with it makes the agent
build an artifact in three pieces. It waits before the second piece and before the third, and each
`lab-next` message lets it make one more. After the third piece the task is completed. The agent waits
in the same way while a client still listens, so its wait has nothing to do with the connection. It is
also a habit of this agent that `lab-next` answers only once its step is saved.

## Predict

You will send these requests:

1. `SendStreamingMessage`: a message whose task makes one artifact and ends.
2. `SendStreamingMessage`: a `lab-stream` message. You leave after the first piece.
3. `SendMessage`: a `lab-next` message for the task of step 2.
4. `SubscribeToTask` on that task, and one more `lab-next` once the stream has begun.
5. `GetTask` on that task.
6. `SubscribeToTask` on that task again.

Write your answers down before you run anything.

- **predict-first**: What is the first event of step 1's stream?
- **predict-leave**: The client leaves in step 2. Does that cancel the task?
- **predict-missed**: A piece is made in step 3, while nobody listens. In step 4, is it lost, sent
  again as an event, or part of the snapshot?
- **predict-parts**: How many artifacts, and how many parts, does step 5 show?
- **predict-again**: What does step 6 return?

## Run

You need the same setup and two terminals at the repo root, as in [lesson 01](01-first-message.md).
Type the commands in `bash`: step 2 needs it.
This command starts the tap and, behind it, the agent. Run it in the first terminal and leave it
running. Type everything else in the second terminal.

<!-- run: background -->
```sh
.venv/bin/python -m labtap --port 9998 --agent --trace runs/lesson-03.jsonl
```

<!-- expect -->
```text
ready http://127.0.0.1:9998
```

Before a client asks for a stream, it looks for `streaming: true` on the agent card:
`spec:docs/topics/streaming-and-async.md` "The A2A Server must indicate its support for streaming by setting `capabilities.streaming: true` in its Agent Card."
This agent's card says it, as you saw in lesson 01.

Every request has the header `A2A-Version: 1.0`. For a stream, `curl` also gets `-N`, which tells it
to print each thing as it comes and to keep nothing back.

To repeat a step, or after a mistake, stop the tap, start it again and go on from step 1. An extra
call shifts the numbered notes.

### Step 1: a stream from start to end

`-w` prints one more line at the end: the HTTP status and the reply's `Content-Type`.

<!-- run -->
```sh
curl -sSN -w '\nHTTP %{http_code} %{content_type}\n' http://127.0.0.1:9998/ \
  -H 'Content-Type: application/json' -H 'A2A-Version: 1.0' \
  -d '{"jsonrpc":"2.0","id":1,"method":"SendStreamingMessage","params":{"message":
       {"role":"ROLE_USER","messageId":"tck-stream-artifact-text-1","parts":[{"text":"hello"}]}}}'
```

<!-- expect -->
```text
data: {"result": {"task": {"id": "…", "contextId": "…", "status": {"state": "TASK_STATE_SUBMITTED"}, "history": [{"messageId": "tck-stream-artifact-text-1", …}]}}, "id": 1, "jsonrpc": "2.0"}

data: {"result": {"statusUpdate": {"taskId": "…", "contextId": "…", "status": {"state": "TASK_STATE_WORKING", …}}}, "id": 1, "jsonrpc": "2.0"}

data: {"result": {"artifactUpdate": {"taskId": "…", "contextId": "…", "artifact": {"artifactId": "…", "parts": [{"text": "Streamed text content"}]}}}, "id": 1, "jsonrpc": "2.0"}

data: {"result": {"statusUpdate": {"taskId": "…", "contextId": "…", "status": {"state": "TASK_STATE_COMPLETED", …}}}, "id": 1, "jsonrpc": "2.0"}


HTTP 200 text/event-stream; charset=utf-8
```

This is **one** reply to **one** request. What makes it a stream is its header
`Content-Type: text/event-stream`:
`spec:docs/specification.md` "HTTP 200 with `Content-Type: text/event-stream`".
The header comes before the first event, so a client looks at it to know how to read the reply.

Each event here is one line that starts with `data:`, and an empty line ends it. After `data:` comes
a whole JSON-RPC reply, with the `id` of your request:
`spec:docs/topics/streaming-and-async.md` "Each event's `data` field contains a JSON-RPC 2.0 Response object".

The `result` of each event has one key, which says what kind of event it is.
`task` is a whole task. `statusUpdate` says that the status changed. `artifactUpdate` brings an
artifact, or a piece of one.

`SUBMITTED` is a state that lesson 02 could not show you:
`spec:specification/a2a.proto` "Indicates that a task has been successfully submitted and acknowledged."
A stream shows it because it sends each change.

After `COMPLETED` the agent closed the reply:
`spec:docs/specification.md` "The stream MUST close when the task reaches a terminal state".

### Step 2: leave in the middle

The next block prints lines up to the first `artifactUpdate`, and then ends `curl`.
`sed -u '/artifactUpdate/q'` copies lines and quits after the first one that holds that word.
`<(exec curl …)` runs `curl` on the side and gives its output to `sed` to read. `kill $!` ends that
`curl`, and `wait` waits until it has gone.

Pressing Ctrl-C by hand does the same as this block. But this agent writes an empty comment, a line
that starts with `: ping`, after 15 s without an event. In SSE a line that starts with `:` is a
comment: it is no event, and a client skips it. The trace gets one more frame for it, which the viewer
labels `event no data`, and that shifts the numbered notes.

<!-- run -->
```sh
sed -u '/artifactUpdate/q' <(exec curl -sSN http://127.0.0.1:9998/ \
  -H 'Content-Type: application/json' -H 'A2A-Version: 1.0' \
  -d '{"jsonrpc":"2.0","id":2,"method":"SendStreamingMessage","params":{"message":
       {"role":"ROLE_USER","messageId":"lab-stream-1","parts":[{"text":"hello"}]}}}')
kill $!; wait $! || true
```

<!-- expect -->
```text
data: {"result": {"task": {"id": "…", "contextId": "…", "status": {"state": "TASK_STATE_SUBMITTED"}, "history": [{"messageId": "lab-stream-1", …}]}}, "id": 2, "jsonrpc": "2.0"}

data: {"result": {"statusUpdate": {"taskId": "…", "contextId": "…", "status": {"state": "TASK_STATE_WORKING", …}}}, "id": 2, "jsonrpc": "2.0"}

data: {"result": {"artifactUpdate": {"taskId": "…", "contextId": "…", "artifact": {"artifactId": "answer", "parts": [{"text": "Paris "}]}}}, "id": 2, "jsonrpc": "2.0"}
```

You have lost the connection, as a client does when a network fails. The artifact `answer` has one
piece so far. No line says that the artifact or the task is finished.

These events have no `id:` line. SSE has its own way to resume a lost stream: the client sends back
the last `id:` it got, in a header called `Last-Event-ID`. Here there is no `id:` to send.

### Step 3: send `lab-next`

`referenceTaskIds` is a field of a message that names other tasks:
`spec:specification/a2a.proto` "A list of task IDs that this message references for additional context."
What an agent does with it is the agent's business. That this one takes a step in the named task is a
habit of this test agent. `lab-next` is not part of A2A.

The task's id is new on every run. A real client takes it from the stream's events and keeps it,
because it needs the id to come back. The blocks here read it from the trace instead, with
`labtap.value`, as in lesson 02.

<!-- run -->
```sh
TASK=$(.venv/bin/python -m labtap.value runs/lesson-03.jsonl \
  'SendStreamingMessage event artifactUpdate' /result/artifactUpdate/taskId) &&
curl -sS -w '\nHTTP %{http_code}\n' http://127.0.0.1:9998/ \
  -H 'Content-Type: application/json' -H 'A2A-Version: 1.0' \
  -d @- <<EOF
{"jsonrpc":"2.0","id":3,"method":"SendMessage","params":{"message":
 {"role":"ROLE_USER","messageId":"lab-next-1","referenceTaskIds":["$TASK"],"parts":[{"text":"go on"}]}}}
EOF
```

<!-- expect -->
```text
{"result":{"message":{"messageId":"…","contextId":"…","role":"ROLE_AGENT","parts":[{"text":"One step further."}]}},"id":3,"jsonrpc":"2.0"}
HTTP 200
```

The answer is a Message, with no task of its own. The task of step 2 went on, although no client
listens to it. A drop does not pause a task, and a real agent does not wait for anyone to listen.

### Step 4: come back

This block has three parts.

1. `curl` asks for the stream, and `sed` prints it up to the snapshot: the first line with `"task":`.
2. A second `curl` sends `lab-next-2`, and `> /dev/null` throws its reply away. The trace keeps it.
3. `cat` prints the rest of the stream.

If you left step 3 out, this block does not come back, because the agent waits for one more message.
After 15 s you see the `: ping` comment of step 2. Press Ctrl-C, start the tap again, and go on from step 1.

<!-- run -->
```sh
TASK=$(.venv/bin/python -m labtap.value runs/lesson-03.jsonl \
  'SendStreamingMessage event artifactUpdate' /result/artifactUpdate/taskId) &&
curl -sSN http://127.0.0.1:9998/ \
  -H 'Content-Type: application/json' -H 'A2A-Version: 1.0' \
  -d '{"jsonrpc":"2.0","id":4,"method":"SubscribeToTask","params":{"id":"'$TASK'"}}' |
{
  sed -u '/"task":/q'
  curl -sS http://127.0.0.1:9998/ \
    -H 'Content-Type: application/json' -H 'A2A-Version: 1.0' \
    -d '{"jsonrpc":"2.0","id":5,"method":"SendMessage","params":{"message":
         {"role":"ROLE_USER","messageId":"lab-next-2","referenceTaskIds":["'$TASK'"],
          "parts":[{"text":"go on"}]}}}' > /dev/null
  cat
}
```

<!-- expect -->
```text
data: {"result": {"task": {"id": "…", "contextId": "…", "status": {"state": "TASK_STATE_WORKING", …}, "artifacts": [{"artifactId": "answer", "parts": [{"text": "Paris "}, {"text": "is the "}]}], "history": […]}}, "id": 4, "jsonrpc": "2.0"}

data: {"result": {"artifactUpdate": {"taskId": "…", "contextId": "…", "artifact": {"artifactId": "answer", "parts": [{"text": "capital."}]}, "append": true, "lastChunk": true}}, "id": 4, "jsonrpc": "2.0"}

data: {"result": {"statusUpdate": {"taskId": "…", "contextId": "…", "status": {"state": "TASK_STATE_COMPLETED", …}}}, "id": 4, "jsonrpc": "2.0"}

```

The stream began with the snapshot:
`spec:docs/specification.md` "MUST return a `Task` object as the first event in the stream".
After a drop **nothing is sent again**. The snapshot is the task as it is now, so an artifact that grew
meanwhile is whole in it. Then come only the events for what happens from now on.
If the task had ended while you were away, `SubscribeToTask` would return the error of step 6 instead,
`-32004`, and `GetTask` would give you the task with its whole result.

So put the snapshot in place of what you have, and do not add the two together. And do not send your
first message again to come back. With no `taskId` it starts a second task, which makes everything from
the first piece on, while the first task stays as it is. This agent does that even if the `messageId`
is the same.

A status *message* is the note that can travel with a change of state. One that was sent while you
were away may be lost:
`spec:docs/specification.md` "MAY not receive all status update messages if the client is disconnected".

`append` adds *parts* to the artifact with that `artifactId`:
`spec:specification/a2a.proto` "If true, the content of this artifact should be appended to a previously".
The client gets three parts and joins the text itself. `lastChunk` ends the artifact, not the task:
the task ended with the event after it. Do not wait for `lastChunk`: the artifact of step 1 was
complete without it. The end of the task is the sure sign.

`SubscribeToTask` takes any task that has not ended:
`spec:docs/specification.md` "can be used with any task that is not in a terminal state".
An agent may serve more than one stream of a task at a time:
`spec:docs/specification.md` "An agent MAY serve multiple concurrent streams".
From the moment it opens, each gets the same events as the others:
`spec:docs/specification.md` "Each stream MUST receive the same events in the same order".
Leaving one does not touch the others:
`spec:docs/specification.md` "Closing one stream MUST NOT affect other active streams for the same task".
The events are the same. The moment at which each stream ends need not be.

On this agent, a stream from `SubscribeToTask` stays open while the task waits for input. It does not
matter which client then answers, or cancels the task. A message that another client sends is no event
of its own here: the stream shows what the agent does with it, from `WORKING` to the end of the task,
and `GetTask` shows the message itself in `history`. If any client cancels the task, each open stream gets
a `statusUpdate` with `CANCELED` and ends.

### Step 5: fetch the task

`GetTask` shows what the pieces add up to.

<!-- run -->
```sh
TASK=$(.venv/bin/python -m labtap.value runs/lesson-03.jsonl \
  'SendStreamingMessage event artifactUpdate' /result/artifactUpdate/taskId) &&
curl -sS -w '\nHTTP %{http_code}\n' http://127.0.0.1:9998/ \
  -H 'Content-Type: application/json' -H 'A2A-Version: 1.0' \
  -d @- <<EOF
{"jsonrpc":"2.0","id":6,"method":"GetTask","params":{"id":"$TASK"}}
EOF
```

<!-- expect -->
```text
{"result":{"id":"…","contextId":"…","status":{"state":"TASK_STATE_COMPLETED",…},"artifacts":[{"artifactId":"answer","parts":[{"text":"Paris "},{"text":"is the "},{"text":"capital."}]}],"history":[…]},"id":6,"jsonrpc":"2.0"}
HTTP 200
```

The task is `COMPLETED`, and it holds one artifact with three parts. The end of a stream and the end
of a task are two things. A client that leaves does not stop the task.

### Step 6: subscribe once more

<!-- run -->
```sh
TASK=$(.venv/bin/python -m labtap.value runs/lesson-03.jsonl \
  'SendStreamingMessage event artifactUpdate' /result/artifactUpdate/taskId) &&
curl -sSN -w '\nHTTP %{http_code} %{content_type}\n' http://127.0.0.1:9998/ \
  -H 'Content-Type: application/json' -H 'A2A-Version: 1.0' \
  -d '{"jsonrpc":"2.0","id":7,"method":"SubscribeToTask","params":{"id":"'$TASK'"}}'
```

<!-- expect -->
```text
{"error":{"code":-32004,"message":"…","data":[{"@type":"type.googleapis.com/google.rpc.ErrorInfo","reason":"UNSUPPORTED_OPERATION","domain":"a2a-protocol.org","metadata":{}}]},"id":7,"jsonrpc":"2.0"}
HTTP 200 application/json
```

No `data:` line and no stream: the header says `application/json`. Error -32004 is
`UnsupportedOperationError`:
`spec:docs/specification.md` "| `UnsupportedOperationError` | `-32004` |".
The agent is right. The specification lists this error for `SubscribeToTask`:
`spec:docs/specification.md` "The operation is attempted on a task that is in a terminal state".

### When a stream ends

A stream can end for more than one reason, so a client looks at the task's last state.

| The task | What the client does |
| --- | --- |
| has ended (`COMPLETED`, `FAILED`, `CANCELED`, `REJECTED`) | nothing more: it is done |
| waits for input | answers it |
| waits for authentication (`AUTH_REQUIRED`) | provides it |
| is in any other state | subscribes again; if that returns `-32004`, the task has ended, and `GetTask` fetches the result |

After a drop, the last state that you saw may be old. That is why the last row ends with `GetTask`.

No lesson so far shows `AUTH_REQUIRED`. A later part of this lab (phase 5) does:
`spec:specification/a2a.proto` "Indicates that authentication is required to proceed. This is an interrupted state."

This agent ends the stream of a `SendStreamingMessage` when its work on that message is done, also
when the task then only waits. Experiment 2 shows it. That says nothing about a stream from
`SubscribeToTask`. The specification ends that one when the task ends:
`spec:docs/specification.md` "The stream MUST terminate when the task reaches a terminal state".

## Read the trace

The tap kept everything, one *frame* for each request, reply, start or end of a stream, and event. It
wrote them down in the order in which they came. Here are the last ten:

<!-- run -->
```sh
.venv/bin/python -m labtap.show runs/lesson-03.jsonl | tail -n 10
```

<!-- expect -->
```text
…  SubscribeToTask event task TASK_STATE_WORKING  …  conn 3
…
…  GetTask reply task TASK_STATE_COMPLETED  …  conn 5
…  SubscribeToTask request A2A-Version=1.0  …  conn 6
…  SubscribeToTask reply error -32004  …  conn 6
```

`conn` is the number of the TCP connection, from 0. In your output, look at the lines that are
hidden here: connection 3 is the stream of step 4, and connection 4 is `lab-next-2`, and their frames
are mixed. The protocol fixes the order of the events inside one stream:
`spec:docs/specification.md` "All implementations MUST deliver events in the order they were generated."
It fixes no order between two connections. In one run the reply to `lab-next-2` comes before the end
of the stream, and in another it may come after.

So the next view, `--by-connection`, puts the frames of one connection together, then those of the
next. Apart from times, sizes and ids, it prints the same on every run. In this view `lab-next-2` stands *below* the piece that
it let go, although you sent it first. The `ms` column, which counts milliseconds, and the plain
view above show the real order of this run, which may differ in the next.

The notes file has a note for each frame, numbered as in this view.

<!-- run -->
```sh
.venv/bin/python -m labtap.show --by-connection --notes docs/walkthrough/03-streaming.md runs/lesson-03.jsonl
```

<!-- expect -->
```text
  1  … ms  client  SendStreamingMessage request A2A-Version=1.0                      174 B  conn 0
      Step 1. The same `params` as `SendMessage`. Only the method asks for a stream.
      `spec:docs/specification.md` "Sends a message and subscribes to real-time updates via Server-Sent Events."
  2  … ms  agent   SendStreamingMessage stream start                                   0 B  conn 0
      The reply's status line and headers, before any event. The reply stays open from here on.
      `spec:docs/topics/streaming-and-async.md` "This HTTP connection remains open for the server to push events to the client."
  3  … ms  agent   SendStreamingMessage event task TASK_STATE_SUBMITTED              405 B  conn 0
      The first event is the task itself, as it was when it was made.
      `spec:docs/specification.md` "the stream MUST begin with the Task object"
  4  … ms  agent   SendStreamingMessage event statusUpdate TASK_STATE_WORKING  … B  conn 0
      A `statusUpdate` holds the task's new status, not the whole task.
      `spec:specification/a2a.proto` "An event sent by the agent to notify the client of a change in a task's status."
  5  … ms  agent   SendStreamingMessage event artifactUpdate                         276 B  conn 0
      The result, sent as an event of its own. Here it comes in one piece.
      `spec:specification/a2a.proto` "A task delta where an artifact has been generated."
  6  … ms  agent   SendStreamingMessage event statusUpdate TASK_STATE_COMPLETED  … B  conn 0
      The task has ended.
      `spec:specification/a2a.proto` "Indicates that a task has finished successfully. This is a terminal state."
  7  … ms  agent   SendStreamingMessage stream end                                     0 B  conn 0
      The agent closed the reply. The task had ended, so the stream had to.
      `spec:docs/specification.md` "The stream MUST close when the task reaches a terminal state"
  8  … ms  client  SendStreamingMessage request A2A-Version=1.0                      160 B  conn 1
      Step 2. The start of the `messageId` makes this test agent send its artifact piece by piece.
      `lab:labagent/executor.py` "await self._stream(context, updater, event_queue, task_id)"
  9  … ms  agent   SendStreamingMessage stream start                                   0 B  conn 1
      A second reply is open, on a connection of its own.
      `spec:docs/specification.md` "The operation MUST establish a streaming connection for real-time updates."
 10  … ms  agent   SendStreamingMessage event task TASK_STATE_SUBMITTED              391 B  conn 1
      A new task. Its `id` is what you need to find it again.
      `spec:specification/a2a.proto` "Indicates that a task has been successfully submitted and acknowledged."
 11  … ms  agent   SendStreamingMessage event statusUpdate TASK_STATE_WORKING  … B  conn 1
      The agent is busy with it.
      `spec:specification/a2a.proto` "Indicates that a task is actively being processed by the agent."
 12  … ms  agent   SendStreamingMessage event artifactUpdate                         231 B  conn 1
      The first piece: one part of the artifact `answer`, with no `append` and no `lastChunk`.
      `lab:labagent/executor.py` "which it sends piece by piece."
 13  … ms  agent   SendStreamingMessage stream cut by client                           0 B  conn 1
      Not a message. The tap saw that `curl` closed the connection before the agent had ended the reply.
      No request to cancel went with it.
      `spec:docs/specification.md` "The task lifecycle is independent of any individual stream's lifecycle"
 14  … ms  client  SendMessage request A2A-Version=1.0                               202 B  conn 2
      Step 3. `referenceTaskIds` names the task of step 2. This message is not part of that task.
      `spec:specification/a2a.proto` "A list of task IDs that this message references for additional context."
 15  … ms  agent   SendMessage reply message                                         208 B  conn 2
      A direct answer, sent once the second piece was saved. No open stream of yours carried that piece.
      `lab:labagent/executor.py` "await saved(lambda task: _parts(task) >= 2)"
 16  … ms  client  SubscribeToTask request A2A-Version=1.0                           106 B  conn 3
      Step 4. It names the task by its `id`, and asks for a stream.
      `spec:docs/specification.md` "Establishes a streaming connection to receive updates for an existing task."
 17  … ms  agent   SubscribeToTask stream start                                        0 B  conn 3
      A new reply, open again.
      `spec:docs/topics/streaming-and-async.md` "the client is able to attempt to reconnect to the stream using the `SubscribeToTask` RPC method"
 18  … ms  agent   SubscribeToTask event task TASK_STATE_WORKING  … B  conn 3
      The snapshot: the task as it is now. Its artifact holds two parts, the one you got and the one you
      did not.
      `spec:docs/specification.md` "MUST return a `Task` object as the first event in the stream"
 19  … ms  agent   SubscribeToTask event artifactUpdate                              268 B  conn 3
      The third piece, made after you came back. `append` adds it to the artifact `answer`, and
      `lastChunk` says that the artifact is complete.
      `spec:specification/a2a.proto` "If true, this is the final chunk of the artifact."
 20  … ms  agent   SubscribeToTask event statusUpdate TASK_STATE_COMPLETED  … B  conn 3
      The end of the task, told to the stream that is open now.
      `spec:docs/specification.md` "Events MUST be broadcast to all active streams for that task"
 21  … ms  agent   SubscribeToTask stream end                                          0 B  conn 3
      The agent closed the reply, because the task ended.
      `spec:docs/specification.md` "The stream MUST terminate when the task reaches a terminal state"
 22  … ms  client  SendMessage request A2A-Version=1.0                               222 B  conn 4
      The second `lab-next` of step 4. You sent it after the snapshot had come. It stands below the
      piece it let go, because this view keeps each connection together.
      Inside one stream the order is fixed; between two it is not.
      `spec:docs/specification.md` "All implementations MUST deliver events in the order they were generated."
 23  … ms  agent   SendMessage reply message                                         208 B  conn 4
      The answer to `lab-next-2`. Your terminal did not show it, but the tap kept it.
      `lab:labagent/executor.py` "return any(await asyncio.gather(*steps))"
 24  … ms  client  GetTask request A2A-Version=1.0                                    98 B  conn 5
      Step 5. Not a stream: one request, one JSON reply.
      `spec:specification/a2a.proto` "The resource ID of the task to retrieve."
 25  … ms  agent   GetTask reply task TASK_STATE_COMPLETED  … B  conn 5
      The task holds one artifact with all three parts, the pieces in the order they were made.
      `spec:specification/a2a.proto` "A set of output artifacts for a `Task`."
 26  … ms  client  SubscribeToTask request A2A-Version=1.0                           106 B  conn 6
      Step 6. The same method as step 4, for the same task.
      `spec:docs/specification.md` "can be used with any task that is not in a terminal state"
 27  … ms  agent   SubscribeToTask reply error -32004                                282 B  conn 6
      An ordinary JSON reply, with no stream. The task has ended.
      `spec:docs/specification.md` "The operation is attempted on a task that is in a terminal state"
frames: 27; without a note: 0; notes not used: none
```

The same frames as a sequence diagram. Read it from top to bottom inside one connection. Between two
connections it does not show what came first.

<!-- run -->
```sh
.venv/bin/python -m labtap.show --by-connection --mermaid runs/lesson-03.jsonl
```

<!-- expect -->
```mermaid
sequenceDiagram
    Note over Client,Agent: connection 0
    Client->>Agent: SendStreamingMessage request A2A-Version=1.0
    Agent->>Client: SendStreamingMessage stream start
    Agent->>Client: SendStreamingMessage event task TASK_STATE_SUBMITTED
    Agent->>Client: SendStreamingMessage event statusUpdate TASK_STATE_WORKING
    Agent->>Client: SendStreamingMessage event artifactUpdate
    Agent->>Client: SendStreamingMessage event statusUpdate TASK_STATE_COMPLETED
    Agent->>Client: SendStreamingMessage stream end
    Note over Client,Agent: connection 1
    Client->>Agent: SendStreamingMessage request A2A-Version=1.0
    Agent->>Client: SendStreamingMessage stream start
    Agent->>Client: SendStreamingMessage event task TASK_STATE_SUBMITTED
    Agent->>Client: SendStreamingMessage event statusUpdate TASK_STATE_WORKING
    Agent->>Client: SendStreamingMessage event artifactUpdate
    Agent->>Client: SendStreamingMessage stream cut by client
    Note over Client,Agent: connection 2
    Client->>Agent: SendMessage request A2A-Version=1.0
    Agent->>Client: SendMessage reply message
    Note over Client,Agent: connection 3
    Client->>Agent: SubscribeToTask request A2A-Version=1.0
    Agent->>Client: SubscribeToTask stream start
    Agent->>Client: SubscribeToTask event task TASK_STATE_WORKING
    Agent->>Client: SubscribeToTask event artifactUpdate
    Agent->>Client: SubscribeToTask event statusUpdate TASK_STATE_COMPLETED
    Agent->>Client: SubscribeToTask stream end
    Note over Client,Agent: connection 4
    Client->>Agent: SendMessage request A2A-Version=1.0
    Agent->>Client: SendMessage reply message
    Note over Client,Agent: connection 5
    Client->>Agent: GetTask request A2A-Version=1.0
    Agent->>Client: GetTask reply task TASK_STATE_COMPLETED
    Note over Client,Agent: connection 6
    Client->>Agent: SubscribeToTask request A2A-Version=1.0
    Agent->>Client: SubscribeToTask reply error -32004
```

`labtap.check`, as in lesson 01:

<!-- run -->
```sh
.venv/bin/python -m labtap.check runs/lesson-03.jsonl
```

<!-- expect -->
```text
check: ok
```

`labtap.schema`, as in lesson 02, compares every frame with the protocol's definition. It numbers the
frames as the plain view does. It also passes the stream that you left, because each event in it was
complete.

<!-- run -->
```sh
.venv/bin/python -m labtap.schema runs/lesson-03.jsonl
```

<!-- expect -->
```text
schema: ok (27 frames)
```

## Read the source

* A stream event holds one of four things: `spec:specification/a2a.proto` "A wrapper object used in streaming operations to encapsulate different types of response data."
* The two methods: `spec:specification/a2a.proto` "rpc SendStreamingMessage(SendMessageRequest) returns (stream StreamResponse)"
  and `spec:specification/a2a.proto` "rpc SubscribeToTask(SubscribeToTaskRequest) returns (stream StreamResponse)".

What the test agent does:

* the three pieces: `lab:labagent/executor.py` "which it sends piece by piece."
* `lab-next` waits for the step: `lab:labagent/executor.py` "return any(await asyncio.gather(*steps))"
* "saved" means that the task store has the change: `lab:labagent/store.py` "class LabStore(InMemoryTaskStore):"

## Experiments

Leave the first tap running. Open one more terminal at the repo root and start a second tap
there, on port 9997, with an agent of its own. Type the `curl` commands in the second terminal.

<!-- run: background -->
```sh
.venv/bin/python -m labtap --port 9997 --agent --trace runs/lesson-03-experiments.jsonl
```

<!-- expect -->
```text
ready http://127.0.0.1:9997
```

### A stream without a task

Send the direct-answer message of lesson 02 and ask for a stream:

<!-- run -->
```sh
curl -sSN http://127.0.0.1:9997/ \
  -H 'Content-Type: application/json' -H 'A2A-Version: 1.0' \
  -d '{"jsonrpc":"2.0","id":1,"method":"SendStreamingMessage","params":{"message":
       {"role":"ROLE_USER","messageId":"lab-message-1","parts":[{"text":"hello"}]}}}'
```

<!-- expect -->
```text
data: {"result": {"message": {…"parts": [{"text": "A direct answer, with no task."}]}}, "id": 1, "jsonrpc": "2.0"}

```

One `message` event, and the stream ends. That is what the specification asks for:
`spec:docs/specification.md` "the stream MUST contain exactly one `Message` object and then close immediately".

### A stream that ends while the task waits

<!-- run -->
```sh
curl -sSN http://127.0.0.1:9997/ \
  -H 'Content-Type: application/json' -H 'A2A-Version: 1.0' \
  -d '{"jsonrpc":"2.0","id":2,"method":"SendStreamingMessage","params":{"message":
       {"role":"ROLE_USER","messageId":"lab-ask-1","parts":[{"text":"hello"}]}}}'
```

<!-- expect -->
```text
data: {"result": {"task": {…"status": {"state": "TASK_STATE_SUBMITTED"}, …}}, "id": 2, "jsonrpc": "2.0"}

data: {"result": {"statusUpdate": {…"status": {"state": "TASK_STATE_INPUT_REQUIRED", …}}}, "id": 2, "jsonrpc": "2.0"}

```

The stream ended, and the task has not. It waits for your answer. The specification does not say this
the same way in every place. The section on streaming messages names only the four ends of a task:
`spec:docs/specification.md` "The stream MUST close when the task reaches a terminal state".
The section on the HTTP+JSON binding (11.7), another way of carrying A2A than the JSON-RPC that you
use here, also names an *interrupted* state:
`spec:docs/specification.md` "until the task reaches a terminal or interrupted state, at which point the stream closes".
The section on JSON-RPC (9.4.2) says nothing about when a stream closes. The guide to streaming, which
is not the specification, says the same as 11.7:
`spec:docs/topics/streaming-and-async.md` "When a task reaches a terminal or interrupted state".
This agent was seen to close it.

### An error in the middle

<!-- run -->
```sh
curl -sSN -w '\nHTTP %{http_code} %{content_type}\n' http://127.0.0.1:9997/ \
  -H 'Content-Type: application/json' -H 'A2A-Version: 1.0' \
  -d '{"jsonrpc":"2.0","id":3,"method":"SendStreamingMessage","params":{"message":
       {"role":"ROLE_USER","messageId":"tck-stream-artifact-chunked-1","parts":[{"text":"hello"}]}}}'
```

<!-- expect -->
```text
data: {"result": {"task": {…"status": {"state": "TASK_STATE_SUBMITTED"}, …}}, "id": 3, "jsonrpc": "2.0"}

data: {"result": {"statusUpdate": {…"status": {"state": "TASK_STATE_WORKING", …}}}, "id": 3, "jsonrpc": "2.0"}

event: error
data: {"error": {"code": -32006, …}, "id": 3, "jsonrpc": "2.0"}


HTTP 200 text/event-stream; charset=utf-8
```

The line `event: error` gives the event a name, which is part of SSE. This agent adds it, and A2A does
not ask for it, so a client looks into the JSON. The third event is an error, `-32006`:
`spec:docs/specification.md` "| `InvalidAgentResponseError` | `-32006` |".
HTTP said 200 long before, when the stream began, and it cannot take that back. So a client must look
for an `error` in every event.

The test agent is at fault here. Its *first* piece of the artifact has `append`, with no earlier
piece to add it to: `tck:sut/a2a-python/sut_agent.py` ")], append=True)".

Press Ctrl-C in the terminal of this second tap.

## Check yourself

- **check-finished**: A client stops reading step 4's stream at the event that says the artifact is
  finished. Does it know that the task is completed?
- **check-whole**: A client has only step 4's stream. How does it get the whole text?

This command prints each question of the lesson, its answer, and the value in your own trace, as in
[lesson 01](01-first-message.md). Here `…` hides the answers, so that you can try first.

<!-- run -->
```sh
.venv/bin/python -m labtap.answers docs/lessons/03-streaming.answers.json runs/lesson-03.jsonl
```

<!-- expect -->
```text
predict-first: …
…
    in your trace: …
```

Now press Ctrl-C in the first terminal to stop the tap. Do this before you run `scripts/gate.sh`:
the gate runs the lessons, needs ports 9996-9998, and replaces `runs/lesson-01.jsonl`,
`runs/lesson-01-bypass.jsonl`, `runs/lesson-02.jsonl`, `runs/lesson-02-experiments.jsonl`,
`runs/lesson-03.jsonl` and `runs/lesson-03-experiments.jsonl`.
