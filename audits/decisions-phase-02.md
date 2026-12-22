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
| 4 | The lab executor's two extra behaviours, the new labels and the place of the schema check are proposals in the spec (R33-R35), not decided here. | They widen R27 and amend phase 1, so the owner approves them with the spec. | None: nothing is built before the approval. |
