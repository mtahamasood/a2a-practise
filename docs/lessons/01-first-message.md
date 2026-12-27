# Lesson 01: the first message

## Goal

Send three requests to an A2A agent with `curl`, then read, frame by frame, what crossed the wire.
A2A is a protocol by which a client program asks an *agent*, a server that does work, for help.
A *JSON-RPC request* is JSON with a `method`, its `params` and an `id`, sent here by HTTP POST.
Its reply has the same `id` and holds one of two things: a `result` or an `error`.
This agent is for testing: the start of the `messageId` you send picks what it does.

## Predict

Four things to know first. The agent's *card* is a JSON file in which it describes itself.
`SendMessage` is the method that gives an agent a message. `A2A-Version` is an HTTP header in which
a client names the protocol version it speaks. A recorder, the *tap*, will listen on
`http://127.0.0.1:9998` and pass everything on to the agent, which has a port of its own.
Write your answers down before you run anything.

- **predict-url**: The agent's card tells a client where to send its messages. Which URL will it name?
- **predict-step-2**: Step 2 sends `SendMessage` with no `A2A-Version` header. Does it succeed?
- **predict-status**: What HTTP status does the reply to step 2 have?
- **predict-step-3**: Step 3 is step 2 with `A2A-Version: 1.0`. What does it return?

## Run

You need the clone set up with `scripts/bootstrap.sh`, and two terminals at the repo root. The first
experiment needs two more.

The *tap* is a small relay. It sits between your `curl` and the agent, passes every byte on
unchanged, and writes each one to a file, the *trace*. This command starts the tap on port
9998 and, behind it, the agent. Run it in the first terminal and leave it running.
If you stop it and start it again, it begins a new trace: go back to step 1.
Type everything else in the second terminal.

<!-- run: background -->
```sh
.venv/bin/python -m labtap --port 9998 --agent --trace runs/lesson-01.jsonl
```

<!-- expect -->
```text
ready http://127.0.0.1:9998
```

### Step 1: fetch the card

The *Agent Card* is a JSON file in which an agent describes itself. `json.tool` only indents it.

<!-- run -->
```sh
curl -sS http://127.0.0.1:9998/.well-known/agent-card.json | .venv/bin/python -m json.tool
```

<!-- expect -->
```text
{
    "name": "a2a-practise reference agent",
    "description": "The A2A TCK's deterministic executor, served for the lab's lessons.",
    "supportedInterfaces": [
        {
            "url": "http://127.0.0.1:9998",
            "protocolBinding": "JSONRPC",
            "protocolVersion": "1.0"
        }
    ],
    "version": "0.0.0",
    "capabilities": {
        "streaming": true,
        "pushNotifications": false
    },
    "defaultInputModes": [
        "text/plain"
    ],
    "defaultOutputModes": [
        "text/plain"
    ],
    "skills": [
        {
            "id": "tck",
            "name": "TCK behaviours",
            "description": "The prefix of the messageId chooses what the agent does.",
            "tags": [
                "tck"
            ]
        }
    ]
}
```

The card's `url` is the tap's port, 9998, so a client that follows the card goes through the tap.

### Step 2: send a message

`SendMessage` is the method that gives an agent a message. `-w` makes `curl` print the HTTP
status after the reply.

<!-- run -->
```sh
curl -sS -w '\nHTTP %{http_code}\n' http://127.0.0.1:9998/ \
  -H 'Content-Type: application/json' \
  -d '{"jsonrpc":"2.0","id":1,"method":"SendMessage","params":{"message":
       {"role":"ROLE_USER","messageId":"tck-complete-task-1","parts":[{"text":"hello"}]}}}'
```

<!-- expect -->
```text
{"error":{"code":-32009,"message":"A2A version '0.3' is not supported by this handler. Expected version '1.0'.","data":[{"@type":"type.googleapis.com/google.rpc.ErrorInfo","reason":"VERSION_NOT_SUPPORTED","domain":"a2a-protocol.org","metadata":{}}]},"id":1,"jsonrpc":"2.0"}
HTTP 200
```

This lesson backs what it says with citations: a file, then words from it in quotes. Search the file
for those words. The prefix says in which folder the path starts:

* `spec:` is `vendor/spec/`, the A2A specification.
* `tck:` is `vendor/tck/`, the conformance kit, which holds the test agent's behaviour.
* `sdk:` is the SDK, the official A2A library for Python (`a2a-sdk`), on which this agent is built.
  `.venv/bin/python -c 'import a2a; print(a2a.__path__[0])'` prints its folder.
