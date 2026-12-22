# Owner check, phase 0 (J2): evaluation of the stand-in answers

- Date: 2026-12-22
- Answered by two agents, at the owner's request (A8, R29):
  [Opus, xhigh effort](owner-check-phase-00-opus.md) and
  [Sonnet, high effort](owner-check-phase-00-sonnet.md). Each worked alone in a fresh clone of
  `fa9c364`, wrote its predictions first, then ran them.
- Evaluated by the controlling Claude session (Opus), not by the owner.
- **The owner did not take this check. Nothing here shows what the owner understands.**

## Verdict

| Question | Expected | Opus | Sonnet |
| --- | --- | --- | --- |
| Q1, three prefixes | completed; input-required; error `-32006` (R18, `tests/fixtures/prefix-outcomes.json`) | right | right |
| Q1, card URL | a client posts to the card's URL, so a tap that the card does not name sees only the card fetch | right, shown with a relay | right, shown with a relay |
| Q2, card URL on port 9 | the client that follows the card is refused, though the agent is up | right | right |
| Q3, moved `vendor/spec` | one line naming `cd87b9341bc0` and `3303592588e3`, exit 1; `git submodule update --init` | right, and found a gap | right, and found the same gap |
| Q4, close on these answers? | a judgement | wait for the owner; else build under an exception | wait for the owner; else close with an explicit waiver |

Both had seen `-32006` named in the specs or knew the SDK, so that number is weak evidence of
prediction. The runs are the evidence.

## What they found, and what was done

| Finding | Found by | Action |
| --- | --- | --- |
| If the moved submodule is staged, bootstrap's hint does nothing and exits 0: `git submodule update` follows the index, bootstrap compares with `HEAD` | both, by running it | Fixed in `2a058c0`, with a test seen failing first |
| The failed `tck-message-response` call leaves a `FAILED` task, which the error does not name | both, by running it | Noted for lesson 01 (phase 1 notes in `requirements.md`) |
| The trace check of phase 1 (D7) should not fail on a trailing slash, or on `localhost` for `127.0.0.1` | Sonnet, inferred | Noted for phase 1 |
| `scripts/gate.sh` does not check the pins, so a citation gate could read the wrong spec | Sonnet, inferred; confirmed here by reading `gate.sh` | Noted for phase 1, where the citation gate is built |
| Launcher, `--public-url` and "check and stop" in bootstrap | both | No change, as both recommend |

## The decision on Q4

Both agents recommend waiting for the owner. The owner had already decided otherwise: their
instruction is to act on these answers as placeholders for their own. Phase 0 is therefore closed,
on the terms both agents give for that case: a register row (R29), and a Result that says "waived",
never "passed".

- **For:** phase 1 can start without exceptions to R7, R24 and G7; every other close item is done.
- **Against:** the one check of a person's understanding did not happen in this phase.
- **Limit:** the waiver covers phase 0 only. Phase 1's owner check is still the owner's own. The
  three questions stay useful at any time, with changed inputs: `tck-reject-task`, a card that names
  the agent itself, and a moved `vendor/tck`.
