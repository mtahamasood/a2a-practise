# Owner review of the phase 3 spec: a stand-in's view (Opus)

This report was written by an agent (Claude Opus 5.6) standing in for the owner. The owner did not
read the spec for this review and did not approve it in person. The owner asked for two stand-ins
(A16). This is one of the two. It did not read the other one's report. What it says is advice to the
controlling session. It is not the owner's consent.

- Date: 2026-12-27
- Spec as of `7f0c410`: `specs/phases/03-streaming-and-push/`
- Run for this review: D1 written again from its text in a scratch copy, and all six steps through the
  tap. Not run: the gate, the TCK, D2-D4, the experiments, and the facts about phase 3b.

## Decisions

| # | Decision | Reason | Confidence | If it is wrong |
| --- | --- | --- | --- | --- |
| S1 | **Yes, with the four changes below.** | The lesson has one clear story: start a stream, lose it, let the agent go on, come back, see what was missed. All six steps gave what D5 says. The four changes are small and touch no design. | High, 90% | A flaw shows up in build step 4, when the lesson is written. The code of steps 2 and 3 would still be of use. |
| S2 | **Yes, split.** | Push is another idea: the agent opens the connection. It also changes the card, lesson 01 and G5, and streaming changes none of them. | High, 90% | One close too many. No work is lost. |
| S3, R37 | **Change.** | It says "Owner approved". The owner did not; two stand-ins and the controlling session did. | Very high | The register claims something that did not happen, in a public repo. |
| S3, R38 | **Accept.** | The learner has to hold the agent still. The TCK's own way is a sleep of 4 seconds. | High | Two behaviours and a small store are removed again. |
| S3, R39 | **Accept.** | That order holds inside a stream and not between two is a lesson of its own, and the diagram needs a fixed order to be checked. | Medium to high, 80% | One option of the viewer that is rarely used. |
| S3, R40 | **Accept.** | Leaving a stream is allowed, so it is no fault. The one gap, a half-close, is written down. | High | A broken stream passes the check in a case that no client of the lab makes. |
| S4 | **Keep R36 as it is.** | It still asks the owner first, and it says plainly that no person's understanding is checked. Undoing it would bring back a new exception at each close. | Medium to high, 80% | The core lab could end with no owner check ever taken. See nice-to-have 8. |

## What must change before building

### 1. R37 must say who approved

The row says "Owner approved the phase 3 spec". Use this in its place, and change "only when the
owner approves" above the table to match:

> Phase 3 spec approved under A16: two agents standing in for the owner gave feedback, and the
> controlling session weighed it and decided. **The owner has not read or approved it in person.**
> Phase 3 may be built. (The rest of the row stays.)

R36 is already written in this way.

### 2. Check where A17 came from

`mission.md` lists A17 as the owner's own words. The copy that this stand-in was given came with a
note that its author is not established. A14, A15 and A16 came without such a note. This stand-in
cannot settle it. The controlling session can look at its own record.

- If the owner typed it, nothing changes.
- If that cannot be shown, take A17 out of the list of the owner's asks, and add to R37: "A17 was
  recorded as the owner's words, and that could not be confirmed. The build starts on A16 and on the
  roadmap's rule that an approved spec may be built."

### 3. Step 4's block hides an error, and it is harder than it needs to be

The block in D5 works when all goes well. When step 4 is run a second time, the agent answers with
error `-32004`, and the block prints **nothing at all** and ends with status 0 *(run)*. The reply is
one line of JSON with no line end, and `while read` drops such a line. A learner who makes a mistake
sees silence.

It also asks a learner who knows `curl` to read a function, a `while` loop, a `case` and nested
quotes. The block below does the same with the `sed` line that step 2 has already shown. It reads
from top to bottom in the order in which things happen: print up to the snapshot, send the message,
print the rest. It gave the same events as D5's block 12 times of 12 with the CPU shared, it passed 5
times of 5 with the shell options that G9 uses, and it shows the error *(run)*. Use it in D5:

```sh
TASK=$(.venv/bin/python -m labtap.value runs/lesson-03.jsonl \
  'SendStreamingMessage event artifactUpdate' /result/artifactUpdate/taskId) &&
curl -sSN http://127.0.0.1:9998/ \
  -H 'Content-Type: application/json' -H 'A2A-Version: 1.0' \
  -d '{"jsonrpc":"2.0","id":4,"method":"SubscribeToTask","params":{"id":"'$TASK'"}}' |
{
  sed -u '/"task":/q'
  curl -sS http://127.0.0.1:9998/ \
    -H 'Content-Type: application/json' -H 'A2A-Version: 1.0' \
    -d '{"jsonrpc":"2.0","id":5,"method":"SendMessage","params":{"message":
         {"role":"ROLE_USER","messageId":"lab-next-2","referenceTaskIds":["'$TASK'"],
          "parts":[{"text":"go on"}]}}}' > /dev/null
  cat
}
```

