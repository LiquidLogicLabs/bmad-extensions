# ADR-0022 — An unattended run builds each epic in its own git worktree, when the project allows it

**Status:** Proposed (Task 4.7, 2026-11-17)
**Date:** 2026-11-17
**Spec:** §4.4, §13.5; plan `docs/superpowers/plans/2026-11-17-v7-phase-4-hooks.md`, Task 4.7

## Context

`l3io-execute` runs `bmad-build-auto` once per ticket. That skill refuses to start on a dirty
tree, judges the branch against the epic, and finishes by committing and verifying the tree
is clean (`step-01-clarify-and-route.md:60`, `step-04-review.md:171-174`). Two builds in one
tree each see the other's edits: one halts `dirty tree`, or commits the other's work. v7's
own guidance for parallel writers is separate folders or worktrees
(`docs/toolsmith/subagent-patterns.md:52`).

A worktree is a checkout of a commit. Measured on the fixture at `e435a22` (spec §13.5):
when the project commits `_bmad/`, a worktree runs `render_skill.py` and `tickets.py` from its
own `_bmad/`, `{project-root}` stays inside it, and pm_status resolves the project-wide state
root to the main checkout through `--git-common-dir`. When the project does not commit
`_bmad/`, the worktree has no `_bmad/scripts/render_skill.py`, and no v7 skill renders there.

l3io's build bracket is keyed by the agent session, and its token counts come from that
session's transcript, so two epics built in one session would share a key and a window.

## Decision

- Each epic of a wave runs on its own branch, `l3io/<slug>`, made from the run's base branch.
- When git tracks `_bmad/scripts/render_skill.py`, `_bmad/method/scripts/tickets.py` and
  `_bmad/l3io-pm/scripts/pm_status/__main__.py`, each epic gets its own worktree beside the
  checkout, and the epics of one wave run at once, up to `max_parallel_subagents`, each in its
  own agent session rooted in its worktree. `dispatch-plan.py` decides this from `git
  ls-files`, per project, every run.
- Otherwise epics run one at a time in the main checkout, each on its branch, and the plan
  says why (`parallel.reason`).
- The epic's retrospective runs in the same session, after its last build, so its measurement
  window holds only that epic's turns; the run also passes `--since`.
- An epic is merged into the base branch only after an accepted retrospective, and its tickets
  marked `done`; the main checkout's project state (events, calibration) is committed before
  each merge and at the end of the run.
- A branch already checked out elsewhere is another session's. The run never removes, resets
  or reuses that worktree; it halts.

## Consequences

A project that commits `_bmad/` gets parallel epics; one that ignores it gets a correct but
serial run, and is told so. The shipped `max_parallel_subagents` default stays 4: the planner
caps it at 1 where worktrees cannot run.

Committing `_bmad/` means everything that runs from it must leave it clean; pm_status writes
no bytecode for that reason.

Merges can conflict when two epics of one wave touch the same files. The run aborts the merge,
keeps the branch and worktree, and halts; resolving it is a code decision.

Cost if wrong: if a runtime cannot start a separate agent session, the wave's epics run one
after another in the orchestrator's session, which is slower but measured correctly.

## Amendment (2026-12-16) — at v7.2.1 a project that ignores `_bmad/` runs parallel too

**Decision changed:** each epic's worktree is created by `l3io-execute`'s
`scripts/epic-worktree.py add`, which copies into it every file of the main checkout's
`_bmad/` (and `.claude/skills/`, `.agents/skills/`) that git **ignores**, minus v7's render
cache. A worktree per epic is now planned whenever each file a build needs —
`_bmad/scripts/render_skill.py`, `_bmad/method/scripts/tickets.py`, the
`_bmad/method/scripts/frontmatter.py` it now imports from beside itself, and
`_bmad/l3io-pm/scripts/pm_status/__main__.py` — is committed **or ignored**
(`dispatch-plan.py` `worktrees_runnable`, `parallel.seeded` in the plan). Only a file that is
neither forces the serial run, because its copy would be an untracked change and
`bmad-build-auto` refuses a dirty tree. The rest of the decision stands.

**Why the copy, and not v7.2.1's own fallback.** v7.2.1 resolves `{project-root}` as "the
nearest folder containing `_bmad/`, from the working directory upward (in a linked git
worktree, fall back to walking up from the parent of `git rev-parse --git-common-dir`)"
(every v7 skill's `SKILL.md` preamble; `config_utils.find_project_root`; `tickets.py`'s own
docstring). So a worktree with no `_bmad/` no longer fails to render, as it did at the
original measurement: it silently resolves to the **main checkout**, and a build there would
read and write the main checkout's `{output_folder}` — the wrong tree, on the wrong branch.
That is worse than the old failure, and it is why the serial rule could not simply be
dropped. The copy makes the worktree's own `_bmad/` the nearest one.

**Measured** on a v7.2.1 fixture (`tests/fixtures/v7/make-fixture.sh 5b9138e6`, a project
whose `.gitignore` ignores `_bmad/`, a ticket title edited in the worktree only so the two
trees are distinguishable):

| In a linked worktree beside the checkout | without the copy | with the copy |
|---|---|---|
| `config_utils.find_project_root(cwd)` | the main checkout | the worktree |
| `tickets.py status epic-solo` (no `--project-root`) | the main checkout's tree | the worktree's tree, even when the main checkout's `tickets.py` is the one run |
| `render_skill.py --project-root <worktree> --skill bmad-build-auto` | — | exit 0; every path it prints is under the worktree, none under the main checkout |
| `resolve_config.py --key core.output_folder` | `{project-root}/_bmad-output` | the same, `{project-root}` now the worktree |
| `git status --porcelain` after seeding and rendering | — | empty |
| `git worktree remove` (no `--force`) | — | exit 0; the copy goes with it |

**Ignore rules, measured.** v7.2.1's `bmad setup` does not ignore `_bmad/`: it writes
`_bmad/custom/.gitignore` (`*.user.toml`) and `_bmad/render/.gitignore` (`*`, `!.gitignore`),
and v7's team-adoption guide expects `_bmad/` committed. Such a project takes the committed
path as before; the copy then carries only the personal `*.user.toml` files, which v7.2.1
would otherwise read read-only from the main checkout (configuration reference, "Multi-Repo
Workspaces, Worktrees, and Layer Stacking") — the same values either way. A project that
ignores `_bmad/` whole gets the full copy. Either way the copy is ignored in the worktree,
because the ignore rules are the committed `.gitignore`s and the shared `info/exclude`; when a
copied file is not ignored on the base branch, `epic-worktree.py` removes the worktree it
just made, deletes the new branch, names the paths and exits 1, and the run falls back to
serial for that wave.

**Consequences.** `max_parallel_subagents` now applies to every git project whose `_bmad/` is
committed or ignored, which is every project that passes step 02's clean-tree check. The
render cache is not copied: it is per checkout and v7 rebuilds it. The copy is `_bmad/` only, never
`{output_folder}`: a worktree's tickets are the ones its base branch commits, so a project
whose container `tickets/tickets.toml` git does not track (an ignored or never-added output
folder) runs serially too, and `parallel.reason` names the file (`dispatch-plan.py`
`store_committed`). The CLAUDE.md
"Parallelism" paragraph and the Repository Purpose summary of this ADR describe the new rule.
