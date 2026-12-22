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
