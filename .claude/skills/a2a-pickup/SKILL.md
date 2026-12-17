---
name: a2a-pickup
description: Resume work in the a2a-practise repo (A2A learning lab) in a fresh session. Reads the resume pointer and the current phase's spec, checks git, pins, CI, usage and the upstream-watch date, enforces the spec-driven gates (no code before an approved spec, stop points, phase go/no-go), gives a 5-line status, then continues. Use in this repo instead of the generic pickup when the user says pick up, continue, where are we, or what's next.
---

# a2a-practise pickup

1. **Read.** Open the project memory `project-state.md` (the resume pointer) and nothing else from
   memory unless it says so. Then read, for the phase it names: its row in `specs/roadmap.md`, its
   `requirements.md` (*Build order* and stop points) and the *Result* of its `validation.md`. Read
   `specs/mission.md` only for the register rows, and `specs/tech-stack.md` only when the next
   step builds or reviews. The pointer's **Scope** limits bind until the owner changes them.
2. **Check.**
   - `timeout 20 git fetch --quiet`, `git status -sb`, `git worktree list`, `git log --oneline -3`;
     compare with the pointer's **Branches**.
   - `git submodule status`: each pin matches `specs/tech-stack.md`, with no `+` or `-`.
   - `gh run list --branch main --limit 1`: the latest CI run on `main` and its result.
   - Usage, with the `jq` line from `/a2a-handoff`. Stop launching agents at 90% of 5h or 85% of
     7d (5 points lower while agents run).
   - If HEAD differs from the pointer's last gate-green SHA and `scripts/gate.sh` exists, run it in
     the background under `timeout 1200`, with output in the session scratchpad, and report it when
     done.
   - Upstream watch: if the newest dated line under *Upstream watch* in `specs/roadmap.md` is
     more than 30 days old, put "upstream check due" under **Open**.
   Put every mismatch under **Open**.
3. **Reply** with five lines:
   - **Where:** phase, build-order step, spec approved or not, and scope limits
   - **Last done:** with SHAs
   - **Tree:** branch, clean or dirty, unpushed commits, pins OK, CI on `main`
   - **Open:** blockers, owner decisions, or "none"
   - **Next:** the step, with the model and effort it needs
4. **Stop** after the five lines, and say why, if any of these hold:
   - the current phase's spec has no owner-approval register row (spec-driven: no code before it);
   - a stop point in its *Build order* was hit, or the next phase (4-7) needs the owner's go/no-go;
   - the next step needs another model or effort than this session runs;
   - usage is past the stop line, or the pointer says to stop.

   Otherwise start the next step. Start a new `Cost log` line's "usage at start" from the reading in
   step 2.
