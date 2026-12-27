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

Phases 0 to 3 are closed. Phase 0 set up the pins, the reference agent, the conformance run and
the gates. Phase 1 added [lesson 01](docs/lessons/01-first-message.md), a recorder that sits
between a client and the agent, and a viewer for what was recorded.

Phase 2 added [lesson 02](docs/lessons/02-task-lifecycle.md), which takes tasks through their
states, from the first message to the end, and a check of every recorded frame against the
protocol's own definition. Phase 3 added
[lesson 03](docs/lessons/03-streaming.md): a stream, a lost connection, and the way back. Phase 3b, push
notifications and a client without an SDK, comes next. The plan is in
[`specs/roadmap.md`](specs/roadmap.md).

## Setup

You need Linux (WSL2 works), `git`, `bash`, `curl`, [uv](https://docs.astral.sh/uv/) (CI uses 0.13.7)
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

## Take the first lesson

After setup, start with [lesson 01](docs/lessons/01-first-message.md). You fetch an agent card and
send a message with `curl`, then read what was sent and received. The lesson uses the tap
(`labtap`), which records what passes between client and agent. The lesson gives you one command that
starts the tap, and the tap starts the agent.

Then take [lesson 02](docs/lessons/02-task-lifecycle.md). You send messages that leave a task
waiting, working or completed, and you ask about tasks, list them and cancel one.

Then take [lesson 03](docs/lessons/03-streaming.md). You get a task's changes as a stream, drop the
connection on purpose, and subscribe to the task again.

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

The gates are the checks of this repo. Before you run them:

- Ports 9996, 9997 and 9998 must be free.
- If a tap from a lesson is still running, stop it with Ctrl-C.
- Copy a lesson's trace elsewhere if you want to keep it. The gate replaces
  `runs/lesson-01.jsonl`, `runs/lesson-01-bypass.jsonl`, `runs/lesson-02.jsonl`,
  `runs/lesson-02-experiments.jsonl`, `runs/lesson-03.jsonl` and
  `runs/lesson-03-experiments.jsonl`.

```sh
scripts/gate.sh
```

This runs lint, types, tests, the TCK and the repo checks, and ends with `gate: all passed`.
While a phase is being built, that line also counts the checks its spec names that are not written
yet: `gate: all passed; <n> checks pending in <phase>`.
`scripts/gate.sh --list` shows them without running. Run output goes under `runs/`, which git
ignores.

Two of the gates check the lessons:

- Every citation (a file and a short quote from it) must still be found in that file, exactly
  once.
- The commands in each lesson are run, and they must print what the lesson says they print.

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
