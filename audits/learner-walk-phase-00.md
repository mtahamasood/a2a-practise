# Learner walk, phase 0 (README)

- Date: 2026-12-22
- Commit walked: `f0f74b9` (branch `phase-00-setup`)
- Persona: knows JSON, HTTP, a Linux terminal and can read Python. Knows nothing about A2A or JSON-RPC. New to the repo.

## Did it reach the end?

Yes. Every README command worked. There were no stalls and no wrong instructions.

| Step | Wall time | Note |
| --- | --- | --- |
| `git clone --recurse-submodules` | 29.1 s | includes both submodules |
| `scripts/bootstrap.sh` | 0.9 s | uv cache and Python 3.12 were already present, so a first run will be slower |
| `scripts/gate.sh` | 81.6 s | exit 0, ended with `gate: all passed` |

Also tried: `--list`, `--port 0`, `--public-url`, and a second agent on a busy port. Port 9999 was free.
All started processes were stopped. None was left.

## Findings (most important first)

| id | location | kind | what happened | suggested fix |
| --- | --- | --- | --- | --- |
| F1 | Run the gates | unclear | The README promises MUST tests over JSON-RPC and `all passed`. The output shows `OVERALL COMPATIBILITY: 65.7%`, 144 skipped, `http_json: 3/70` with a tick, and 9 pending manual checks. A newcomer cannot tell if this is a pass. | Say that the pass rule is no failed MUST test over JSON-RPC. Say that the percentage, the skips for other transports and features, and the manual list are expected. |
| F2 | Intro, Start the agent, Run the gates | unclear | JSON-RPC, agent card, "MUST tests" and TCK are never explained. There is no link to the A2A spec. The README says "conformance kit", but the card and output say TCK (and SUT). I could not say what A2A is for, only that a client and an agent exchange messages. | Add two or three sentences on A2A and JSON-RPC with a spec link. Gloss "agent card" and "conformance kit (TCK)". Say that MUST is a requirement level in the spec. |
| F3 | Start the reference agent | missing | The README does not say what the agent does or what the card should show. The card says "The prefix of the messageId chooses what the agent does". No prefix or message is shown. | Add one line: it is a scripted test agent with no AI model, lessons will drive it, and the card lists name, URL, transport and capabilities. |
| F4 | Status, "The plan" link | unclear | The roadmap is the only "what next" page. It uses tap, TCK, G5, R6, R7, R14, R17, JWS, JCS, SSE and "Constitution" without explaining or linking them. | Put a short plain summary of the next phase in the README, or a short glossary and links at the top of the roadmap. |
| F5 | Start the reference agent | missing | With port 9999 busy, the learner gets a Python traceback ending in `OSError: [Errno 98] Address already in use`. The README offers `--port 0` but does not link it to this error. | Add "If 9999 is taken, use `--port 0` and use the printed port in the curl", or print a one-line error. |
| F6 | Setup | unclear | `bootstrap.sh` has no closing success line. The output ends in a package list, and uv prints "Activate with: source .tck-venv/bin/activate", which looks like a next step. | End with a line such as `bootstrap: done`. |

## Check yourself (answered before looking)

| Question | My prediction | What I saw |
| --- | --- | --- |
| Print on start? | `ready http://127.0.0.1:9999` (the README says so) | That line, after three `INFO` server log lines. Matches. |
| What does the card tell a client? | Name, abilities, URL, how to talk to it | Name, description, URL with JSONRPC and protocol 1.0, version, streaming yes, push no, text in and out, one skill `tck`. Matches, but the skill was unclear (F3). |
| Ctrl-C? | Quiet exit, code 0 | Exit code 0. Not quiet: a few shutdown log lines. |
| `git status` after the gates? | Clean | Clean. Ignored only: `.venv/`, `.tck-venv/`, `runs/`, `.mypy_cache/`, `.ruff_cache/`. Submodules unchanged. |

## The plan: did I understand it?

Mostly. The project is a lab where you watch, predict, record and explain A2A traffic.
Phase 0 is setup and is not yet closed. Next is phase 1: a recording tap, a trace viewer and lesson 01 (fetch the card, send one message with curl).
Phases 0 to 3 are the core. Phases 4 to 7 each need a go or no-go.
The terms in F4 were the hard part.

## Effort per section

| Section | Effort |
| --- | --- |
| Status | under a minute, but A2A itself stayed vague (F2) |
| Setup | about 30 s of commands, no stall |
| Start the agent | about a minute including the port options, no stall |
| Run the gates | 82 s run, then a few minutes puzzling over the report (F1) |
| The plan | a few minutes, one read of the roadmap |

The whole walk took about 4 minutes of clock time.

## Resolution

All six are fixed on `phase-00-setup`.

- **F1** `1c8c170`: the README states the pass rule and says what the TCK's own report shows.
- **F2** `1c8c170`: the README says what A2A and JSON-RPC are, links the spec and glosses the terms.
- **F3** `1c8c170`: the README says what the reference agent does and what its card lists.
- **F4** `1c8c170`: the README summarises phase 1, and the roadmap starts with a list of terms.
- **F5** `675289a` and `1c8c170`: a busy port gives one line, and the README says what to do.
- **F6** `8d0f7d7`: bootstrap ends by saying it is done.
