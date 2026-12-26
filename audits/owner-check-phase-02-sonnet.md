# Owner check, phase 2 (stand-in, Sonnet)

This was written by an agent standing in for the owner. It is not the owner's own check, and it
is not evidence that the owner has understood anything.

The agent read only the two lessons before it made the predictions below. It was also given the
project's standing instructions and short memory notes, which say where the project stands.

## Predictions (written before anything was run; not changed afterwards)

### P1. A task waits for input and the client cancels it. What comes back?

HTTP 200 with a `result` that is the task itself (no `task` key). Its state is
`TASK_STATE_CANCELED`, with the same `id` and `contextId`, and no error. `status` has no message.
`history` holds two messages: the first message and the agent's "Which city?".

Rests on:

- Lesson 02: "The task has not ended." and "`CancelTask` asks the agent to stop." and "This one can."
- Lesson 02: "The task is not in a cancelable state (e.g., already completed, failed, or canceled)."
- Lesson 02, step 4: "In step 3 the question was only in `status.message`", while afterwards
  `history` holds it. I infer that the question moves into `history` when the status changes.

The Goal's diagram draws `CANCELED` only from `WORKING`. It reads as if a waiting task could not
be canceled.

Confidence: state `CANCELED` 80%. History with the question in it 55%.

### P2. An answer is sent with a `taskId` that the agent never gave out. What comes back, and how many tasks are there afterwards?

HTTP 200 with an `error`: code -32001 (task not found). No task is made, so there are as many
tasks as before. On a fresh agent that is none.

Rests on:

- No line. Neither lesson says what an unknown `taskId` gives. The code -32001 is from what I
  already knew, not from the lessons, so treat it as a guess.
- For "no new task": lesson 02's note on step 10, "If set, the message will be associated with
  the given task." A task that does not exist cannot take it.

Confidence: an error 85%. Code -32001 70%. No new task 80%.

### P3. A client answered the question. The first task still waits, and `ListTasks` shows a second task in the same context. What did the client leave out?

The `taskId`. It sent the `contextId` alone, which starts a new task in the old conversation.

Rests on:

- Lesson 02, step 6: "This message has a `contextId` and no `taskId`, so it starts a new task in
  the old conversation."

Confidence: 97%.

## Results

Run on 2026-12-27 with curl, after the predictions were saved. The agent was `labagent` on a free
port, started from the repo root and stopped with SIGINT. The tap was not used. The lessons read
were those in the work tree: commit `67fd4de` plus the learner walk's fixes, which were committed
during this run as `cd1d0c4`.

Score: 3 of 3 right. None wrong. One answer rests on knowledge from outside the lessons (P2), and
two points of another were inferred (P1).

### P1: right

HTTP 200. The `result` is the task, in `TASK_STATE_CANCELED`, with the same `id` and `contextId`.
`status` has a `timestamp` and no message. `history` holds the first message and "Which city?".
`GetTask` then returned the same task.

Inferred, not read:

- That a waiting task can be canceled. The Goal's diagram draws `CANCELED` only from `WORKING`.
  Suggested fix: add `INPUT_REQUIRED --> CANCELED` to that diagram.
- That the question moves into `history`. Lesson 02 shows this for an answer, not for a cancel. I
  would not add a sentence for it: it is what this agent keeps, as the lesson already warns.

### P2: right, but the code was a guess

HTTP 200 with error -32001, message "Task never-given-out not found", reason `TASK_NOT_FOUND`. No
task was made: `ListTasks` gave 0 before and after on the fresh agent, and 3 before and after
later.

Missing from lesson 02: it never says what an unknown `taskId` gets. Suggested sentence, near "The
wrong context": "A `taskId` that the agent does not know is refused with error -32001,
`TaskNotFoundError`. You cannot make up the id of a new task." Both can be cited from the
specification; each quote occurs once in it:

- "if the provided `taskId` does not correspond to an existing task"
- "Client-provided `taskId` values for creating new tasks is **NOT** supported"

One cost: with this sentence in the lesson, a later check by the owner in person needs another
second question.

### P3: right

With a `contextId` and no `taskId`, the answer made a second task in the same context. The first
task stayed in `TASK_STATE_INPUT_REQUIRED`. Lesson 02, step 6, says enough.

## Decisions (advice; the controlling session decides)

### D1. The register row that changes the owner check

Answer: approve it, but only for phases 2 and 3, and say that the owner did not confirm it.
Proposed row:

> | 2026-12-27 | R36 | Decided by the controlling session from two stand-ins (A15), not confirmed by the owner. Amends R7, R29 and the roadmap's close list for phases 2 and 3: the J2 questions go to one fresh agent that has read only the lessons; a wrong answer is a lesson fault and is fixed. The Result says "lesson tested, the owner's understanding not checked". Weaker: nothing checks what the owner understands, and an agent may answer from what it already knew. The owner is asked again at the phase 4 go/no-go. |

With it: change the roadmap's close list to point at the row. The owner's instruction about
stand-ins is already ask A15 in `mission.md`. It was given for one session only, so the row
should not read as the owner's own standing change.

Reason: a third waiver with no rule change would leave a written rule that nobody follows. Phase
4 needs the owner's go/no-go anyway, so the owner sees the row before it lasts longer.

Weaker in plain words: nothing shows that the owner can predict, explain or debug anything. The
"explain" and "change" parts of the old check are dropped. A right answer from an agent does not
show that the lesson taught it, as P2 shows.

Confidence: 65%. If wrong: the owner wanted to keep the check personal. A later row restores it,
and the record stays honest, but phase 2 will already be closed and tagged.

### D2. Move `main` and push the tag

Answer: yes, as a fast-forward only (`main` is an ancestor of the branch today), with these
conditions:

1. The commit that `main` moves to already says `- Status: closed`, with J1, J2 and J3 recorded,
   the D1 row in place and the README's phase status updated.
2. The whole gate and the branch's CI run are green on that commit, not on an earlier one.
3. After `main`'s CI is green, the run ID goes into the Result, as in phase 1. The tag goes on
   that last commit, once its own CI run is green.

Reason: this follows build order step 5 and condition E, and repeats what R30 and `lesson-01`
did.

Confidence: 90%. If wrong: a public `lesson-02` tag sits on a lesson with a fault. Fix forward
with a new commit; do not move the tag.

### D3. Delete the old local branches

Answer: yes, all ten. None holds work that is not in `main`.

- `phase-00-setup`, `phase-01-spec`, `p1-c8`, `p1-g8` and `worktree-agent-acaa85f4d4e07074c` are
  ancestors of `main`.
- `p1-agent` (1 commit), `p1-frames` (2), `p1-g9` (1), `p1-readers` (3) and `p1-relay` (2) are not
  ancestors. `git cherry main <branch>` marks every one of those commits `-`, so each has an
  equal patch in `main`. There are no merge commits among them.
- No tracked file cites a commit that only these branches hold.
- `git worktree list` shows only the repo root.

Record the five unmerged tips in the decision log: `754491b`, `de2c87d`, `dcaab66`, `75df2e2`,
`a5115fc`. Leave the branches on GitHub as they are.

Confidence: 95%. If wrong: a commit is restored from its tip hash while git still keeps it.

### D4. After the close: draft phase 3, or stop

Answer: stop, with a handoff.

Reason: a phase close is a clean break. The phase 3 spec is large (R23 expects a split), needs
fresh context, and should be read by the owner before it is approved. The notes for it are
already in the resume pointer.

Confidence: 70%. If wrong: some clock time is lost, and the next session reads the phase notes
again.
