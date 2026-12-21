# a2a-practise

A learning lab for the **Agent2Agent (A2A) protocol** (pinned at v1.0.1). The aim is to see every
exchange between an A2A client and a real agent, predict it, record it, and explain it against
the spec and the source.

## Status

Phase 0 (setup) is built and not yet closed: the pins, the reference agent, the conformance run
and the gates are in place. **There are no lessons yet.** The plan is in
[`specs/roadmap.md`](specs/roadmap.md).

## Setup

You need Linux (WSL2 works), `git`, `bash`, [uv](https://docs.astral.sh/uv/) (CI uses 0.13.7)
and a system `python3`, 3.10 or later. The pre-push hook runs with that `python3`. For the lab
itself, uv fetches Python 3.12 if the machine has none.

```sh
git clone --recurse-submodules https://github.com/mtahamasood/a2a-practise.git
cd a2a-practise
scripts/bootstrap.sh
```

`bootstrap.sh` checks the two pinned submodules (the A2A spec and the conformance kit, under
`vendor/`), builds `.venv` and `.tck-venv`, and installs a git pre-push hook. It is the only step
that uses the network. If it reports a missing submodule, run `git submodule update --init`.

## Start the reference agent

```sh
.venv/bin/python -m labagent --port 9999
```

It prints `ready http://127.0.0.1:9999` on stdout and listens on 127.0.0.1 only. In a second
terminal, fetch its agent card:

```sh
curl -s http://127.0.0.1:9999/.well-known/agent-card.json
```

Stop it with Ctrl-C. `--port 0` picks a free port, and `--public-url` sets the URL the card
advertises.

## Run the gates

```sh
scripts/gate.sh
```

This runs lint, types, tests, the A2A conformance kit's MUST tests over JSON-RPC and the repo
checks, and ends with `gate: all passed`. `scripts/gate.sh --list` shows them without running.
Run output goes under `runs/`, which git ignores.

## License

[MIT](LICENSE)
