# Learner walk, phase 2 (lesson 02)

- Date: 2026-12-27
- Commit walked: `67fd4debccb5e9a37fef7c12f3f1692e2c2577d9` (branch `phase-02-spec`)
- Persona: knows JSON, HTTP, curl and a Linux terminal, can read Python. Knows nothing about A2A or JSON-RPC. New to the repo.
- Path: README (Setup), lesson 01 as far as lesson 02 needs it, then all of lesson 02. "Run the gates" was not run.
- Reached the end: yes. Every command in lesson 02 ran and printed what the page says (ids and times aside).
- Stalls that stopped progress: none.
- Total time: about 3 minutes.

## Deviations

- Added `-b phase-02-spec` to the clone command, because lesson 02 is not merged.
- Read lesson 01 only up to the middle of "Read the trace" and ran none of its steps. Lesson 02 needed only its terms and two-terminal setup.
- Used background processes for the two taps, and stopped them with SIGINT.
- Ran the lesson's command blocks from script files cut out of the page, unchanged.
- The ports were free, so there was no wait.

## Findings

No finding stopped progress. All are low severity.

| ID | Kind | Location | What happened | Suggested fix |
|----|------|----------|---------------|---------------|
| F1 | unclear | Lesson 02, step headings under "Predict"; lesson 01 line 352 | The heading "Step 1: an answer with no task" answers predict-message. It is visible while you are still thinking about the questions. Lesson 01 also says "[Lesson 02](02-task-lifecycle.md) shows a real Message reply." | Use neutral headings, for example "Step 1: a first message". Drop or soften the lesson 01 sentence. |
| F2 | unclear | Lesson 02, "Experiments", first paragraph | "To repeat a call here, stop this second tap, start it again and go on from the wrong context". I read it twice. It sounds like "use a wrong context", not "go back to the section named The wrong context". | "... start it again and go back to the start of 'The wrong context'". |
| F3 | missing | Lesson 02, "Predict" and Goal | "Message" is never explained. "SendMessage returns a Task or a Message" sets the two apart, but only step 1 shows what a Message is. "parts" and "role" appear in every request and are not explained in lesson 02 or in the part of lesson 01 I read. | Add one line: a message is one turn of talk, with a `role` (who sent it) and `parts` (its content). |
| F4 | unclear | Lesson 02, step 9 | "Here both orders give the same list, so look at the `timestamp` of each status." The timestamps agree with both orders, so they cannot show which rule was used. | Say what to look for and what it does not prove, or remove "so look at the `timestamp`". |
| F5 | unclear | Lesson 02, "Read the source" | "The diagram in the Goal shows less. It adds `FAILED`, which nothing here reaches". "Shows less" followed by "adds" reads as a contradiction. | "The diagram differs from the list: it shows `FAILED`, which nothing here reaches, and leaves out ..." |
| F6 | unclear | Lesson 02, step 1 | The quote "it **MUST** be included in the response (either" stops in the middle of a bracket. I could not tell where the id goes from the quote alone. | Quote a whole clause, or add in plain words where the `contextId` appears. |
| F7 | missing | Lesson 02, step 4 | The answer uses `messageId` "tck-artifact-text-1". The page says the start of a `messageId` picks the behaviour, but never says what this one does. "Read the source" covers only the `lab-` ones. | Say that this prefix completes the task with a text artifact, and cite where. |

## Questions

Answers were written before running or reading on. Score: 8 of 8.

| Question | My answer | Real answer | Result | Note |
|----------|-----------|-------------|--------|------|
| predict-message | No, it holds a Message, not a task. | No. It holds a Message. No task was made. | right | The step 1 heading gave it away (F1). |
| predict-refusal | A task in a refused state, not an error. | A task, state REJECTED. | right | |
| predict-context | Yes, the agent takes the contextId from the task. | Yes. | right | |
| predict-artifact | Yes, historyLength limits only the history. | Yes. | right | |
| predict-list | 2, the tasks of step 3 and step 6. | Two: the canceled and the completed one. | right | |
| predict-finished | A JSON-RPC error, code unknown to me. | Error -32004, UnsupportedOperationError. | right | |
| check-history | The last one, my answer "Paris" (tck-artifact-text-1). | The last one, tck-artifact-text-1. | right | Asked after the output is on screen, so it is recall. |
| check-cancel | TASK_STATE_CANCELED. | TASK_STATE_CANCELED. | right | Same as above. |

## Continue a task or start a new one

To continue a task, send a message with that task's `taskId`. You may leave out `contextId`, because the agent takes it from the task. This works while the task has not ended, for example when it is waiting for an answer (`INPUT_REQUIRED`). If you send both ids and they do not match, the agent refuses with error -32602 and the task does not change.

To start a new task in the same conversation, send a message with the old `contextId` and no `taskId`. The agent makes a new task with a new id in that context. This is what you do after a task has ended (`COMPLETED`, `FAILED`, `CANCELED` or `REJECTED`), because a message to an ended task gets error -32004.

With neither id, the message starts something new, in a context the agent makes. The agent may reply with just a message and no task.

## Effort by section

| Section | Effort |
|---------|--------|
| README, clone, bootstrap | Short. No trouble. |
| Lesson 01 (part) | Reading only. |
| Lesson 02, Predict and steps 1 to 10 | Most of the reading. Smooth. |
| Read the trace, Read the source | Short. Trace, check and schema outputs matched, and the three agent quotes were found in the file. |
| Experiments | Smooth. One re-read (F2). |
| Check yourself | Short. |