Add to "What the texts must get right":

> Step 4 says in one line each what its three parts do: `sed` prints up to the snapshot, `curl` sends
> `lab-next-2`, `cat` prints the rest. It also says: if step 3 was left out, step 4 does not come
> back, because the agent waits for one more message. Press Ctrl-C, start the tap again, and go on
> from step 1.

(With step 3 left out, both blocks wait without end *(run)*.)

### 4. The lesson never says how a client knows that a reply is a stream

The spec's text speaks of events, but not of `Content-Type: text/event-stream` or of the `data:` lines.
Step 6 says "as plain JSON and not as a stream", and nothing that the learner sees there names the
difference. This lab is about what is below the SDKs, and phase 3b writes a reader for exactly this
format. Add to D5:

> Steps 1 and 6 use `-w '\nHTTP %{http_code} %{content_type}\n'`. Step 1 ends with
> `HTTP 200 text/event-stream; charset=utf-8`, step 6 with `HTTP 200 application/json` *(run)*.

> What makes a reply a stream is its header `Content-Type: text/event-stream`
> (`spec:docs/specification.md`, §9.4.2). Each event here is one line that starts with `data:`, and an
> empty line ends it. The header is there before the first event, so a client looks at it to know how
> to read the reply.

The builder picks a citation that occurs once; the media type alone occurs several times in that
file.

## Nice to have

1. Say what a client does when a stream ends: look at the last state. Ended: done. Waiting: answer.
   Anything else: the connection was lost, so subscribe again. The facts are all in D5, but the rule
   is not.
2. Say that a client looks for `streaming: true` on the card first. The learner saw the card in lesson
   01.
3. In "Read the trace", put the plain view first. It shows the real order, with `lab-next-2` above
   the piece that it let go. Then say why the next view groups by connection.
4. In step 2, tell the learner that they may also run the `curl` alone and press Ctrl-C after the
   piece. That is easier to believe than `kill $!`.
5. Rename the folder to `03-streaming` in build step 1. It holds no push, and `03b` will. Today only
   one audit file names it, so it is cheap now and dearer later.
6. One sentence for readers who know SSE: these events carry no `id:` line, so there is nothing to ask
   a replay with.
7. One sentence that the agent waits for its store only so that the lesson prints the same each time. A
   real agent promises no such thing.
8. At the close of 3b, the Result lists which owner checks the owner took. So far it is none of three.
   Keep the questions, so that the owner can still take them.

## The four questions

**Does the lesson teach what matters, in an order that a learner can follow?** Yes. The order is the
story of one lost connection. The most important point, a snapshot and no replay, is predicted
first, then seen, then checked with `GetTask`. What is missing is how a stream looks on the wire (must
4) and the rule for a client (nice-to-have 1). Nothing is there only to be clever, except step 4's
block.

**Is the machinery worth it?** Yes, on balance.
- `lab-stream` and `lab-next`: yes. Three pieces are the least that shows one seen, one missed and one
  new.
- `LabStore`: yes. Without it, the snapshot in step 4 may be behind, as the spec review measured. It
  is small, and the learner never has to touch it.
- `--by-connection`: yes, but it is the closest call. The plain view with `…` over the lines that vary
  would do for the timeline. The diagram must draw on GitHub from the same block,
  and a line of only `…` is no arrow (not tried). The option
  also shows that the protocol fixes no order between two connections. Its price is that the cause
  stands below its effect, and the spec says so openly.

**Is step 4's block fair?** Not as it stands. See must 3. Step 2's block is fair with one line about
`bash`: under plain `sh` it is a syntax error *(run)*.

**What would surprise the owner later?** A register that says the owner approved (must 1), an ask that
may not be the owner's (must 2), and a folder named for push with no push in it. The split should not
surprise: R23 announced it.

## The review's major findings

M1, M3 and M4 are in the text: the end of a stream, the line for each connection in the diagram, and
the tour of lessons 01-04. M2 is in D1 and C1. The store worked as D1 describes it *(run)*.
