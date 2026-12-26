# Phase 2: decisions the controlling session took

On 2026-12-23 the owner asked the controlling session, for that session only, to delegate the work to
subagents, to decide high-confidence, low-risk recommendations itself, and to log each with its
reason. The approval of the spec, scope, architecture and anything irreversible stay the owner's, and
so do the stop points and the owner check (J2).

| # | Decision | Reason | If it is wrong |
| --- | --- | --- | --- |
| 1 | The controlling session writes the spec itself; one fresh Opus agent at xhigh effort reviews it. | The facts were already in its context, so a writer agent would have had to find them again; the reviewer must be independent. | The review finds more to fix. |
| 2 | All 4 major and 11 minor findings of the spec review are folded in. m4 is taken as a cut: `#<n>` stays in notes only. | Each was reproduced, and the changes are small; m4 removes code that the lesson does not need. | A later lesson needs `#<n>` in answers, and adds it then. |
| 3 | Builders share the repo root on `phase-02-spec` instead of a worktree each, and commit by explicit path. | Their files are disjoint by the spec's build order, and phase 1 did this without a clash; each worktree would cost a bootstrap. | A stray edit shows in the whole gate after the step. |
| 4 | `labtap.value` escapes control and non-ASCII characters, refuses a malformed pointer with exit 1, and takes `status` as a pointer. | D4 left them open; they follow what the viewer and the answers tool do. | A learner reads an escaped id; ids are ASCII here. |
| 5 | D5 is made exact in two places: `null` is allowed in every `Struct` or `Value` field, and an unended event at a stream's end and a trace with no frames are faults. | Both follow from D5's own words, "any JSON" and "a frame that could not be checked must not look checked". | A trace that was fine is named as faulty, and the line says why. |
| 6 | The builder of lesson 02 starts before step 3 has run, though the build order puts step 3 first. | It needs only D1-D5, and step 3 can change the lesson only through its stop point. | If step 3 stops, some lesson text is written again. |
| 7 | The 5-hour usage limit is not applied in this session. | The owner said so on 2026-12-23: "ignore 5h session limits for this session nalone". The weekly limit stays. | None. |
| 8 | The code review runs while lesson 02 is still being written, and the lesson has its own review after. | The code was finished at `cc511d6`; phase 1 did the same. | A fix changes output that the lesson shows; G9 then names the block. |
| 9 | All 12 findings of the code review are fixed. Two limits of the schema check are accepted: a bad date or a huge number in `metadata` shows only once the frame's other faults are gone, and JSON nested hundreds of levels deep is reported as too deep to check. | In both cases the frame is still named as faulty, so nothing passes unseen. | A learner fixes one fault and then sees the next. |
| 10 | The lab executor's two extra behaviours, the new labels and the place of the schema check are proposals in the spec (R33-R35), not decided here. | They widen R27 and amend phase 1, so the owner approves them with the spec. | None: nothing is built before the approval. |

On 2026-12-27 the owner gave the same instruction for the session that closes the phase.

| # | Decision | Reason | If it is wrong |
| --- | --- | --- | --- |
| 11 | J3 was checked with a script that waits for GitHub's diagram frames, in a window tall enough for the longer one. | The usual screenshot tool closes before the frames load, and a frame taller than the window is captured blank. | None: both diagrams were seen drawn, at desktop and mobile width. |
| 12 | While the learner walk runs, one fresh agent that has read only the two lessons predicts the three J2 questions and then runs them. | It tests the lesson at once, and a wrong answer is fixed together with the walk's findings. It does not replace the owner check, and no rule is changed by it. | The run is spent for nothing if the owner does J2. |
| 13 | All seven findings of the learner walk are fixed, in one commit, by the controlling session and not by a builder. | Each is one or two lines of prose; a brief for a builder would have been longer than the edits. | The whole gate and G9 run on the result, so a broken block or citation shows. |
| 14 | One detail that the J2 test agent missed stays out of the lesson until the owner check has been answered. | The added sentence would give away part of an answer to whoever takes the check. | None: it is added before the phase closes. |
| 15 | Under A15, J2 and the three decisions of the close go to two stand-ins in one brief, the lessons first and the specs after. | One brief for all four saves a second pair of agents, and the order keeps the specs from giving away J2. | A stand-in reads ahead; its report says what it read. |
| 16 | The four questions to the owner are settled in `audits/owner-check-phase-02.md`, from the two stand-ins' answers. | A15. | R36 is marked as not confirmed by the owner in person; one new row undoes it. |
| 17 | Before a push, the independent parts of the gate run at the same time from a scratch script; `scripts/gate.sh` is unchanged and CI runs it as it is. | 68 s instead of about two minutes, with the same commands. | The parts disturb each other and one fails; CI, which runs them in order, then shows it. |
