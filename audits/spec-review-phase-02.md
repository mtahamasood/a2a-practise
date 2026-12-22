# Spec review: phase 2 (a2a-practise @ 80ce3b4)

Reviewer: adversarial subagent (Opus), 2026-12-23. Scope: `specs/phases/02-task-lifecycle/*`. Contract: the constitution, the phase 1 spec and code it amends, the pinned A2A spec and proto, `a2a-sdk` 1.4.1; buildable by Sonnet-medium with no questions, checks that can fail, true facts, no more than the exit and the learner need.

**What I ran** (in a scratch copy of the commit; no whole gate): a literal D1 agent, D2-D4, and a literal D5 checker of about 100 lines; the ten steps and three experiments with real `curl` through the tap, written as a lesson with walkthrough and answers; G9 on lessons 01 and 02 together, twice; G5 once with the new executor in front; 190 frames of every TCK and `lab-` behaviour, unary and streamed, through the checker; 18 made-up messages through it and through Google's parser; the C1 mutant 100 times; 44 of the existing tests. "Draft" below means my scratch lesson and code.

**Counts:** 0 blocker, 4 major, 11 minor.

## Major

**M1. D1 does not say what three of the four behaviours do on a task that exists, and a literal build then shows the learner two states for one task.** The table says "task (if there is none yet)" for `lab-reject` only, while the text says "one task can meet both". Built as written ("creates the task already `WORKING`"), on a task that waits for input:
- `lab-work` replies `WORKING`; `GetTask` and `ListTasks` on the same id say `INPUT_REQUIRED`, and the new message is not in `history`. C1's "`WORKING` at once" is false there.
- `lab-ask` ("task, then `INPUT_REQUIRED`") sends a new Task over the old one, and the client's second message is missing from `history`; with the `lab-reject` condition it is there.
- `lab-message` gives error `-32006`, and the waiting task ends as `FAILED`.

Answering the question of step 3 with `lab-work` is something a learner may well try. A second builder would call `start_work` there: reply, `GetTask` and cancel then agree, 50 of 50 *(run)*.
*Fix (D1, after the table):* "On a task that exists, no behaviour creates one: `lab-ask` and `lab-reject` set the state, and `lab-work` calls `start_work` and then waits. `lab-message` with a `taskId` is refused by the SDK (`-32006`) and ends that task as `FAILED`, as the TCK's own Message does; accepted, and the lesson does not do it."
*Test (C1):* `test_work_lasts_until_canceled` runs on a new task and on one that waits, and compares the state in the reply with `GetTask`'s.

**M2. "What the texts must get right" tells the lesson to teach a conflict that is not there.** D6 says that §3.1.1 says "immediately", that "the proto, which is normative, says that `false` waits", and that the lesson "follows the proto and names the difference". But the specification's own §3.2.2, "Execution Mode", says the same as the proto: "Operations are blocking by default", and with `false` or unset "The operation MUST wait until the task reaches a terminal state … or an interrupted state". The loose sentences are in §3.1.1 and §3.3.3; the document contradicts itself, not the proto. A learner told otherwise learns something false about the spec.
*Fix (D6, second half of that bullet):* "§3.2.2 and the proto say it: by default the call waits, and with `true` it returns once the task exists (`spec:docs/specification.md` "Operations are blocking by default"). §3.1.1's "MUST return immediately" is the loose sentence; the lesson cites §3.2.2 and gives §3.1.1 one line."
The first bullet under Scope needs "The proto and §3.2.2 say".

**M3. Repeating a step breaks the rest of the lesson, and nothing tells the learner.** Both causes are design choices of D3 and D4. Reproduced through the tap:
- `labtap.value` without a number reads the *first* frame. Step 3 sent twice, then step 4: it reads the first task again, which is already finished, and gets `-32004`. Step 6 sent twice, then step 8: the cancel goes to the old task (`-32002`), and the new one stays `WORKING`.
- `#<n>` on `SendMessage request` shifts with one extra call: after a repeated step 3, the note of step 4 stands under the second `lab-ask-1`, and `labtap.show` still says "without a note: 0". D3 rejects frame numbers for exactly this.

