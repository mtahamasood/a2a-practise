# Lesson 01: notes on each frame

`python -m labtap.show --notes` prints each note under the first frame with its label.
For what `spec:` and the other citation prefixes mean, see Step 2 of `docs/lessons/01-first-message.md`.

## card request

The client asks for the Agent Card, a JSON file that describes the agent.
This is the well-known path: a client that knows the server's address can look for the card here.
`spec:docs/specification.md` "**Well-Known URI:** Accessing `https://{server_domain}/.well-known/agent-card.json`"

## card reply HTTP 200

The card. `supportedInterfaces` lists where to send messages: a `url`, a binding
(`JSONRPC`) and a protocol version (`1.0`). If the `url` is not the tap's, messages go round the tap.
`spec:specification/a2a.proto` "Ordered list of supported interfaces. The first entry is preferred."

## SendMessage request no A2A-Version

A JSON-RPC request: `method` is `SendMessage`, `params.message` holds your message.
No `A2A-Version` header says which version of the protocol the client speaks.
`spec:docs/specification.md` "Clients MUST send the `A2A-Version` header with each request"

## SendMessage reply error -32009

HTTP 200, with a JSON-RPC `error` in the body. -32009 is `VersionNotSupportedError`.
The agent read the missing header as version 0.3, as it must, and it offers only 1.0.
`spec:docs/specification.md` "Agents MUST interpret empty value as 0.3 version."
`spec:docs/specification.md` "If the version is not supported by the interface, agents MUST return"
`spec:docs/specification.md` "| `VersionNotSupportedError` | `-32009` |"

## SendMessage request A2A-Version=1.0

The same body as before, plus one header: `A2A-Version: 1.0`.
`spec:docs/specification.md` "Agents MUST process requests using the semantics of the requested `A2A-Version`"

## SendMessage reply task TASK_STATE_COMPLETED

The `result` holds a `task`, the agent's record of one piece of work. `id` names the task,
`contextId` groups related ones, `status` says it is done, `history` holds your message.
`spec:specification/a2a.proto` "The task created or updated by the message."
`spec:specification/a2a.proto` "`Task` is the core unit of action for A2A."
