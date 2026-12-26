# Phase 3: decisions the controlling session took

On 2026-12-27 the owner asked the controlling session, for that session only, to delegate the work to
subagents, to decide high-confidence, low-risk recommendations itself, and to log each with its
reason (A14, given again later the same day). The approval of the spec, scope, architecture and
anything irreversible stay the owner's.

| # | Decision | Reason | If it is wrong |
| --- | --- | --- | --- |
| 1 | One Opus agent at high effort drafts the spec with real probes; a fresh Opus agent at xhigh effort reviews it. | The facts are not in the controlling session's context, and the reviewer must be independent. | The review finds more to fix. |
| 2 | The draft is written on `phase-03-spec` in a worktree while phase 2's last commit waits. | The files are disjoint, and nothing is built before the approval. | The branch is rebased. |
| 3 | `main` moves to `04647a1` and `lesson-02` is tagged there, once `main`'s CI is green. | The owner first stopped this step, was told it was on hold, and then said "proceed as per best project alignment". The roadmap closes a phase with its tag, and phase 3 starts only after that. | A tag on a public commit: a fault is fixed forward, and the tag stays. |