*Fix (D4, first sentence):* "…the label as in D3, but without a number the **last** frame with it: a learner who repeats a step wants the newest id." *(D6, before the table)* "The lesson says, before step 1: to repeat a step or after a mistake, stop the tap, start it again and go from step 1. An extra call shifts the numbered notes and the answers." *(D3, Rejected)* "…frame numbers (any extra call shifts them; `#<n>` shifts only for calls with the same label)."
*Test (C5):* `ValueTest::test_the_last_frame_with_the_label_is_read`, mutation "take the first".

**M4. C9 cannot see a missing step, so most of the roadmap's exit rests on nothing that can fail.** C9 claims that the `run` blocks "send the ten steps", but its test is named after four commands and an answers block, and its mutation removes one of those. I took steps 1, 2 and 7 out of the draft (the Message, `rejected` and polling), with their notes and two questions. G9 passed, `labtap.show` said "without a note: 0", and a copy of lesson 01's test for the new commands passed. The exit asks for exactly those: "lesson 02 shows both".
*Fix (C9, add a check):* "`tests/test_lessons.py::LessonsTest::test_lesson_02_shows_every_step`: the replies in the lesson's `mermaid` expect block are, in order, those of D6's table." *(mutation, add)* "remove step 2 with its notes and question". G9 ties that block to a real run, and it is structure, not prose.

## Minor

- **m1** C1's second mutation survives a natural test. With `lab-work` started as `SUBMITTED`, the reply says `SUBMITTED` 100 times of 100, but a `GetTask` after it says `WORKING` 100 of 100 *(run)*. *Fix (C1):* "`lab-work`'s **reply** says `WORKING`, read from the reply and not from a later `GetTask`".
- **m2** The build order leaves out shared files and choices, as phase 1's did (its m10):
  - `gate.sh` puts every `tests/test_*.py` that is not in its `e2e` list into G3. `gate.sh --list` with the two new files shows both there, so D5's "G4 records" would be false.
  - `tests/launcher.py` (`send_message` takes no `taskId` or configuration) is wanted by (a), (b) and step 3, and `tests/traces.py` by (b) and (c).
  - `mypy --strict` rejects the imports of `google.protobuf`, `google.api` and `grpc_tools` *(run)*: an ignore or a stub package is not decided. `protobuf` is imported directly too and is not named as a dependency.

  *Fix (step 1):* "The branch also gets: a `call(url, method, params)` helper in `tests/launcher.py`; `ignore_missing_imports` for the three modules in `pyproject.toml`; `protobuf` with the other two dependencies; in `tech-stack.md`, rows for the schema check and for the lab executor (R33, R35). Track (a) adds `tests.test_executor` to `gate.sh`'s `e2e` list, step 3 adds `tests.test_schema_e2e`. `tests/traces.py` belongs to (b); (c) keeps its frames in its own test."
- **m3** D3 does not say where a plain note goes when the first frame has its own. Phase 1's D6 prints it "under the first frame with the label", so one builder never prints it (and counts it as used), another prints it under the next frame. *Fix:* "The plain note is printed under the first frame that has no note of its own. If every such frame has one, the plain note is listed as not used."
- **m4** `#<n>` in answers files is more than the lesson needs: all of D7's evidence is in replies, and in the draft each reply's label occurs once. Only request notes need it. *Fix:* cut it from D3's second bullet and from C4 (two tests); keep it in notes, and in `labtap.value` only if a lesson uses it.
- **m5** Predict 3's evidence does not test its answer. I changed the `contextId` in step 4's reply in a trace, and that question still matched. *Fix (D7):* "evidence: in step 9's reply, `/result/tasks/1/status/state` is `TASK_STATE_COMPLETED`: the list for step 3's context holds step 4's task."
- **m6** "Newest first" (step 9) is the wrong rule. §3.1.4: "most recently updated tasks first". Task A made, task B made, then A answered: the list is A, B *(run)*. In the lesson both readings give the same order, so a learner keeps the wrong one. *Fix:* "2 tasks, the last updated first", and a line under "What the texts must get right".
- **m7** D5 leaves points on which two builders differ. *Fix (D5, end of the rules):*
  - "The walk also checks the type of plain values, because Google's parser gives no JSON pointer (it says `Failed to parse parts field: …`), and C6 wants one. A fault that the walk names is not printed again from the parser."
  - "`optional` fields are one-field oneofs in the descriptor (`_history_length`) and are not `oneof`s here. Keys of a `map` are free, its values are checked."
  - "A required string may be `""`: §3.1.4 demands that of `nextPageToken` on the last page."
  - "The TCK behaviours that work" → "every prefix in the executor but `test-resubscribe-message-id`, which sleeps 4 s; the three that answer with an error are recorded too". (All pass *(run)*.)
