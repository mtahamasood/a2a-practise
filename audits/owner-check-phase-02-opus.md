# Owner check, phase 2: a stand-in's answers (Opus)

This report was written by an agent (Claude Opus 5.6) standing in for the owner. The owner did not do
this check in person. The owner asked for two stand-ins to answer every question meant for them.
This is one of the two. It did not see the other one's report.

## Part 1: the owner check

### Before running anything

The predictions below were written first, at 2026-12-26 22:45 UTC. Up to then the stand-in had read
only `docs/lessons/01-first-message.md` and `docs/lessons/02-task-lifecycle.md`. They have not been
changed since. What came back is recorded further down.

A model has seen A2A before, so each prediction says what the lesson gave and what came from
elsewhere.

**1. A task waits for input, and the client cancels it. What comes back?**

- Prediction: a `result`, not an error. It is the task itself, with no `task` key around it. Its
  state is `TASK_STATE_CANCELED`, and the HTTP status is 200. There is no `status.message`. The
  history holds two messages: the first one and the agent's question.
- Rests on, for the state: lesson 02 line 137, "The task has not ended"; line 140, the four states
  that end a task, and `INPUT_REQUIRED` is not one of them; line 632, a task that cannot be canceled
  is one "already completed, failed, or canceled". Step 8 (line 282) gives the shape of the reply.
- Rests on, for the history: line 178, where the question moved from `status.message` to `history`
  once the task went on. That was after an answer, not after a cancel.
- Confidence: 90% for the state, 65% for the history.
- Against it: the diagram in the Goal has an arrow `WORKING --> CANCELED` and none from
  `INPUT_REQUIRED`. It says that it shows "some states", not that it leaves out arrows.

**2. An answer is sent with a `taskId` that the agent never gave out. What comes back, and how many
tasks are there afterwards?**

- Prediction: a JSON-RPC `error` with HTTP 200, and no new task. The number of tasks is the same as
  before. The code is -32001, `TaskNotFoundError`.
- Rests on: line 563, "The refused answer changed nothing", for a refused `taskId` with the wrong
  context. Line 418, the `taskId` ties the message to "the given task", and here there is none.
- The code is not in either lesson. -32001 comes from knowing A2A already. From the lessons alone
  the guess would have been -32602 or "some error".
- Confidence: 85% that it is an error, 80% that no task is made, 75% for the code. This one is partly
  a guess: no line in either lesson says what happens to an unknown `taskId`. Lesson 01 line 354 even
  shows a failed call that leaves a task behind.

**3. A client answered the agent's question. The first task still waits, and `ListTasks` shows a
second task in the same context. What did the client leave out?**

- Prediction: the `taskId`. The client sent only the `contextId`, so the agent started a new task in
  the same conversation.
- Rests on: line 210, "This message has a `contextId` and no `taskId`, so it starts a new task in the
  old conversation", and line 379, "The `taskId` says which task this answers".
- Confidence: 97%.

### What came back

Run with `curl` against an agent of its own (`.venv/bin/python -m labagent --port 0`), not through a
tap. The agent was stopped with SIGINT afterwards. Every call had `A2A-Version: 1.0`. Every reply had
HTTP status 200.

**Score: 3 of 3 right. None wrong. One was partly guessed (2), and one detail was inferred (1).**

| Question | Predicted | Came back | Verdict |
| --- | --- | --- | --- |
| 1 | the bare task, `CANCELED`, no `status.message`, two messages in the history | the same; `GetTask` then returned the same task with the same `timestamp` | right; the history was inferred |
| 2 | error -32001, no new task | error -32001, "Task no-such-task not found", reason `TASK_NOT_FOUND`; 0 tasks before and 0 after on an empty agent, and 3 before and 3 after on a used one | right; the code was not from the lesson |
| 3 | the `taskId` | with only the `contextId`, a second task was made and `COMPLETED`; `ListTasks` showed both, and the first still `INPUT_REQUIRED` | right |

For question 3 the fix was run too. The same answer with the first task's `taskId` completed that task.

One thing seen on the way: after that fix, `ListTasks` put the older task first, because it was updated
last. So this run shows the sorting rule that step 9 says its own trace cannot show.

### What the lesson does not say

1. **An unknown `taskId`** (question 2). No sentence in either lesson covers it, so the code came from
   outside. A learner who mistypes an id will meet it. Lesson 01 even points the other way: there a
   failed call leaves a task behind. Missing, for example at the end of "The wrong context":

   > A `taskId` that the agent never gave out is refused too, with error -32001, `TaskNotFoundError`,
   > and no task is made: `spec:docs/specification.md` "does not correspond to an existing task" and
   > `spec:docs/specification.md` "values for creating new tasks is **NOT** supported".

   Both quotes occur once in the specification.
2. **Canceling a task that waits** (question 1). The diagram in the Goal is a little misleading. It
   says "Some states of a task", so a reader may think that only states are left out. It leaves out
   arrows too, and `INPUT_REQUIRED --> CANCELED` is one of them. Missing, at step 8: "You can cancel a
   task that waits for you, too. The diagram leaves out some arrows as well as some states."
3. **Where the question goes** (question 1). Step 4 shows that the question moved to `history`, but
   gives no rule. Missing, at step 4: "This agent moves the message in `status.message` to `history`
   when the state changes." That is what the SDK does (`sdk:server/tasks/task_manager.py`), not a rule
   of the specification.

Number 1 should be fixed before the close. Numbers 2 and 3 are one sentence each and worth adding.

### How much this proves

