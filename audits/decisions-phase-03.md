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