- **m8** The size is likely low. The estimate doubles the bare code, "and more" (2.3 times), where it says itself that phase 1 came to 3.5 times. The draft lesson has 467 lines with no prose at all, and its notes and answers 83 in the shortest form; lesson 01 has 225 lines of prose for three steps. *Fix:* "about 1,000 of code, 1,100 of tests and 900 of lesson text, 3,000 in all", in R32 too. Still no reason to split.
- **m9** D7's file list forgets `runs/lesson-02-experiments.jsonl`. The list stands in four places. *Fix:* "`README.md`, `tech-stack.md` (G9), `docs/lessons/01-first-message.md` (its end) and lesson 02's end name the ports and all files that the gate replaces."
- **m10** R36 stands among the rows to add "when the owner approves", while J2 says that the owner "is asked once" if the check is waived again. Approving the spec would approve the substitute in advance. *Fix:* take R36 out of the list ("proposed only if J2 is waived"), or ask the owner now.
- **m11** "In A2A it only names the message" is not quite true: §3.3.1 lets agents "utilize the messageId to detect duplicate messages". *Fix:* "In A2A it names the message, and an agent may use it to spot a duplicate; it never chooses what the agent does."

## Verified, no defect

- **D1.** `WORKING`, `WORKING`, `CANCELED` 100 of 100. Exit 0 with such a task open, in 0.3 s and 0.9 s; 5.3 s with a client still waiting on it. The Message has a `contextId` and no `taskId`, and leaves no task. No TCK `messageId` starts with `lab-`.
- **G5** with the executor in front: 76 passed, 144 skipped, no new skip reason, loopback only, 38 s.
- **Lesson 01** is unchanged: all its blocks pass G9 with the new executor and labels. No existing test needs a change for D2: `tests.test_frames`, `test_show`, `test_answers`, `test_check_trace`, `test_tap_e2e` and `test_e2e` pass.
- **G9 on lesson 02.** The heredoc with `labtap.value` works under `bash -eo pipefail`, each block by itself; a missing value fails the block. Both taps run together, and ports 9996-9998 are free again for the next lesson. Two runs gave the same 20 labels. Both lessons take 7 to 10 s.
- **The ten steps and three experiments** return what D6's tables say, and so do both SDK faults in Scope (no reply to a message on a `WORKING` task, in 5 s; `metadata.errors` is a list). J2's three questions have clear answers: `CANCELED`; `-32001` and no new task; the `taskId`.
- **The spec's text.** §3.1.1 lists `UnsupportedOperationError` for terminal states; §3.1.5, §3.3.1, §3.4, §5.7 and §9.5 say what the draft says; the five quoted fragments occur exactly once; the proto calls `INPUT_REQUIRED` interrupted.
- **D5** can be built with the packages in `uv.lock`, in a pool of its own, with well-known types. 190 frames, no fault, with only D5's exception. That stop point is worth keeping and will probably not fire. Google's parser alone passes 8 of C6's 11 kinds of fault, so C6's first mutation is caught. A changed proto changes the verdict (C8). Nothing was written in `vendor/`.
- **C2-C8** otherwise name tests that can catch their mutations. G7 lists 29 pending checks and passes.

## Not covered

The whole gate and CI; G8 on lesson 02's real citations; how the state diagram draws (J3); a learner's reading of the finished text (J1); the seen-to-fail runs of C2, C4 and C7, judged by reading; `SubscribeToTask` on a live task; phase 1's 5-hour usage figures.
