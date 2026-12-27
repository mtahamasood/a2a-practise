# Phase 3: decisions the controlling session took

On 2026-12-27 the owner asked the controlling session, for that session only, to delegate the work to
subagents, to decide high-confidence, low-risk recommendations itself, and to log each with its
reason (A14, given again later the same day). The approval of the spec, scope, architecture and
anything irreversible stayed the owner's, until the owner handed the approval of this spec to two
stand-ins and the controlling session (A16).

| # | Decision | Reason | If it is wrong |
| --- | --- | --- | --- |
| 1 | One Opus agent at high effort drafts the spec with real probes; a fresh Opus agent at xhigh effort reviews it. | The facts are not in the controlling session's context, and the reviewer must be independent. | The review finds more to fix. |
| 2 | The draft is written on `phase-03-spec` in a worktree while phase 2's last commit waits. | The files are disjoint, and nothing is built before the approval. | The branch is rebased. |
| 3 | `main` moves to `04647a1` and `lesson-02` is tagged there, once `main`'s CI is green. | The owner first stopped this step, was told it was on hold, and then said "proceed as per best project alignment". The roadmap closes a phase with its tag, and phase 3 starts only after that. | A tag on a public commit: a fault is fixed forward, and the tag stays. |
| 4 | All 4 major and 11 minor findings of the spec review are folded in, by the draft's author. | Each was reproduced, and the author still has the probes to run the changed facts again. | The changed paragraphs are read once more before the owner sees the spec. |
| 5 | `lab-next` learns that a step is stored from a task store of the lab that signals after the SDK's public `save`, and not from an SDK method named for tests only (M2). | A public method is less likely to change, `mypy --strict` accepts it, and a test can hold it, so the mutation is caught. | About 12 lines more in `labagent/`. |
| 6 | The raw client of phase 3b runs the tour of lessons 01-04 (M4). | The roadmap asked for a raw client that also covers push; the split must not drop that unseen. | 3b is a little larger; its own spec can cut it in the open. |
| 7 | The spec argues for the split by the kind of change and not by size. | The review showed that the numbers alone do not carry it: phase 2 was approved unsplit at 3,000 lines. | None: the owner still decides on the split. |
| 8 | Two stand-ins (Opus xhigh, Sonnet high) read the corrected spec, not the first draft. | A16. The review's fixes change what they would be approving. | Some clock time. |
| 9 | The spec is approved for building, with the stand-ins' eight changes: `audits/owner-review-phase-03-spec.md`. | A16, A17. Both said yes, and no two of their changes contradict each other. | R37 says that the owner has not approved it in person; a new row can change it. |
| 10 | The register rows, roadmap and README lines of build step 1 go in with the approval, and the test helper `stream` goes to the builder of step 2 (a). Steps 2 (a), (b) and (c) start together. | Only (a) and step 3 need the helper, so nobody waits for it. | Step 3's builder finds it missing, and step 2 (a) is not done. |
| 11 | The code review runs while lesson 03 is still being written; the lesson gets its own review after. | The code was finished at `628cd35`, and phases 1 and 2 did the same. | A fix changes output that the lesson shows; G9 then names the block. |
| 12 | All 6 findings of the code review are fixed (1 major and 3 minor in the tests, 2 minor in the code), and the test helper `stream` gets a safety limit. | Each was reproduced with a fix that was tried. Without the limit a missing event would hang CI instead of failing it. | A very slow machine hits the limit; the message says so. |
| 13 | The learner walk and the lesson review run at the same time, on the same commit, and their findings are fixed in one pass. | It saves a round, and both name the same paragraphs. | The walk did not see the final text; the J2 stand-ins read it fresh after the fixes. |
| 14 | All 10 findings of the lesson review and all 7 of the walk are taken. D5 and C7 change with them. | Each was reproduced. The review confirmed that D5 itself gave away one Predict answer. | None: the gate and a fresh reader follow. |
| 15 | The lines that the stand-ins missed are added, and phase 3 closes in phase 2's order: `audits/owner-check-phase-03.md`. | A15, R36; both stand-ins agree. | A tag on a public commit: a fault is fixed forward. |
| 16 | The arrow of `stream cut by client` stays as it is. | The label is right, and changed viewer code at the close would need its own review. | A reader takes the agent for the one who left; the label says otherwise. |
| 17 | The session ends with a handoff after the close. | Both stand-ins, and the owner's rule to break at each milestone. | A few minutes for the pickup. |
