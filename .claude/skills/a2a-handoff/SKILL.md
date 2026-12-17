---
name: a2a-handoff
description: Safe break for the a2a-practise repo (A2A learning lab). Stops this session's lab processes, checks git and submodule pins, records where the spec-driven phase stands and its cost, and writes the resume pointer for /a2a-pickup. Use in this repo instead of the generic handoff when the user says handoff, wrap up, break, "safe to clear?", or before launching 3+ agents or a long review.
---

# a2a-practise handoff

The resume pointer is the private project memory `project-state.md` (never a tracked file: the repo
is public). The specs in `specs/` govern; this skill only records where the work stands.

1. **Running work.** If a background agent or task is still running, name it and stop: the break
   is not safe until it finishes. Then list what this session started and stop each one: background
   shells, Monitor watches, and lab processes (`ps -eo pid,etime,args | grep -E 'labagent|run_tck|scripts/gate.sh|tap'`).
   A reference agent or tap left listening is a defect. Confirm with `ps` that none is left; leave
   other sessions' processes alone.
2. **Git.** Run `git status -sb`, `git submodule status`, `git worktree list` and
   `git log origin/main..HEAD --oneline`. Report:
   - uncommitted or unpushed work: ask whether to commit and push it, never commit on your own;
   - a submodule line starting with `+` or `-`: a pin moved or is missing, which only a phase of
     its own may do (`specs/roadmap.md`, Upstream watch);
   - any untracked file under `runs/`, `.venv/` or `.tck-venv/` that git does not ignore (G6).
3. **Phase state.** The current phase is the lowest-numbered `specs/phases/*/validation.md` whose
   Result is not `Status: closed`. Note:
   - whether its spec has an owner-approval row in the `specs/mission.md` register (no code before it);
   - the step of its requirements' *Build order* reached, and any stop point hit;
   - which close obligations are done: review round, seen-to-fail records, learner walk, owner
     check, cited CI run of `main` (`gh run list --branch main --limit 1`).
4. **Cost.** Read usage:
   `jq -r '"5h \(.rate_limits.five_hour.used_percentage)% · 7d \(.rate_limits.seven_day.used_percentage)% · \((now-.seen_at)/60|floor) min old"' ~/.claude/usage_snapshot.json`.
   Append one line to the pointer's *Cost log*: date, phase, session hours, commits made, agent
   runs, usage at start and now. Phase Results take their D8 cost record from this log.
5. **Write the pointer.** Update `project-state.md` in this project's memory. Keep the *Cost log*,
   replace the rest, and end with:
   - **Phase:** number, build-order step, spec approved yes/no, stop point hit or "none"
   - **Done:** what this session did, with commit SHAs; last SHA where `scripts/gate.sh` passed
   - **Next:** the exact step, with model and effort (spec or review of a spec: Opus high; final
     review of a spec: Opus xhigh; build: Sonnet medium; review: a different model from the builder)
   - **Open:** owner decisions, a phase 4-7 go/no-go, stop points, or "none"
   - **Branches:** current branch, pushed yes/no, other live branches and worktrees
   - **Scope:** limits the owner set, or "none set"
   - **Published:** n/a, or what was pushed or tagged
6. **Records.** Check that the phase's Result and the roadmap's Upstream watch match what happened.
7. **Report** in four lines: safe to break (yes/no, why); anything to commit or push first; whether
   a full restart is needed (new or edited `.claude/agents/`, skills or settings: "exit and run
   `claude` again"); resume with `/a2a-pickup` in a new session.
