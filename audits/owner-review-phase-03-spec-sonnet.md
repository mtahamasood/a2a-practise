# Owner review of the phase 3 spec, by a stand-in

**An agent standing in for the owner wrote this. The owner did not.** It was a Sonnet agent at high
effort (A16). It read the spec at `7f0c410`. It did not read the other stand-in's report.

## What I checked

- The four major findings of the spec review are in the text: the rule about where a stream ends, the
  store that says when it saved, the connection line in the diagram, and "lesson 01-04 tour".
- I ran the pinned agent, on free ports. A stream comes back as `text/event-stream`. Each event is a
  `data:` line and then an empty line. The lines end in CR LF. A `SubscribeToTask` on a finished task
  comes back as `application/json`, with error `-32004`.
- I left one quiet stream open. After 15 s a comment came, and the viewer showed `event no data`.
- The pinned spec and proto never name `Last-Event-ID`.
- I did not build D1. I did not run the two shell blocks of the spec again. The review ran them.

## Judgement

**Does lesson 03 teach what matters, in a good order?** Yes. The order is right: a whole stream, a
lost stream, work that nobody hears, the snapshot, the finished task. The three experiments earn their
place. Nothing is there only because it is clever. Three things are missing. The lesson does not say
what one event looks like on the wire. It does not say before Predict that the pause is the test
agent's habit. It does not say that a real client must keep the task id.

**Is the machinery worth it?** Yes. Timed pauses would race. With two pieces instead of three, the
learner would not see a missed piece inside the snapshot. Two terminals by hand could not be run by
the gate. `LabStore` is small, and it makes "saved" a fact and not a hope. `--by-connection` is needed
because the protocol fixes no order between connections.

**Is step 4's shell block fair?** Yes, if the lesson explains it. It uses a function, `while read` and
`case`. The spec does not ask for any explanation.

**Would anything surprise the owner later?** One thing. R37 says "Owner approved". The owner will not
have approved it.

**Would I have to guess when building?** Not much. The connection number is the one small gap (nice to
have 3).

## Decisions

| | Decision | Reason | Confidence | What breaks if it is wrong |
| --- | --- | --- | --- | --- |
| S1 | Approve: **yes, with the four changes below** | The design works and was run by the review. The four changes are wording, plus one format string in two blocks. | high | A fault shows in the learner walk and costs a fix round. |
| S2 | Split: **accept** | Push is another idea and changes the card, lesson 01's output and G5. Streaming stands alone. | high | One close too many. No code is lost. |
| S3 | R37: **change** (must 1) | An approval by stand-ins must not be written as the owner's. | high | The public record says something false. |
| S3 | R38: **accept** | The two behaviours and the store are the smallest way I see to hold and move the agent without sleeps. | medium | Some lab code is more than the lesson needed. |
| S3 | R39: **accept** | Without it, a lesson or a test would depend on an order that the protocol leaves open. | high | An option that nobody needs stays in the viewer. |
| S3 | R40: **accept** | A client may leave a stream. The row states the one cut that now slips through. | high | A stream broken by the agent after a half-close passes. No lab client half-closes. |
| S4 | R36: **keep** | The owner is still asked at every close, and a waived check is written as "not checked". | medium | Waiving becomes the habit, and no person's understanding is ever checked. |

## Must change before building

**1. `requirements.md`, "Register rows".** Start R37 like this:

> R37 | Phase 3 spec approved for building by the controlling session under A16, on the advice of two
> agents standing in for the owner; built under A17. **Not approved by the owner in person.** Phase 3
> is split: …

Change the line above the table to: "Proposed here, and added to `mission.md` when the spec is
approved (A16):"

**2. D5, say what `lab-stream` does before Predict.** Add to "What the texts must get right":

> Before Predict, the lesson says: "`lab-stream` is a habit of this test agent. It sends one piece and
> then waits. Each `lab-next` lets it make one more. It waits in the same way while a client still
> listens." A drop does not pause a task. A real agent does not wait for anyone to listen.

In D6, change Predict question 2 to: "the client leaves in step 2; does that cancel the task?"

*Why:* without this, a learner may think that the drop paused the agent. Questions 2 and 3 also need
this fact.

**3. D5, show what a stream is on the wire.** Add to the first bullet of "What the texts must get
right":

> The reply's `Content-Type` is `text/event-stream`. Each event is a line that starts with `data:`,
> and an empty line ends it. Steps 1 and 6 add `%{content_type}` to `-w`, so that the learner sees a
> stream in one and `application/json` in the other.

**4. D5, explain the two blocks.** Add after the step 4 block:

> Above each of these two blocks the lesson says in plain words what it does. Step 2 prints lines up
> to the first `artifactUpdate` and then ends `curl`. Step 4 reads the stream line by line; at the
> snapshot it sends `lab-next-2` and throws that reply away, and the trace keeps it. The lesson also
> says that a real client takes the task id from the stream's events and keeps it, because it needs
> that id to come back. The blocks here read it from the trace instead.

## Nice to have

1. One line in the lesson: A2A does not resume with SSE's `Last-Event-ID`.
2. Offer step 2 by hand (run `curl`, press Ctrl-C). Say that after 15 s the trace gains an
   `event no data` frame, which shifts the numbered notes.
3. D2: say that `<n>` in `connection <n>` is the number in the timeline's `conn` column, which starts
   at 0.
4. `tech-stack.md`, "Reference agent" row: name the lab's task store (R38).
5. For R36: the Result quotes the owner's words that waived the check. A stand-in cannot waive it.
