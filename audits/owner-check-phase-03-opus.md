# Owner check, phase 3 (Opus stand-in)

An agent standing in for the owner wrote this. It is not the owner. A second stand-in answers
separately, and this one did not see its report.

## Part 1: the owner check

### Answers written before anything was run

Only the three lessons had been read. `L02:67` means line 67 of lesson 02. These answers were not
changed later.

**1. A client subscribes to a task that waits for input. Another client answers with a
`tck-stream-artifact-text-` message.** The subscriber gets, in this order:

1. `task`: the snapshot, in state `INPUT_REQUIRED`, with the question in `status.message`.
2. Nothing for as long as nobody answers, except perhaps a `: ping` comment after 15 s.
3. `statusUpdate` `WORKING`.
4. `artifactUpdate` with one part, `Streamed text content`, with no `append` and no `lastChunk`.
5. `statusUpdate` `COMPLETED`.
6. The end of the stream.

There is no `SUBMITTED`, because the task is not new. The answering message itself does not come as an
event.

- Rests on: L03:228 (a `Task` comes first), L03:244 (any task that has not ended), L03:90-94 (what
  this message makes the agent send), L03:248-249 (each stream gets the same events as the others),
  L03:317-320 (a wait does not end a `SubscribeToTask` stream; the end of the task does).
- No lesson line: that the answering message brings no event of its own.
- Confidence: 80%. I am least sure of that last point.

**2. Two clients listen to one working task. One loses its connection. A third client cancels.** The
client that is still there notices nothing when the other one goes. At the cancel it gets one
`statusUpdate` `CANCELED`, and then its stream ends. It gets no error and no `artifactUpdate`.

- Rests on: L03:250-251 (leaving one stream does not touch the others), L03:248-249 (same events),
  L03:320 (the stream ends when the task does), L02:287 (a cancel makes the task `CANCELED`).
- No lesson line: that a cancel reaches a stream as a `statusUpdate`. I put it together from L03:110
  (`statusUpdate` says that the status changed) and L03:115 (a stream sends each change).
- Confidence: 90%.

**3. The text is `Paris Paris is the capital.`, and `ListTasks` shows one task too many.** The client
sent its message again with `SendStreamingMessage`, where it should have used `SubscribeToTask` with the
id of the first task. That started a second task, which made its artifact from the first piece on. The
client added the new pieces to the `Paris ` it had kept. The first task is still there, `WORKING`.
Coming back with `SubscribeToTask` and adding the snapshot to the old text would give the same text, but
no extra task. So the extra task is what tells the two mistakes apart.

- Rests on: L03:18-19 (what the two methods do), L03:229-230 (the snapshot is whole and nothing is
  sent again), L02:211 (a message with no `taskId` starts a new task), L02:68-69 (an agent *may* spot a
  message that it got twice, so it need not).
- No lesson line: "to send the message again after a drop starts a second task". No lesson warns
  against it in words.
- Confidence: 90%.

### What came back

Run with `curl` against an agent of my own, with no tap. Every stream read had a `timeout`. The agent
was stopped with SIGINT.

| Question | Result | Verdict |
| --- | --- | --- |
| 1 | `task` `INPUT_REQUIRED` with `Which city?`; then `statusUpdate` `WORKING`, `artifactUpdate` `Streamed text content` (no `append`, no `lastChunk`), `statusUpdate` `COMPLETED`; the stream ended. Run twice, once with the answer sent by `SendMessage` and once by `SendStreamingMessage`: the subscriber got the same. | right |
| 2 | The client that stayed had one event before the cancel, its snapshot. One second after the other had gone it still had one. At the cancel it got `statusUpdate` `CANCELED`, and its stream ended. Run twice: once a second subscriber was lost, once the client that had started the task. | right |
| 3 | After a drop at the first piece I sent the same message again. The joined text was `Paris Paris is the capital.` `ListTasks` went from 5 tasks to 6: one `COMPLETED` with three parts, and the first, still `WORKING` with `Paris `. | right |

For 3 I also tried the other mistake: subscribe, and add the snapshot to the old text. The text is the
same, and there is no extra task. So the extra task does tell the two apart.

**Score: 3 of 3 right. None was a guess. Each has one part with no lesson line behind it.** An agent
gave these answers, and it may have known A2A before. They say something about the lesson and nothing
about what a person understands.

### What the lessons should say

R36 counts an answer with no lesson line as a fault of the lesson. The first three are such parts. I
would add them before the close.

1. *From question 1.* No sentence says whether the answer of the other client shows up in the stream.
   After L03:251:
   > A message that another client sends is no event of its own here. The stream shows what the agent
   > does with it, and `GetTask` shows the message itself in `history`.
2. *From question 2.* No sentence says how a cancel looks to a client that listens. After that:
   > If any client cancels the task, each open stream gets a `statusUpdate` with `CANCELED` and ends.
