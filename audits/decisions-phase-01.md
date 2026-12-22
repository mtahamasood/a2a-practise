# Phase 1: decisions the controlling session took

On 2026-12-23 the owner asked the controlling session to decide high-confidence, low-risk
recommendations itself for that session, and to log each with its reason. Scope, architecture and
anything irreversible stay the owner's, and so do the stop points and the owner check (J2).

| # | Decision | Reason | If it is wrong |
| --- | --- | --- | --- |
| 1 | The full review round, not the lean fallback, although the code is 54% over its high estimate. | The relay, the frames and the gate tools are claim code that later phases build on, and usage was at 36% of the 5-hour window. | Some usage is spent on minor findings. |
| 2 | The one review round is done in parts: the code of steps 2-5 while step 6 is built, the texts of step 6 after it. | That code is finished at `cb57023`, so its review need not wait. | A finding may change output that lesson 01 shows; G9 then fails and names the block. |
| 3 | Step 6 goes to two builders in one worktree with separate files: lesson, walkthrough, answers and their tests; gate, README and specs. | They share no file, and one worktree saves a second bootstrap. | A merge mistake shows in the whole gate, which runs after both. |
| 4 | The learner walk runs on the reviewed lesson (`4b8b309`) while the code review still runs. | It tests the texts, which the code fixes should not change; G9 compares the lesson's output after them. | A later change to what the lesson shows needs that part walked again. |
| 5 | All findings of the three review parts and the walk are fixed, minor ones included. | Each was reproduced or shown on the page, and most take a few lines. | The phase grows further over its size estimate. |
| 6 | V4: G9 also ends processes that left their group, instead of a narrower claim. | The approved spec says that whatever is left is killed; the fix is a few lines on Linux, which the README requires. | One Linux-only call in a gate tool. |
| 7 | T1: the relay moves from `asyncio` streams to raw sockets in the same event loop. | Streams throw away received bytes when a write fails, so D2 cannot hold with them; a prototype did hold it. | The relay's claims C1-C3 need new seen-to-fail records; they are renewed. |
| 8 | R30: two one-line clarifications of D3 and D5, for the owner to confirm at the close. | They say what follows from T1 and T2 and change no scope, label or claim. | The owner rejects the wording; the lines are rewritten. |
| 9 | The two faults the T1 fix left are fixed before the close; two rare limits are accepted and listed in `review-phase-01-tap.md`. | One broke claim C3 and one misled a reader; the limits need a slow uploading client or an agent that only resets. | A learner meets a limit in phase 3, where streams are taught; its spec can take it up. |
| 10 | Of the stand-ins' findings, the text ones are fixed; the message of `labtap.check` stays. | See `owner-check-phase-01.md`. | A learner puzzles over a line that names the same URL twice. |
