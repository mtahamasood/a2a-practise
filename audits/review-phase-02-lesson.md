# Phase 2 review: the lesson texts

- Reviewer: independent adversarial reviewer (Claude Opus 5.6); did not write these texts
- Date: 2026-12-23
- Commit: 970ced0, branch `phase-02-spec`
- Scope: lesson 02, its answers and walkthrough, its two tests, and the lines that commit changed in
  `README.md`, `specs/tech-stack.md` and lesson 01. `labtap/` and `labagent/` have another reviewer.
- Contract: phase 2 D6, D7, C9 and the not-done conditions; phase 1 D8, D10-D12; `mission.md`

## What I ran
- All 23 `run` blocks in order, foreground ones in one shell, both taps up, ports moved: all match.
- A repeated step 6, then the restart that the lesson prescribes; a repeated call in the experiments.
- `SendStreamingMessage` for the lesson's prefixes; an empty `taskId`; `GetTask` after each cancel.
- Every citation read in its source. Four mutants of C9 on a copy. The replacement texts below: put
  into a copy together, all 23 blocks match and every citation resolves (L8's sentence was not in it).
- Runs used a copy of 970ced0: the working tree was changing during the review.

## Counts
Blocker 0, major 2, minor 9. Line numbers without a file are the lesson's.

## Major
### L1 `docs/lessons/02-task-lifecycle.md:9-16, 490-491` - tasks do not start as the diagram says
"The diagram in the Goal shows the moves that this lesson and its experiments make". Not so. By
stream, `lab-ask`, `lab-reject`, `tck-artifact-text` and `tck-complete-task` each send
`TASK_STATE_SUBMITTED` first. Only `lab-work` is born `WORKING`. The three other start arrows are
moves that this agent never makes, so a learner takes a wrong rule into phase 3. Leaving `SUBMITTED`
out is in the contract; saying that these are the moves made is not. Line 9 becomes:
> Some states of a task, without `TASK_STATE_`. Most tasks here are `SUBMITTED` for a moment first:

Lines 490-491 become (this wording goes with L3; if L3 is not taken, drop `REJECTED`):
> The diagram in the Goal shows less. It adds `FAILED`, which nothing here reaches, and leaves out
> `SUBMITTED`, `REJECTED` and `AUTH_REQUIRED`. This agent creates each task as `SUBMITTED`,
> except for `lab-work`, and moves it on before it replies, so your trace never shows that state.

### L2 `tests/test_lessons.py`, C9 - "every frame has a note" cannot fail
I removed the `ListTasks reply` note from the walkthrough and from the lesson's expected output, and
wrote `without a note: 1` there. Both C9 tests pass and all 23 blocks match. That is a not-done
condition with no check. Add to `test_lesson_02_shows_notes_check_schema_and_answers`:
```python
        last = "frames: 20; without a note: 0; notes not used: none"
        ends = [(b.expect or [""])[-1] for b in lesson.blocks if "show --notes " in b.script]
        self.assertEqual(ends, [last])
```
It passes on the lesson and fails on the mutant (run). C9 also passes with all three experiments
deleted; it does not claim them, so that is only noted.

## Minor
### L3 `:15, :23`, `README.md:20-22, 48-49` - the answer to predict-refusal is given before the question
The author is right. A diagram of task states with `[*] --> REJECTED --> [*]` answers "Is the reply
an error or a task?". The README, read first, does it twice. D6 wants the states in a small diagram,
not all of them (`SUBMITTED` and `AUTH_REQUIRED` are missing already). Delete the two `REJECTED`
lines from the diagram, and after line 117 add:
> The diagram in the Goal left this state out, so that you could predict it.

README: "takes tasks through their states, from the first message to the end." and "You send messages
that leave a task waiting, working or completed, and you ask about tasks, list them and cancel one."

### L4 `:582-626` - "The task is the same after the second call" is shown by no block
True (`GetTask` after each cancel gives the same body, same `timestamp`), but not shown. After `done`
add this, change line 582 to "Start work, then cancel it two times and fetch it:", and add a third
reply, equal to line 614 but with `"id":7`, to the expected output:
```sh
curl -sS http://127.0.0.1:9997/ -H 'Content-Type: application/json' -H 'A2A-Version: 1.0' \
  -d '{"jsonrpc":"2.0","id":7,"method":"GetTask","params":{"id":"'"$WORK"'"}}'
```
> Both hold here. The last reply is the first one again, with the same `timestamp`: the second cancel
> changed nothing in the task. Only its reply was different.

The next experiment then has id 8 (lines 637 and 645) and `frame 15` (line 647).

### L5 `:41, :173-174` - "history is the list of messages in it" is not A2A's rule
Section 3.7 says the agent decides which messages it keeps. The learner's own step 3 also differs:
the question is in `status.message` and not in `history`; nothing says that it moved. Line 41: "A
task's *history* holds the messages in it that the agent kept." Lines 173-174:
> `history` now holds both sides: your first message, the agent's question and your answer. In step 3
> the question was only in `status.message`. This agent keeps every message; another may not:
> `spec:docs/specification.md` "not all Messages are guaranteed to be persisted in the Task history".

### L6 `:91-93` - who chooses between a Task and a Message is not said
Steps 1 to 3 send the same `hello`, and the text explains the Message by "a simple request". The clause
beside it says that the agent MAY do either. "Nothing to ask about later" is too wide: the `contextId`
can go on. Lines 91-93:
> The reply holds a `message` and no `task`. The agent chooses between the two, and a simple request
> needs no record of work: *(citation as now)* There is no task to ask about later.

### L7 `:138-139, :210, :340` - three clauses are pointed at badly
- The four ends are cited to a clause on streams, which the lesson has not met, cut before the names.
  Use `spec:docs/specification.md` "The operation MUST wait until the task reaches a terminal state (`TASK_STATE_COMPLETED`, `TASK_STATE_FAILED`, `TASK_STATE_CANCELED`, `TASK_STATE_REJECTED`)".
- "One sentence of the specification": section 3.3.3 says it too. "Elsewhere the specification reads as if".
- "It is what the specification lists" has no pointer; the cited table row gives only the number. The
  clause occurs twice, so G8 cannot take it: "Section 3.1.1 of the specification lists it, under
  Errors, for a message to a task in a terminal state, so the agent is right."

### L8 `:72-73, :506-507` - the recovery rule does not fit the experiments
A repeated "wrong context" call gives `frame 15` where line 647 says `frame 13`. "Go on from step 1"
is the wrong place then. After line 507 add:
> To repeat a call here, stop this second tap, start it again and go on from the wrong context: an
> extra call changes the frame number at the end.

The main recovery works: 20 frames, all noted, all answers right.

### L9 `:151-158` and nine more blocks - a missing value looks like success
If `labtap.value` finds nothing (a step skipped or failed), a terminal still runs `curl`, with
`"taskId":""`. In step 4 the agent then completes a new task, and the reply looks right. End each
`…=$(…)` with ` &&`, so that nothing is sent. G9 does not see this: it stops at the first error.

### L10 `:157` - the answer to "Which city?" is "hello"
Three later replies show it back. Send `"Paris"`: it has as many letters, so no size changes. Lines
157, 163, 194 and 301, only in the `tck-artifact-text-1` message.

### L11 Length: 701 lines; 335 are not fenced, 219 of them are not blank (lesson 01: 148)
Most of the growth is ten steps and their output, which D6 and C9 fix. What can go, about 30 lines:
- The answers' expected block, lines 673-696: `predict-message: …`, `…`, `    in your trace: …`. G9
  accepts it, and a wrong value still fails, by exit status. Saves 21.
- Lines 499-502, what `ListTasks` sorts by in the SDK and where step 4's text comes from. Saves 4.
- Lines 314-316, `nextPageToken`: paging is out of scope. Keep "`GetTask`, or … shows them". Saves 2.
- Line 239 and the second sentence of 346-347 repeat what was said. Saves 2. Line 454, "more than a
  card fetch": there is none here; say "`labtap.check`, as in lesson 01:".
Keep the notes and the check of the experiment's task: they carry the learning.

## What held up
- Every citation but those in L7 supports its sentence. The binding points of D6 are right:
  `INPUT_REQUIRED` waits, `messageId` rule, sort order, blocking, artifacts, -32004, -32002.
- Walkthrough: 20 frames, the right note under each, none unused. Answers: all correct, and the
  evidence tests them; an extra task or a lost context changes the `tasks 2` label.
- C9 fails without the schema block and without step 2. No block sleeps or races.
- README, tech-stack and both lesson ends name the replaced files correctly.

## Not covered
- `labtap/`, `labagent/`, the full gate, G9 on ports 9996-9998, J1, J3, and shells other than bash.

## After the review

Added by the lesson's author. L1-L11 are all fixed in `b897404`, with the texts above; none was
disputed or left out. L1 is in the form that goes with L3. L4's added `GetTask` is written like the
lesson's other requests, so it also prints the HTTP status, and its two `curl` commands are chained
with `&&` (L9). The next experiment's request id and frame number are 8 and 15.

Checked on `b897404`, over the changes of `b06bc9a` and `30f0948`: citations, `tests.test_lessons`
and `tests.test_citations`, `tools.no_run_output`, and `tools.lessons` twice with the same labels.
Seen to fail, each mutation reverted:
- C9, the schema block on the lesson's trace removed: `test_lesson_02_shows_notes_check_schema_and_answers`.
- C9, step 2 removed with its notes, question and arrows: `test_lesson_02_shows_every_step`.
- L2, the `ListTasks reply` note removed and the count set to 1:
  `test_lesson_02_shows_notes_check_schema_and_answers`.

Not run again: the reviewer's probes of a repeated or skipped step (L8, L9).