* `lab:` is the root of this repo.

`.venv/bin/python -m tools.citations --list` prints the line on which each quote starts now.

The request failed, and the agent did what the specification says. There are two rules:
`spec:docs/specification.md` "Agents MUST interpret empty value as 0.3 version." and
`spec:docs/specification.md` "If the version is not supported by the interface, agents MUST return"
a `VersionNotSupportedError`. This agent offers only 1.0, so error -32009 is right, and its
message shows that it assumed 0.3 (`sdk:utils/version_validator.py`
"return constants.PROTOCOL_VERSION_0_3").

The client made the mistake: `spec:docs/specification.md` "Clients MUST send the `A2A-Version` header with each request".
The same sentence exempts 0.3 clients (`spec:docs/specification.md` "0.3 will be assumed for empty header").
But this request is a 1.0 one: it says `SendMessage`, where 0.3 says `message/send`
(`spec:docs/whats-new-v1.md` "Operation named `message/send`").

The status is 200 because in JSON-RPC the error travels in the body:
`spec:docs/specification.md` "**Error Code**: Mapped to `error.code` (numeric JSON-RPC error code)".
No clause of the specification sets the HTTP status of such a reply; 200 is what the SDK sends. The
specification's table gives this error a code for each way A2A can travel:
`spec:docs/specification.md` "| `VersionNotSupportedError` | `-32009` |". The `400 Bad Request` in
the same row is for the HTTP+JSON way, which this agent does not offer.

### Step 3: say which version you speak

In expected output, `…` stands for what differs between runs.

<!-- run -->
```sh
curl -sS -w '\nHTTP %{http_code}\n' http://127.0.0.1:9998/ \
  -H 'Content-Type: application/json' -H 'A2A-Version: 1.0' \
  -d '{"jsonrpc":"2.0","id":1,"method":"SendMessage","params":{"message":
       {"role":"ROLE_USER","messageId":"tck-complete-task-1","parts":[{"text":"hello"}]}}}'
```

<!-- expect -->
```text
{"result":{"task":{"id":"…","contextId":"…","status":{"state":"TASK_STATE_COMPLETED","message":{"messageId":"…","contextId":"…","taskId":"…","role":"ROLE_AGENT","parts":[{"text":"Hello from TCK"}]},"timestamp":"…"},"history":[{"messageId":"tck-complete-task-1","contextId":"…","taskId":"…","role":"ROLE_USER","parts":[{"text":"hello"}]}]}},"id":1,"jsonrpc":"2.0"}
HTTP 200
```

The reply holds a *task*: the agent's record of one piece of work, here already completed.
The ids and the time are new on every run.

## Read the trace

The tap kept everything. A *frame* is one request or one reply. The viewer prints one line per
frame: number, time since the tap started, sender, label, body size and connection. Under each
line stands a note from `docs/walkthrough/01-first-message.md`.

<!-- run -->
```sh
.venv/bin/python -m labtap.show --notes docs/walkthrough/01-first-message.md runs/lesson-01.jsonl
```

<!-- expect -->
```text
  1  … ms  client  card request                                       0 B  conn 0
      The client asks for the Agent Card, a JSON file that describes the agent.
      This is the well-known path: a client that knows the server's address can look for the card here.
      `spec:docs/specification.md` "**Well-Known URI:** Accessing `https://{server_domain}/.well-known/agent-card.json`"
  2  … ms  agent   card reply HTTP 200                              516 B  conn 0
      The card. `supportedInterfaces` lists where to send messages: a `url`, a binding
      (`JSONRPC`) and a protocol version (`1.0`). If the `url` is not the tap's, messages go round the tap.
      `spec:specification/a2a.proto` "Ordered list of supported interfaces. The first entry is preferred."
  3  … ms  client  SendMessage request no A2A-Version               158 B  conn 1
      A JSON-RPC request: `method` is `SendMessage`, `params.message` holds your message.
      No `A2A-Version` header says which version of the protocol the client speaks.
      `spec:docs/specification.md` "Clients MUST send the `A2A-Version` header with each request"
  4  … ms  agent   SendMessage reply error -32009                   273 B  conn 1
      HTTP 200, with a JSON-RPC `error` in the body. -32009 is `VersionNotSupportedError`.
      The agent read the missing header as version 0.3, as it must, and it offers only 1.0.
      `spec:docs/specification.md` "Agents MUST interpret empty value as 0.3 version."
      `spec:docs/specification.md` "If the version is not supported by the interface, agents MUST return"
      `spec:docs/specification.md` "| `VersionNotSupportedError` | `-32009` |"
  5  … ms  client  SendMessage request A2A-Version=1.0              158 B  conn 2
      The same body as before, plus one header: `A2A-Version: 1.0`.
      `spec:docs/specification.md` "Agents MUST process requests using the semantics of the requested `A2A-Version`"
  6  … ms  agent   SendMessage reply task TASK_STATE_COMPLETED  … B  conn 2
      The `result` holds a `task`, the agent's record of one piece of work. `id` names the task,
      `contextId` groups related ones, `status` says it is done, `history` holds your message.
      `spec:specification/a2a.proto` "The task created or updated by the message."
      `spec:specification/a2a.proto` "`Task` is the core unit of action for A2A."
