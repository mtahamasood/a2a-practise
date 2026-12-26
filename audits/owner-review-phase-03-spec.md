# Phase 3 spec: evaluation of the feedback given in the owner's place

- Date: 2026-12-27
- The owner asked that two agents go through the spec in their place, and that the controlling session
  weigh the feedback, fold in what serves the project, and not wait (A16). The build starts once the
  stand-ins approve (A17).
- Spec read: `7f0c410`. Reports: [Opus, xhigh effort](owner-review-phase-03-spec-opus.md) and
  [Sonnet, high effort](owner-review-phase-03-spec-sonnet.md). Neither saw the other's.
- **The owner has not read or approved the spec in person.**

| Question | Opus | Sonnet | Decided |
| --- | --- | --- | --- |
| S1, approve | yes, with four changes | yes, with four changes | **Approved**, with all eight |
| S2, split into 3 and 3b | yes | yes | Split |
| S3, R37 | change: it claims an approval that did not happen | the same | Changed |
| S3, R38-R40 | accept; R39 is the closest call | accept | Accepted |
| S4, R36 | keep | keep; the Result quotes the owner's waiving words | Kept, with that clause |

## Musts, all folded in

| Must | From | Where |
| --- | --- | --- |
| R37 and the line above the table say who approved | both | Register rows |
| How a client knows that a reply is a stream: the `Content-Type`, `data:` and the empty line | both | D5 |
| Step 4's shell loop hid an error reply; a simpler block replaces it | Opus, by running it | D5 |
| The two longer blocks are explained in plain words; a real client keeps the task's id itself | both | D5 |
| Waiting is a habit of the test agent, and a drop does not pause a task; Predict 2 asks about canceling | Sonnet | D5, D6 |
| Confirm that A17 is the owner's | Opus | Confirmed: the owner sent it in the session after A16, and it is quoted as sent |

Taken from the nice-to-haves: `streaming: true` on the card, what to do when a stream ends, no `id:` line,
Ctrl-C by hand, the store as a habit, `connection <n>` counts from 0, the row in `tech-stack.md`, the
folder's shorter name, and the list of owner checks at 3b's close. Left to the lesson's builder: showing
the plain view before `--by-connection`.