3. *From question 3, and the most important.* The lesson says how to come back, but not what goes wrong
   otherwise. It also never says that the snapshot takes the place of what the client has. After
   L03:230:
   > So put the snapshot in place of what you have; do not add it. And do not send your message again to
   > come back: with no `taskId` it starts a second task, which makes everything from the first piece
   > on, while the first task stays. This agent does that even if the `messageId` is the same.
4. *Seen on the way; optional.* When the answer to a waiting task went by `SendStreamingMessage`, the
   stream of the client that answered began with a `statusUpdate` and not with the task. The phase's
   spec records this as a fault of the executors (*Scope*), but the lesson does not. A reader who goes on
   from experiment 2 and answers with a stream will see it, right after a walkthrough note that quotes
   "the stream MUST begin with the Task object". One sentence at the end of experiment 2 would be honest:
   > If you answer with `SendStreamingMessage`, this agent's stream begins with a `statusUpdate`. The
   > specification asks for the task first, so that is a fault of the test agent.

With 1-3 added, the lesson answers all three questions of J2. If the owner takes the check in person
later, it needs new questions.

## Part 2: decisions

These are a stand-in's answers. They are advice to the controlling session, and not the owner's consent.

### E1. May phase 3 be closed, `main` moved and pushed, and `lesson-03` tagged?

**Yes, in the order of phase 2, once the things below are done.** Confidence: 90%.

- Sentences 1-3 above, or a logged reason against one, and then the gate, the branch's CI and the
  diagram check on the commit that results.
- The Result says "lesson tested, the owner's understanding not checked", and quotes the owner's words
  that waive the check. Under R36 a stand-in cannot waive it, and I do not. The words are A15's. They
  came before phase 3 and were about phase 2's check first, so the Result should say that A15 is read as
  covering this one too. If the owner was not asked about phase 3's check separately, it should say that
  as well.
- The source of A17 is checked. `mission.md` lists its words as the owner's, and R37 leans on them. The
  background I was given marks the author of those words as not established. If they are not the owner's,
  A17 and R37 need a correction; A15 and A16 still stand.
- The Result is filled in: M1, M2, J1-J3, the review rounds, the CI runs. The roadmap gets its dated
  upstream-watch line.
- Order: `- Status: closed` in a commit, `main` fast-forwarded to it, `main`'s CI green, that run cited
  in a second commit, `main` moved to that one, and the tag there once its CI is green.

*Reason:* the exit criterion of the roadmap's row 3 is met, `main` is an ancestor of the branch, and
phase 3b may not start before this close. The authority for the push is A15 with the precedent of phase
2, not this report.

*If it is wrong:* a commit and a tag are public. A fault is fixed forward, and the tag stays. If the
owner did not mean A15 to reach this far, `main` holds a phase that the owner has not read. R37 says so
openly, and a new row can change it.

### E2. Is a not-done condition not met?

**Two are still open, both of them steps of the close, and one I could not see. I found none that is
broken.** Confidence: 90%.

Open:
- the Result cites no passed CI run of `main`;
- so there is none whose commit says `- Status: closed`; the Status is `open`.

Not seen:
- the gate's own word on lessons 01-03 (G9), which was still running when I wrote this.

Checked against `04647a1`, the end of phase 2:

| Condition | What I saw |
| --- | --- |
| TCK, its executor or the SDK edited | no: both submodules stand at their pins and are clean; the SDK's lock is unchanged |
| card, G5 allowlist or minimum changed | no: in `labagent/__main__.py` only the store changed; G5's files are untouched |
| a test or lesson block sleeps | no: one `asyncio.sleep(0)`, which the validation allows |
| a schema rule loosened, other than D3's | no: the diff of `labtap/schema.py` is D3's rule |
| a frame without a note | none in the lesson's expected output, 27 of 27 |
| lesson 01 or 02: diagram or output changed | no: only prose lines differ |
| the lesson says one of the three false things | no: L03:229, L03:275 and L03:161 say the opposite |
| run output tracked (G6), a check pending (G7) | no: both pass, and so does G8 |

I looked for races, and for an order fixed between two connections, in the lesson only. For the tests I
rely on the code review.

Not a condition, but not true any more: D6 in `requirements.md` still says that *Check yourself* asks
"which event said that the artifact was finished". The lesson now asks whether a client that stops there
knows that the task is completed. D5 and C7 were brought in line, and D6 was not.

M1 should be plain about size: about 1,830 lines were added (186 of code, 785 of tests, 863 of lesson
text and README), against an estimate of 1,500.

### E3. Draft the phase 3b spec in this session, or hand off?

**Hand off.** Confidence: 85%.

*Reason:* the owner's standing rule is to break at each milestone and when a session is long, and a
close is the cleanest break there is. Phase 3b also changes what the closed phases rest on: the card,
lesson 01's output and G5's allowlist. That deserves a fresh context.

The handoff should put in front of the owner what no person has confirmed yet: R36, R37, and the owner
checks of phases 0-3, of which none was taken in person.

*If it is wrong:* a few minutes to pick up again. A14-A16 were for this session only, so the next one has
to bring the 3b spec to the owner. I count that as a gain and not as a cost.