frames: 6; without a note: 0; notes not used: none
```

Run the same command once more with `--full` before `--notes`. It adds each frame's headers and
body. Find the `A2A-Version` header in frame 5; frame 3 has none.

The same frames as a sequence diagram. GitHub draws the text below as a picture.

<!-- run -->
```sh
.venv/bin/python -m labtap.show --mermaid runs/lesson-01.jsonl
```

<!-- expect -->
```mermaid
sequenceDiagram
    Client->>Agent: card request
    Agent->>Client: card reply HTTP 200
    Client->>Agent: SendMessage request no A2A-Version
    Agent->>Client: SendMessage reply error -32009
    Client->>Agent: SendMessage request A2A-Version=1.0
    Agent->>Client: SendMessage reply task TASK_STATE_COMPLETED
```

Last, check that the trace holds more than the card. A tap that only sees the card fetch looks
fine and records nothing that matters. The first experiment shows how that happens.

<!-- run -->
```sh
.venv/bin/python -m labtap.check runs/lesson-01.jsonl
```

<!-- expect -->
```text
check: ok
```

`check: ok` means that the trace holds at least one message with its reply, and that no card in it
sends clients elsewhere. It cannot tell you that every message went through the tap.

## Read the source

The method and its reply, in the protocol's definition:
`spec:specification/a2a.proto` "rpc SendMessage(SendMessageRequest) returns (SendMessageResponse)".

The JSON-RPC form of a request:
`spec:docs/specification.md` "All JSON-RPC requests **MUST** follow the standard JSON-RPC 2.0 format:".

How the agent picks what to do from your `messageId`:
`tck:sut/a2a-python/sut_agent.py` "if message_id.startswith('tck-complete-task'):".

Where the agent writes the card's `url`:
`lab:labagent/__main__.py` "supported_interfaces=[".

## Experiments

### The card bypasses the tap

Start an agent that does not know about any tap, and a second tap in front of it. Both stay
running, so open two more terminals at the repo root, one for each. Type the `curl` commands in the
second terminal.

The agent also prints its own log lines (on stderr) before and after its `ready` line. The
expected output below leaves them out.

<!-- run: background -->
```sh
.venv/bin/python -m labagent --port 9996
```

<!-- expect -->
```text
ready http://127.0.0.1:9996
```

<!-- run: background -->
```sh
.venv/bin/python -m labtap --port 9997 --to http://127.0.0.1:9996 --trace runs/lesson-01-bypass.jsonl
```

<!-- expect -->
```text
ready http://127.0.0.1:9997
```

Fetch the card through the tap on 9997, and look at its `url`.

<!-- run -->
```sh
curl -sS http://127.0.0.1:9997/.well-known/agent-card.json | grep -o '"url":"[^"]*"'
```

<!-- expect -->
```text
"url":"http://127.0.0.1:9996"
```

A client believes the card, so it sends its message to port 9996. Do the same, then check the
trace. The check fails, so `|| echo` prints its exit status.

<!-- run -->
```sh
curl -sS -o /dev/null -w 'HTTP %{http_code}\n' http://127.0.0.1:9996/ \
  -H 'Content-Type: application/json' -H 'A2A-Version: 1.0' \
  -d '{"jsonrpc":"2.0","id":1,"method":"SendMessage","params":{"message":
       {"role":"ROLE_USER","messageId":"tck-complete-task-2","parts":[{"text":"hello"}]}}}'
