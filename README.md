# a2a-practise

A learning lab for the **Agent2Agent (A2A) protocol** (pinned at v1.0.1). The aim is to see every
exchange between an A2A client and a real agent, predict it, record it, and explain it against
the spec and the source.

A2A is an open standard that lets independent AI agents talk to each other: a client finds out
what an agent can do, sends it messages and follows the tasks that result. An agent describes
itself in its **agent card**, a JSON document. JSON-RPC, one of the ways A2A travels over the
network, is a convention in which the client sends a JSON object naming a method and its
parameters, and gets back a result or an error. The
[A2A specification](https://a2a-protocol.org/latest/specification/) has the details.

## Status

Phase 0 (setup) is closed: the pins, the reference agent, the conformance run
and the gates are in place. **There are no lessons yet.**

Next is phase 1. It adds a recorder that sits between a client and the agent, and a viewer for
what was recorded. Lesson 01 then fetches the agent card and sends one message with `curl`. The
plan is in [`specs/roadmap.md`](specs/roadmap.md).

## Setup

You need Linux (WSL2 works), `git`, `bash`, [uv](https://docs.astral.sh/uv/) (CI uses 0.13.7)
and a system `python3`, 3.10 or later. The pre-push hook runs with that `python3`. For the lab
itself, uv fetches Python 3.12 if the machine has none.

```sh
git clone --recurse-submodules https://github.com/mtahamasood/a2a-practise.git
cd a2a-practise
scripts/bootstrap.sh
```

`bootstrap.sh` checks the two pinned submodules under `vendor/` (the A2A spec, and the official
conformance kit, called the TCK), builds `.venv` and `.tck-venv`, and installs a git pre-push
hook. It is the only step that uses the network. If it reports a missing submodule, run
`git submodule update --init`.

## Start the reference agent

The reference agent is a scripted test agent with no AI model. The start of a message's
`messageId` picks what it does: for example, `tck-complete-task` completes a task.

```sh
.venv/bin/python -m labagent --port 9999
```

It prints `ready http://127.0.0.1:9999` on stdout and listens on 127.0.0.1 only. In a second
terminal, fetch its agent card:

```sh
curl -s http://127.0.0.1:9999/.well-known/agent-card.json
```

The card lists the agent's name, its URL, the transport (`JSONRPC`) and its capabilities.

Stop it with Ctrl-C. `--port 0` picks a free port: if 9999 is taken, use `--port 0` and the port
it prints. `--public-url` sets the URL the card advertises.

## Run the gates

```sh
scripts/gate.sh
```

This runs lint, types, tests, the TCK and the repo checks, and ends with `gate: all passed`.
While a phase is being built, that line also counts the checks its spec names that are not written
yet: `gate: all passed; <n> checks pending in <phase>`.
`scripts/gate.sh --list` shows them without running. Run output goes under `runs/`, which git
ignores.

From the TCK it runs the MUST tests over JSON-RPC. MUST marks a requirement of the spec that
every agent has to meet. The pass rule is:

- no MUST test over JSON-RPC fails,
- every skipped test is skipped for a reason on a checked list (`tools/tck_skips.json`),
- at least 76 tests pass.

The TCK also prints its own report. There, expect an overall percentage near 66%, many skips for
the transports and features this agent does not offer, and a list of checks to do by hand. None
of these means the gate failed.

## License

[MIT](LICENSE)