Little about understanding. The stand-in is a model that knew A2A before it read the lessons. Question 3
is almost answered by step 6 of the lesson. The useful result is the list above.

## Part 2: decisions

Read for this part: the mission, the roadmap, the review profile in `tech-stack.md`, phase 2's
validation and build order, the phase 1 close, the decision log and the learner walk of phase 2, and
git. The other stand-in's report was not read.

### D1. Change the rule for the owner check?

**Answer: yes, with the wording below.** A rule that has been waived three times out of three is not a
rule. An honest weaker one is better than a fourth waiver. But the row must not read as the owner's own
approval, because the owner has not seen it.

> | 2026-12-27 | R36 | From phase 2 on, a lesson test replaces the owner check (J2). One fresh agent that has read only the lessons predicts the phase's three questions in writing, names the lesson line behind each answer, and then runs them. A wrong answer, or one with no lesson line behind it, is a fault of the lesson and is fixed before the close. **This is weaker than an owner check: no person's understanding is checked any more, and a model may know A2A already, so its right answers prove little.** The Result says "lesson tested, the owner's understanding not checked", never "passed". The owner can take the check at any time, and can end this rule with a new row. Amends R7, R8, the roadmap's close list and `tech-stack.md`'s review profile. Decided under A15 on the advice of agents standing in for the owner; not yet confirmed by the owner in person. | A15; phase 2 J2 |

- Changed from the draft in `validation.md`: an answer with no lesson line behind it also counts as a
  fault. Question 2 above shows why. It was right, and the lesson still had a hole.
- The row alone is not enough. The roadmap's close list and the review profile in `tech-stack.md` both
  name the owner check, and must say the new rule.
- The owner should be asked to confirm R36 in person at the next chance, as R30 was confirmed.
- Confidence: 80%.
- If it is wrong: the lab loses its only check on a person, and it was agents who took it away. The
  repair is one new row, and the owner can still answer every phase's questions later.

### D2. Move `main`, push it, and tag?

**Answer: yes, on these conditions.** The history is a straight line, `main` is an ancestor of the
branch, and phases 0 and 1 closed the same way.

1. Everything is committed first: the lesson fixes, both stand-in reports, R36 with its two spec edits,
   and `- Status: closed`. The Result has J1, J2 and J3 filled in, and J2 is not called passed.
2. The whole gate is green after the last edit, and the branch's CI is green on that same commit. A
   green run from before the last lesson edit does not count.
3. `main` moves by fast-forward only. No force push.
4. `main`'s CI is green on the closing commit. A second commit puts that run's ID in the Result, and
   goes to the branch and to `main`.
5. `lesson-02` goes on that second commit, once `main`'s CI is green on it too. `lesson-01` was placed
   like this.

If `main`'s CI is red, there is no tag. Fix it with a new commit; do not reset `main`.

- Confidence: 95%.
- If it is wrong: a public `main` shows a faulty lesson until the next commit. A pushed tag is the one
  part that is awkward to take back, so it comes last.

### D3. Delete the ten local branches?

**Answer: yes, all ten, locally only.** None holds work that is missing from `main`.

- Five are ancestors of `main`: `phase-00-setup`, `phase-01-spec`, `p1-c8`, `p1-g8`,
  `worktree-agent-acaa85f4d4e07074c`.
- Five were cherry-picked. `git cherry main <branch>` marks every commit as already in `main`, and each
  has a commit in `main` with the same patch id:

| Branch | Commit, and its twin in `main` |
| --- | --- |
| `p1-agent` | `754491b` = `d4a0aa4` |
| `p1-frames` | `a9c04ab` = `8d5ec1f`, `de2c87d` = `3ab09cd` |
| `p1-g9` | `dcaab66` = `29eaef3` |
| `p1-readers` | `65c5d1b` = `9775711`, `7565d44` = `c7fed19`, `75df2e2` = `cb57023` |
| `p1-relay` | `8792820` = `5dc2923`, `a5115fc` = `fd96deb` |

- `git branch -d` will refuse these five, because it looks at ancestry and not at content. `-D` is right
  for them, and only for them. Use `-d` for the other five.
- Leave `phase-00-setup` and `phase-01-spec` on GitHub. That was not asked, and they do no harm.
- Confidence: 98%.
- If it is wrong: `git branch <name> <commit>` brings a branch back from the last commit in the table,
  for as long as git keeps the old commits (weeks, by default).

### D4. Go on to phase 3's spec, or stop?

**Answer: go on to a reviewed draft of the phase 3 spec, then stop with a handoff. No approval by
stand-ins, and no code.**

- Reason: a draft is not code, phase 3 is part of the core lab and needs no go/no-go (R6), and usage is
  low (3% of the 5-hour window, 58% of the week). But the approval should be the owner's own. Phase 3 is
  the one most likely to be split (R23), and that is a question of scope. After three phases with no
  check on the owner's understanding, reading that spec is also where the owner gets back in.
- Order: close phase 2, write the resume pointer, then draft. If the session's context is already large,
  hand off first and draft in a fresh session. The stand-in cannot see how large it is.
- Work on a branch of its own. The draft must answer three things that are already owed: split or not
  (R23), how chunked artifacts are shown (R21), and how push is tested, since G5 leaves the push
  delivery tests out (R14).
- Put R36 in front of the owner together with the spec.
- Confidence: 75%.
- If it is wrong: one draft and one review are spent, and the owner changes the scope. Nothing public
  breaks. If stand-ins approved the spec as well, a whole phase could be built to the wrong scope.
