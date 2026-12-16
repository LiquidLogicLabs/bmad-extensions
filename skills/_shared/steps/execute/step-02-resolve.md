# Step 02: Resolve the store, the scope and the run plan

This step decides what the run builds, in which order, and where. It writes nothing but the
commit of l3io's own project state (§2). Everything it decides comes from v7: the store and the
tickets from `tickets.py status`, and the order from `plan-graph.py waves`. `dispatch-plan.py` turns those into the plan the rest of the run
follows; it never runs a build.

## 1. Parse the scope

Inspect the text that follows `/l3io-execute`:

| Argument | Scope | Bind |
|---|---|---|
| none | the active container (`core.active_initiative` from the config resolved in step-00: an initiative, a program's child initiative, or a standalone epic) | `{scope_flag}` = `--initiative {initiative_dir}` |
| an initiative folder | that initiative | `{scope_flag}` = `--initiative <folder>` |
| a program folder (`program-<slug>`), or a parent initiative | its initiatives, one at a time, in wave order (§4a) | `{scope_flag}` = `--initiative <folder>` |
| a standalone top-level epic (`epic-<slug>` directly under `{output_folder}`) | that epic, as one wave | `{scope_flag}` = `--initiative <folder>` |
| an epic folder of an initiative (`<initiative>/tickets/epic-<slug>`) | that epic alone | `{scope_flag}` = `--epic <folder>` |

A folder is resolved against `{project-root}`, then against `{output_folder}`. With no argument
and no active initiative, or with a folder that does not exist, output:

```
Usage:
  /l3io-execute                      — run the active initiative
  /l3io-execute <initiative folder>  — run one initiative, wave by wave
  /l3io-execute <program folder>     — run a program's initiatives in their order
  /l3io-execute <epic folder>        — run one epic, standalone or an initiative's
```

BLOCKED: no initiative to run — name a folder, or set active_initiative.

A program (`type: program`, its initiatives nested in its `tickets/` folder) or a parent
initiative (one whose `tickets/tickets.toml` lists `[[initiative]]`) is run one child initiative
at a time, in the order `plan-graph.py waves` gives over it: §4a.

## 2. Start from a clean main checkout

`bmad-build-auto` refuses a dirty tree (`step-01-clarify-and-route.md:60`). First commit
l3io's own project state — hooks that ran since the last commit (Sofia's estimates, an earlier
run's events) may have left it modified — then check:

```bash
uv run {skill-root}/scripts/close-commit.py state --project-root {project-root}
git -C {project-root} status --porcelain
```

If `status` prints anything, the remaining changes are the user's, and they are not ours to
commit or stash:

```
BLOCKED: the working tree is not clean — commit or stash these first: <the paths>
```

## 3. Locate Sofia

The tracker procedures are `bmad-agent-po`'s own (its `board.md`); this run follows them, it
does not reimplement them. Find her skill root:

```bash
for d in "{project-root}/.agents/skills/bmad-agent-po" "{project-root}/.claude/skills/bmad-agent-po" \
         "$HOME/.agents/skills/bmad-agent-po" "$HOME/.claude/skills/bmad-agent-po"; do
  [ -f "$d/SKILL.md" ] && { echo "$d"; break; }
done
```

Bind `{po_root}` to the first directory printed. If none is printed:

```
BLOCKED: bmad-agent-po is not installed — l3io-execute runs Sofia's ticket tree.
```

## 4. Build the run plan

```bash
uv run {skill-root}/scripts/dispatch-plan.py --project-root {project-root} {scope_flag} \
  --max-parallel {max_parallel_subagents}
```

Keep the JSON it prints as `{run_plan}` for the rest of the run. Exit 2 is a usage error and is
reported as printed. When `{run_plan}.scope` is `program`, go to §4a. Otherwise print a
summary, one line each:

```
Store: {store}    Waves: <count>    Gates: <gates, or none>
Worktrees: {parallel.worktrees} — {parallel.reason}
Skipped: <each skipped ref or epic, with its reason>
```

`parallel.reason` matters. A project that commits `_bmad/` gets a worktree per epic as it is;
one that ignores it gets each worktree seeded with an untracked copy of the main checkout's
(`parallel.seeded`), because without one v7 resolves `{project-root}` in the worktree to the
main checkout and its builds would write there (ADR-0022). Only a `_bmad/` file that is
neither committed nor ignored forces a serial run in the main checkout — as does a ticket
store git does not track, since a worktree holds only what the base branch commits — and the
user should know why.

### 4a. A program

`{run_plan}.initiatives` lists the program's initiatives in the order they may run, each with
its `folder`. Print them, one line each with its wave, and `[gate]` on each whose
`pause_after` is true. Then, for each initiative in turn: bind `{scope_flag}` = `--initiative
<its folder>`, run §4 again for it, and carry out §5 and steps 03–05 for that plan to its end.
After an initiative whose `pause_after` is true, stop for the user: a later initiative waits
for it to read `done`, which Sofia sets on the user's word.

```
CHECKPOINT: {slug} is built — mark it done (Sofia) before the program's next initiative starts?
```

On approval, continue with the next initiative; on refusal, stop the run. An initiative listed
under `skipped` is done already and is not run.

## 5. Ownership

Each epic runs on the branch `l3io/<slug>`. A branch already checked out in another worktree is
another session's run of that epic, or one an earlier run left behind:

```bash
git -C {project-root} worktree list --porcelain
```

For each epic of `{run_plan}`: if its `branch` is listed as checked out anywhere, stop. Never
remove, reset or reuse another worktree — it may hold a build in flight.

```
BLOCKED: {slug} is owned by another session. Its branch l3io/{slug} is checked out at <path>; remove that worktree yourself once nothing runs in it.
```

## 6. Output

```
Step 02 complete — store: {store}, scope: {scope}, waves: <count>, worktrees: {parallel.worktrees}
```