.venv/bin/python -m labtap.check runs/lesson-01-bypass.jsonl || echo "exit status $?"
```

<!-- expect -->
```text
HTTP 200
check: only the card fetch was recorded; the card sends clients to http://127.0.0.1:9996, and this tap is http://127.0.0.1:9997
exit status 1
```

The message got its reply, but it went round the tap. This is why the lesson's first tap starts
the agent itself (`--agent`) and gives it the tap's URL for the card.

### The other kind of reply

`SendMessage` returns one of two things, a Task or a Message:
`spec:specification/a2a.proto` "message SendMessageResponse {".
A *Message* is a direct answer with no task to follow. The test agent has a `messageId` for it,
`tck-message-response`. Send it through the tap on 9997, which is still running. You name the
URL yourself, so the card does not matter.

The agent's terminal (port 9996) then prints a traceback and a warning. That is expected here, and
the agent keeps running.

<!-- run -->
```sh
curl -sS -w '\nHTTP %{http_code}\n' http://127.0.0.1:9997/ \
  -H 'Content-Type: application/json' -H 'A2A-Version: 1.0' \
  -d '{"jsonrpc":"2.0","id":1,"method":"SendMessage","params":{"message":
       {"role":"ROLE_USER","messageId":"tck-message-response-1","parts":[{"text":"hello"}]}}}'
```

<!-- expect -->
```text
{"error":{"code":-32006,"message":"Received Message object in task mode. Use TaskStatusUpdateEvent or TaskArtifactUpdateEvent instead.","data":[{"@type":"type.googleapis.com/google.rpc.ErrorInfo","reason":"INVALID_AGENT_RESPONSE","domain":"a2a-protocol.org","metadata":{}}]},"id":1,"jsonrpc":"2.0"}
HTTP 200
```

You get no Message, but error -32006, `InvalidAgentResponseError`
(`spec:docs/specification.md` "| `InvalidAgentResponseError` | `-32006` |"). The test agent first
creates a task for a new message (`tck:sut/a2a-python/sut_agent.py`
"await event_queue.enqueue_event(new_task_from_user_message(message))")
and then sends a Message. The SDK refuses that:
`sdk:server/agent_execution/active_task.py`
"Received Message object in task mode. Use TaskStatusUpdateEvent".
[Lesson 02](02-task-lifecycle.md) comes back to the two kinds of reply.

The failed call leaves a task behind. `ListTasks` asks the agent for its tasks; `grep` keeps
each task's state and the `messageId` you sent.

<!-- run -->
```sh
curl -sS http://127.0.0.1:9997/ \
  -H 'Content-Type: application/json' -H 'A2A-Version: 1.0' \
  -d '{"jsonrpc":"2.0","id":2,"method":"ListTasks","params":{}}' |
  grep -o '"state":"[A-Z_]*"\|"messageId":"tck-[a-z0-9-]*"'
```

<!-- expect -->
```text
"state":"TASK_STATE_FAILED"
"messageId":"tck-message-response-1"
"state":"TASK_STATE_COMPLETED"
"messageId":"tck-complete-task-2"
```

Press Ctrl-C in the terminals of the experiment's agent and tap.

## Check yourself

- **check-code**: What is the error code of step 2's reply?
- **check-version**: Which protocol version did the agent assume in step 2?

This command prints each question of the lesson, its answer, and the value in your own trace.
It exits with status 1 if your trace shows something else.
Here `…` hides the answers, so that you can try first.

<!-- run -->
```sh
.venv/bin/python -m labtap.answers docs/lessons/01-first-message.answers.json runs/lesson-01.jsonl
```

<!-- expect -->
```text
predict-url: …
    answer: …
    in your trace: …
predict-step-2: …
    answer: …
    in your trace: …
predict-status: …
    answer: …
    in your trace: …
predict-step-3: …
    answer: …
    in your trace: …
check-code: …
    answer: …
    in your trace: …
check-version: …
    answer: …
    in your trace: …
```

Now press Ctrl-C in the first terminal to stop the tap. Do this before you run
`scripts/gate.sh`: the gate runs the lessons, needs ports 9996-9998, and replaces
`runs/lesson-01.jsonl`, `runs/lesson-01-bypass.jsonl`, `runs/lesson-02.jsonl`,
`runs/lesson-02-experiments.jsonl`, `runs/lesson-03.jsonl` and `runs/lesson-03-experiments.jsonl`.
