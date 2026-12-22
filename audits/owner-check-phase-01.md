# Owner check, phase 1 (J2): evaluation of the stand-in answers

- Date: 2026-12-23
- Answered by two agents, at the owner's request (A10, R31):
  [Opus, xhigh effort](owner-check-phase-01-opus.md) and
  [Sonnet, high effort](owner-check-phase-01-sonnet.md). Each worked alone in a fresh clone of
  `7c859a3`, wrote its predictions first, then ran them.
- Evaluated by the controlling Claude session (Opus), not by the owner.
- **The owner did not take this check. Nothing here shows what the owner understands.**

## Verdict

| Question | Expected | Opus | Sonnet |
| --- | --- | --- | --- |
| Q1, why `-32009` with HTTP 200 | an empty version means 0.3, which the agent does not serve (3.6.2); the client broke 3.6.1; JSON-RPC carries the error in the body | right | right |
| Q2, the card names the agent | two card frames only; the client still gets its completed task; the check fails and names both URLs | right | right |
| Q3, debug a card-only trace | the card's `url` equals the trace's `to`, not its `listen`; start the agent with `--public-url` set to the tap, or let the tap start it | right, run to `check: ok` | right, run to `check: ok`; adds that the trace cannot prove a message was sent |
| Q4, close on these answers? | a judgement | wait for the owner; else a new register row, "waived, not passed" | wait for the owner |

Both say that lesson 01 had already told them nearly all of this, so the right answers are weak
evidence of understanding, also for an agent.

## What they found, and what was done

| Finding | Found by | Action |
| --- | --- | --- |
| No clause sets HTTP 200 for a JSON-RPC error; the lesson read as if one did | both; confirmed here in 9.5 and 11.6 | Fixed in the lesson and the answers file |
| The note on the card says that its `url` is the tap's, also when it is the agent's | Opus, by running it | Fixed in the walkthrough and the lesson |
| `check: ok` does not prove that everything was recorded | Opus, by running it | Said in the lesson |
| When the card does name the tap and no message was sent, the check prints the same sentence, with one URL twice | Opus, by running it | No change: the line is true and shows that the URLs agree; D7 fixes its wording |
| `message/send` with no version header gets `-32601`, not `-32009`: the SDK looks up the method first | Opus, by running it | Noted here for phases 4 and 7 |
| The questions should use inputs that the lesson has not shown | both | For phase 2's spec: its J2 asks for a prediction the lesson does not run |

## The decision on Q4

Both agents recommend waiting for the owner. The owner had already decided otherwise (A10), as for
phase 0. So J2 is recorded as waived, never as passed.

- **For:** the rest of the close does not wait on it.
- **Against:** for the second phase in a row, no person's understanding was checked.
- **Limit:** the waiver covers phase 1 only. The questions stay useful at any time; the Opus report
  lists three with changed inputs.
