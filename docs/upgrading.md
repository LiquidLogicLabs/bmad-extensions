# Upgrading

Version-to-version upgrade notes for `bmad-l3io-extensions`.

**Two lines are maintained.** l3io **4.x runs on BMad v7 only**; l3io **3.x stays the line for
BMad 6.x**. A 4.x skill on a 6.x project stops at activation and says to install 3.x; a 3.x skill
on a v7 project stops and says to install 4.x. Moving a project from 3.x to 4.0.0 means moving it
to BMad v7 at the same time — read [3.x → 4.0.0](#3x--400-moving-to-bmad-v7) below.

## The short version (4.x, BMad v7)

```bash
# 1. Refresh the skills: one `skills add` per module folder of a checkout of this release
for m in l3io-pm l3io-util l3io-sec l3io-arch; do
  npx --yes skills add /path/to/bmad-extensions/skills/$m -s '*' -a claude-code -y --copy
done
```

```
# 2. In your agent: install each module's declared scripts and settings
bmad setup l3io-pm
bmad setup l3io-util
bmad setup l3io-arch    # if installed
bmad setup l3io-sec     # if installed

# 3. Attach l3io's hooks to BMad's skills (re-run when the release notes say the set changed)
/l3io-doctor wire

# 4. Health check — reports anything left to do, including a pending `bmad migrate`
/l3io-doctor
```

`npx skills add` installs skills but none of the scripts they declare; `bmad setup` installs
those under `_bmad/<module>/scripts/`, so a skill run before it stops and names the `bmad setup`
command. Your `_bmad/custom/` files survive all four steps; `wire` only adds entries and never
overwrites a team's own value.

## 3.x → 4.0.0: moving to BMad v7

l3io 4.0.0 is the BMad v7 line. Upgrade to it only together with moving the project to BMad v7;
a project that stays on BMad 6.x stays on l3io 3.x, which keeps receiving 3.x releases. The
version note [→ 4.0.0](#-400) has the detail behind every row below.

### The procedure

1. **Finish or stop every l3io run in flight** and commit the project, including
   `{implementation_artifacts}/state/`. The migration reads the committed 3.x data, and
   `bmad migrate` takes its own backup before it writes.
2. **Install BMad v7** (7.0.0 or later — every l3io module record requires it; this release
   is verified against v7.2.1) — its `core-tools` and `method` modules, set up in the repository.
   `l3io-pm` dispatches to three `method` skills, which are now required: `bmad-agent-po`
   (Sofia), `bmad-build-auto` and `bmad-retrospective`.
3. **Add the l3io 4.x modules**, one `npx skills add` per module folder (`skills/l3io-pm`,
   `skills/l3io-util`, and optionally `skills/l3io-arch`, `skills/l3io-sec`), then **set each
   up** in your agent with `bmad setup <code>`. Setup installs the scripts each module declares
   under `_bmad/<code>/scripts/`, offers to delete the l3io skills 4.x no longer ships, and
   removes the copy of `pm-status` that 3.x installed into `_bmad/scripts/`. The README's
   [Quick Start](../README.md#quick-start) has the exact commands.
4. **Run `bmad migrate`.** BMad's own migration goes first: method's `migration-1` (6 → 7)
   moves your epics and stories into an initiative's ticket tree and writes every status.
   l3io-pm's `migration-1` (3 → 4) applies only once that tree exists, and carries what l3io
   recorded: estimates and classes, actuals and completion evidence, lanes, the calibration
   file, the event log, the ADR register and the reorg log. **Expect ours to appear on the next
   pass, not the same one** — after a migration runs, `bmad migrate` re-checks only that
   module's later migrations, so run `bmad migrate` (or `bmad setup`) again. `/l3io-doctor`'s
   Check 20 says which of the two migrations is pending. Ours stops before writing anything when
   a 3.x story maps to no v7 ticket or to two, when v7-era work already set a value, or when a
   story has actuals and no plan; its plan names the fix (`--map`, or v7's `tickets.py mark`).
   The 3.x source is renamed aside as `.legacy` only after every datum verifies.
   **Stories map by title.** Method's migration records each ticket's `v6_key` from
   `epics.md`'s heading (`2-1-sales-report` for `### Story 2.1`), which never equals an l3io
   key (`E002-S01-001`), so in practice a 3.x story finds its ticket by its title, and an epic
   through its stories. If your 3.x story titles drifted from `epics.md`'s, those stories match
   no ticket and the plan refuses them: write the mapping to a JSON file
   (`{"E002-S01-001": "epic-<slug>/<id>", "E002": "epic-<slug>"}`) and plan again with
   `--map <file>`. 3.x lanes are carried as they are; if they run above
   `modules.l3io-pm.lane_count` (lanes are off when it is unset or 1), the plan's notes say so,
   and raising `lane_count` (`bmad setup l3io-pm` asks for it) is yours to do.
5. **Run `/l3io-doctor wire`**, which attaches l3io's hooks to Sofia, `bmad-build`,
   `bmad-build-auto`, `bmad-retrospective`, `bmad-review`, `bmad-code-review`,
   `bmad-facilitate` and Winston (`bmad-agent-architect`). **If you set up `l3io-arch` or `l3io-sec` after wiring, run
   `/l3io-doctor wire` again**: their lenses and the design review are added only for modules
   set up at the time.
6. **Run `/l3io-doctor`.** The health check reports what is left. Then:
   - file what is still open in the 3.x `issues.yaml` as backlog tickets through Sofia —
     nothing migrates or reads it;
   - remove the settings 4.x no longer reads from your team files (listed below), and repoint a
     file that names `l3io-arch-review`'s `references/standards-*.md` to `scripts/standards/`;
   - once you have checked the result, remove the `.legacy` copies with
     `/l3io-doctor clean-legacy`.

### What replaced what

| Removed in 4.0.0 | Replaced by |
|---|---|
| Installing with `npx bmad-method install` (module discovery through `module.yaml`) | replaced by `npx skills add` per module folder, then `bmad setup <code>` |
| `/l3io-setup` | replaced by `bmad setup l3io-pm` (and `bmad setup <code>` for the other modules) |
| `/l3io-help`, `/l3io-pm-help` | replaced by v7's `bmad` skill, which reads each module's `help/help.md`; `/l3io-doctor stats` for progress |
| `/l3io-sync`, `/l3io-pm-sync` (GitHub Issues sync) | replaced by v7's own ticket stores; l3io keeps no tracker sync and `/l3io-doctor` does not replace it |
| `/l3io-pm-execute`, `/l3io-pm-plan` (forwarders) | replaced by `/l3io-execute`, `/l3io-plan` — `bmad setup` moves their `_bmad/custom/` files to the new names |
| pm-status self-install into `_bmad/scripts/`, the `self-install` verb | replaced by `bmad setup`, which installs `pm_status` at `_bmad/l3io-pm/scripts/` and `_bmad/l3io-util/scripts/` |
| The doctor mode `check-pm-status` | replaced by `/l3io-doctor version` (both copies; the health check's Check 18 reports skew) |
| `/l3io-plan` with no argument (readiness, elaboration, graph, snapshot, backlog intake) | replaced by Sofia's REFINE; her validate runs l3io's readiness checks once wired; `/l3io-plan waves` for the order |
| `/l3io-plan reorg`, undoing a reorg | replaced by Sofia's REPLAN; her BOARD `move` for one ticket |
| `/l3io-plan estimate E001` | replaced by `/l3io-plan estimate <folder>`; Sofia's wired hooks estimate new and changed tickets |
| `/l3io-execute E001` / `E001-S01` | replaced by `/l3io-execute <program, initiative or epic folder>` |
| `l3io-execute`'s story prep and dev agent | replaced by one `bmad-build-auto` run per ticket |
| `l3io-execute`'s code review and fix loop (`max_fix_iterations`) | replaced by `bmad-build-auto` invoked `thorough`, with l3io's eleven lenses once wired |
| Sprint closure | replaced by nothing — v7 has no sprints |
| Epic architecture gate in the run | replaced by `l3io-arch`'s design review on `bmad-facilitate`'s `finalize_reviewers` (architecture documents only, Standard and Thorough depth) and Winston's `l3io-design-review` menu item |
| Epic-closure spec sync (`spec-align.py` `sync-plan`, `propose`, `commit`, `reject`, `check-stale`) | replaced by the `l3io-fact-spec-sync` fact on `bmad-retrospective`: an advisory reconciliation item you apply by asking Winston (`bmad-agent-architect`) to update the document |
| A story's `## Business acceptance criteria` / `## Technical acceptance criteria` sections and their `Spec:` pointers; `spec-align.py check-pointers --story`/`--all` and `sections` | replaced by `check-pointers --story-file`, which reads v7.2.1's own story template: Description and the `covers` ids its Requirements cite, an `IF … THEN` requirement, a Verification row per requirement, and a Notes `- Decision: <Dimension> — <ids>` (or `N/A — <reason>`) line for Interfaces, Observability, Security and Existing library (ADR-0010's amendment) |
| The doctor's Check 11 (story spec pointers) | replaced by nothing — the readiness check above runs in Sofia's validate |
| Epic closure and acceptance | replaced by `bmad-retrospective -H`; its verdict decides, and wire's `epic-close` hook records the actuals |
| Epic locks (`set-lock`, `clear-lock`, `check-lock`, `epic_lock_ttl_minutes`) | replaced by the epic's `l3io/<slug>` branch and worktree |
| The doctor modes `migrate-state` and `redrive` | replaced by `bmad migrate` (Check 20 reports it pending); there is no `redrive` on v7 |
| The doctor modes `bootstrap-state`, `split-status`, `sort-status`, `reconcile-status`, `migrate-schema`, `clean-layout` / `layout-cleanup` | replaced by nothing — the 3.x state tree is gone, and `bmad migrate` reads any 3.x layout as it is |
| `/l3io-doctor triage` over `issues.yaml` | replaced by `/l3io-doctor triage` over v7's tree, proposing each repair to Sofia |
| `issues.yaml`, `issues-resolved.yaml`; `append-issue`, `update-issue`, `promote-issue`, `schedule-issue`, `resolve-issue`, `list-issues`, `audit-issues`, `repair-issue` | replaced by v7's `backlog/` through Sofia (TICKETS, REFINE, BOARD); see the table in → 4.0.0 |
| `set-status`, `move-epic`, `reparent-story`, `retire-epic`, `reorg-log`, `reorg-undo`, `dump-plan` | replaced by Sofia and `bmad-build-auto` — status and placement are v7's |
| `list-epics`, `list-stories`, `show` | replaced by `pm-status.py report --project-root P --initiative-dir D`, or `/l3io-doctor stats` |
| `set-depends-on`, `story-doc-init`, `set-field` | replaced by v7's `after`; Sofia's TICKETS; `set-lane` for a lane |
| `import-node`, `import-actual` | replaced by the migration engine `bmad migrate` runs |
| `estimate-story`, `estimate-rollup` | replaced by `estimate-entries` |
| `calibration redrive`, `sync-story-doc`, `archive-epic` | replaced by nothing |
| `--state-root` with `--epic` / `--sprint` / `--story` on `set-estimate`, `set-actual`, `add-test-run`, `verify` | replaced by `--project-root` with `--ticket-dir DIR --entry ID` or `--plan-file PATH` |
| `{implementation_artifacts}/state/` (calibration, events, ADR register, reorg log) | replaced by `{output_folder}/l3io/` in the main checkout, plus TOML sidecars beside v7's tickets and plans |
| `bmad-customize` overlays from `l3io-arch-review`'s `customize-architect.md`; `references/standards-*.md` | replaced by `/l3io-doctor wire`; `scripts/standards/standards-*.md` |
| `l3io-sec-redteam`'s lens checks inline in `threat-analysis.md` | replaced by `scripts/lenses/`, run as lenses in `bmad-review` and every thorough review once wired; the agent stays for sessions |

**Settings that now set nothing.** `l3io-execute`: `max_fix_iterations`, `max_turns_per_story`,
`epic_lock_ttl_minutes`, `spec_alignment`, `spec_paths`. `l3io-plan`: `auto_elaborate`,
`include_estimates`, `plan_output`, `max_turns_per_story`. The skills also stop reading
`core.user_name`, `core.communication_language` and `core.document_output_language`.

### What behaves differently

- **An unattended run pauses at epic gates.** `/l3io-execute` stops before a wave that waits on
  an earlier epic's closure (an `after` naming the epic, or one in an epic file) and asks you to
  close that epic in Sofia; `done` is your call on the retrospective's verdict. A dependency
  declared only in `[[epic]] after` orders the waves and pauses nothing. A `rejected` verdict
  halts that epic and leaves its tickets at `built`.
- **Epics build in parallel, each in its own worktree.** Each epic gets its own `l3io/<slug>`
  branch and git worktree. A project that ignores `_bmad/` gets each worktree seeded with an
  untracked copy of the main checkout's, because without one v7.2.1 resolves `{project-root}`
  there to the main checkout. The run builds one epic at a time in the main checkout only when
  a `_bmad/` file a build needs is neither committed nor ignored, or the ticket store's
  `tickets.toml` is not committed, and says so when it starts. Tickets inside an epic are
  always sequential.
- **Programs and standalone epics run too.** `/l3io-execute` on a program (or parent
  initiative) runs its initiatives in wave order; a top-level `epic-<slug>` runs as its own
  container. `report`, `/l3io-doctor stats`, `/l3io-plan waves` and the health check cover
  both.
- **Readiness follows v7's story template.** REFINE writes the story v7.2.1's template asks for,
  plus one Notes `- Decision:` line per design dimension; l3io adds no sections of its own.
  A story v7 does not yet hold to full criteria (`refined: false`, a bug, a spike, the
  v7.0/7.1 template) passes with an `INFO` line.
- **The spec sync is advisory.** The retrospective records a departure from an architecture spec
  as a reconciliation action item; nothing edits the spec until you ask Winston
  (`bmad-agent-architect`) to apply it — his update runs in `bmad-facilitate`, where the design
  review runs. Decision records it writes use v7's `adr-<slug>.md` naming, not `adr-reserve`
  numbers.
- **The design review runs in `bmad-facilitate`'s Review**, for architecture documents only,
  at Standard and Thorough depth — not in a Quick (fast-mode) run — and on demand from
  Winston's `l3io-design-review` menu item. Nothing forces that per epic, and no design gate
  runs inside `/l3io-execute`. A project wired before v7.2.1 retired `bmad-architecture` keeps
  the old entries in a file no skill reads; the health check's Check 21 names it, and
  `/l3io-doctor unwire` then `wire` moves them.
- **The orchestration estimate band stays on its cold-start default.** Its only actuals writer
  was 3.x's `set-actual --block orchestration`; nothing on v7 records an orchestration
  observation, so that term of an epic's estimate never calibrates.
- **Calibration learns only from successful, estimated builds.** Wire brackets every
  `bmad-build` and `bmad-build-auto` run, but a sample needs an estimate recorded before the
  build and a plan reading `built` afterwards. A ticket built without an estimate gets actuals
  and teaches the estimator nothing — estimate through Sofia (or `/l3io-plan estimate`) first.
- **Cold-start token estimates are about 26× larger.** The `tokens_k` bands are now sized for
  `bmad-build-auto` invoked `thorough`, the only way `/l3io-execute` builds: a cold-start
  `simple` ticket reads about 2.3M tokens, against 88k before. They rest on four measured
  tickets, so the `scope` ratio replaces them after three samples on your project.
- **A Verification row that must fail is recorded as passing when it fails.** v7.2.1 writes
  each `IF … THEN` requirement as a row whose command must exit non-zero. The build's hook
  records it as `build-close --test-run 'CMD=EXIT:EXPECTED'` (or `add-test-run
  --expected-exit`), with EXPECTED a number or `nonzero`, and `tests_passing` compares each
  run with the exit it expects.
- **There are no sprints.** An epic's estimate is its tickets plus the epic-closure and
  orchestration bands. A 3.x project's sprint numbers survive only as history in the epic's
  `l3io.toml`.
- **3.x calibration samples are carried as they are**, including any a 3.x `redrive` would have
  rebuilt; on v7 they age out under the decay weighting as new samples accumulate.
- **`{output_folder}/l3io/` must be committed.** Every worktree shares it; the health check's
  Check 16 reports it when git ignores it.

## On l3io 3.x (BMad 6.x)

*Everything from here to [Version notes](#version-notes) applies to the 3.x line only. On 4.x the
installer is `npx skills add` + `bmad setup`, the data migration is `bmad migrate`, and the
doctor modes named below are removed (see → 4.0.0).*

**The installer refreshes skills. It does not migrate your data.** Those are separate steps,
and skipping the second is the single most common way to end up with a project the skills
cannot read.

### The short version (3.x)

```bash
# 1. Refresh the skills
npx -y bmad-method@latest install --directory . --action quick-update --yes

# 2. Migrate the data — required after every update, not just once at first migration
/l3io-doctor
```

Your `_bmad/custom/config.toml` and `config.user.toml` overrides survive step 1 untouched —
the installer never writes those layers.

**Step 2 is required after every skill update, not optional and not one-time.** Step 1
refreshes the skill payloads under `skills/`, but your project's on-disk data is untouched by
a skill refresh, and `/l3io-doctor` is the one command that inspects it and applies every
migration you need, in dependency order, behind one confirmation. Skipping
`/l3io-doctor` after an update leaves any migration your project needs undone: a
subcommand the new payloads assume (a newly optional flag, a newly added subcommand) then
fails with a plain argparse error that gives no hint the real cause is a missed migration, or
the run proceeds against a layout the current skills cannot correctly read.

### Why step 2 matters

`/l3io-doctor` with no argument inspects the project, reports what it finds, and proposes
every applicable migration **in dependency order** behind a single confirmation. It runs only
the steps your project actually needs.

The full ordered sequence:

```
rename-active → rename-epic-dirs → migrate-schema → split-status → migrate-state
  → bootstrap-state → reconcile-status → layout-cleanup → sort-status → harvest-debt
  → migrate-adrs → triage → update-ai-rules → redrive → untrack-locks → clean-legacy
```

`migrate-state` is the pivot. It is what produces the sharded `state/` tree that 2.0.1+ skills
read; every step before it only prepares its input, and every step after it operates on the
result.

> **Do not run the individual modes by hand unless you know exactly which you need.** Stopping
> before `migrate-state` leaves the project in a layout the PM skills cannot read — and the
> earlier steps each report success on their own, so a partial run looks like a completed one.

The skill is the authority on this sequence. If this document and
`/l3io-doctor` ever disagree, the skill is correct and this file is stale.

### Upgrade between runs

An upgrade replaces `pm-status.py` for processes that start **after** it lands. A
`pm-status.py` invocation already in flight keeps running the copy it loaded — it does not pick
up a mid-flight file replacement.

This matters for locking specifically: an epic's lock file lives at a fixed path per
`pm-status.py` version, and that path was relocated (from inside the epic's own directory to
`{state_root}/epic-NNN.lock`) so it survives an epic directory's `git mv` (`move-epic`, removed in 4.0.0). A
pre-upgrade process and a post-upgrade process therefore do not lock the *same file* for the
same epic during the transition window, and so do not exclude each other, even though both
believe they hold "the" epic lock.

Concretely: if `l3io-execute` sprint agents are mid-flight on the pre-upgrade copy while
an upgrade refreshes `pm-status.py` mid-session, the doctor's own writes (and anything dispatched
after it) use the new lock path and will not wait behind the still-running agents' lock, and
vice versa. This is a narrow, self-resolving window: once every process still running has
exited, every subsequent invocation loads the same, current copy and locks the same file. It
is not a reason to avoid running `/l3io-doctor` between runs — it is a reason not to run
it, or any manual `pm-status.py` write, against an epic another session is actively executing.

### Lock files leave git

`pm-status.py`'s lock files are empty flock targets: `epic-NNN.lock`, `issues.yaml.lock`,
`pm-calibration.yaml.lock`, `adr-register.yaml.lock` and `.notices.yaml.lock` in
`{implementation_artifacts}/state/`, plus a `.yaml.lock` sidecar beside some node files. The
sprint-closure checkpoint used to commit them. `pm-status.py` now keeps both `*.lock` and the
`.notices.yaml` advisory ledger (§ notice) in `state/.gitignore`, so an existing project sees
two things after upgrading. Both are expected:

- **A new `state/.gitignore`.** The first `pm-status.py` command that takes a lock inside the
  state root writes it,
  and the checkpoint commits it with the rest of `state/`. If a `.gitignore` is already there,
  it keeps its lines and gains whichever of the `*.lock` and `.notices.yaml` lines it is
  missing — an already-current file gains nothing.
- **A commit that deletes the tracked `*.lock` files from git.** The next sprint-closure
  checkpoint untracks them. `/l3io-doctor`'s health check does the same (Check 14) and
  stages the removal for you to commit. The files stay on disk; only the index entries go.

The activation gate that refuses a gitignored `state/` is unaffected, because neither `*.lock`
nor `.notices.yaml` matches the directory itself.

## Version notes

Find your starting version and read forward. One install upgrades across any number of these
at once, but the migrations must still run — `/l3io-doctor` on 3.x, `bmad migrate` on 4.x.

### → 4.0.0

**l3io 4.x supports BMad v7 only — 7.0.0 or later, verified against v7.2.1.** Every module
record requires `bmad` 7.0.0. Every `l3io-pm` skill stops at activation when it finds no v7
install — no `_bmad/scripts/bmod_utils.py` (v7.2.1 no longer installs `setup.py` there) and no
`[bmod]` module record in any skills folder — and says to install l3io 3.x on BMad 6.x.

**`pm-status.py` is installed by `bmad setup`, not by the skills.** Each module declares the
`pm_status` package in its `bmod.toml`, and setup installs it at
`_bmad/l3io-pm/scripts/pm_status/` and `_bmad/l3io-util/scripts/pm_status/`. Self-install —
which copied it into `_bmad/scripts/` at every skill activation — is gone. After
`npx skills add`, run `bmad setup` before any l3io skill; a skill run first stops naming the
`bmad setup` command. The two copies can drift apart if one module is set up without the
other: `/l3io-doctor`'s health check reports that (Check 18), and `/l3io-doctor version`
lists both.

**The `check-pm-status` mode is removed.** `/l3io-doctor version` reports what it used to,
for both copies.

**A copy l3io 3.x left in `_bmad/scripts/` goes away by itself.** v7's setup rebuilds that
directory to exactly its own files, so the 3.x `pm-status/` package (and the older single
`pm-status.py`) is removed the first time setup runs — verified on a real v7 install.

**`/l3io-execute` is the unattended run over a v7 program, initiative or epic.** It takes a
program, initiative or epic folder — a standalone top-level `epic-<slug>` included — (or the
active initiative) instead of `E001` / `E001-S01`, runs one
`bmad-build-auto` per ticket invoked `thorough`, closes each epic with `bmad-retrospective -H`,
marks its tickets `done` on an accepted verdict and merges it. Its own story prep, dev agent,
code review, fix loop, sprint closure, epic architecture gate and epic-closure spec sync are
gone: review and fixing are `bmad-build-auto`'s (with l3io's eleven lenses in its thorough
review once wired), the gate is `l3io-arch`'s design review on `bmad-facilitate`'s
`finalize_reviewers` (architecture documents only), and the spec sync is a fact on
`bmad-retrospective` that turns a departure from an architecture spec into a reconciliation item
you apply by asking Winston (`bmad-agent-architect`) to update the document. `bmad-build-auto`,
`bmad-retrospective` and `bmad-agent-po` are now required. In `l3io-execute`'s
`customize.toml`, `max_fix_iterations`, `max_turns_per_story`, `epic_lock_ttl_minutes`,
`spec_alignment` and `spec_paths` are removed; a team file still setting them sets nothing.

**Epics build in parallel, each in its own worktree.** Each epic gets its own branch,
`l3io/<slug>`, and its own git worktree, so several epics of a wave build at once.
`epic-worktree.py` seeds each worktree with an untracked copy of the main checkout's ignored
`_bmad/` files, so a project that does not commit `_bmad/` runs in parallel too (ADR-0022's
2026-12-16 amendment). A project builds one epic at a time only when a `_bmad/` file is neither
committed nor ignored, or its ticket store is not committed; the run says so when it starts.

**Readiness reads v7.2.1's story template; l3io adds no acceptance-criteria sections.** The
`## Business acceptance criteria` and `## Technical acceptance criteria` sections, their
`Spec:` pointers, `spec-align.py check-pointers --story`/`--all` and the `sections` subcommand
are removed, and so is the doctor's Check 11. `check-pointers --story-file`, wired into Sofia's
validate, reads the story's Description and `covers` ids, an `IF … THEN` requirement, its
Verification rows, and one Notes `- Decision: <Dimension> — <ids>` (or `N/A — <reason>`) line
each for Interfaces, Observability, Security and Existing library (ADR-0010's amendment).
`business_ac_required` keeps its meaning.

**`pm-status.py`'s `sync-story-doc` and `archive-epic` are removed**, with the 3.x sprint and
closure phases that were their last callers.

**Planning moves to Sofia (`bmad-agent-po`); `/l3io-plan` keeps `estimate`, `waves` and `lanes`.**
v7 owns the work-item tree (ADR-0015) and has no sprints (ADR-0016), so what l3io did to its own
3.x tree is now Sofia's:

| Removed | Replaced by |
|---|---|
| `/l3io-plan` with no argument — readiness check, story elaboration, dependency graph, plan snapshot, backlog intake | Sofia's REFINE elaborates tickets, her validate runs l3io's readiness checks (wired by `/l3io-doctor wire`), and `/l3io-plan waves` gives the order |
| `/l3io-plan reorg`, and undoing a reorg | Sofia's REPLAN; moving one ticket is her BOARD `move` |
| `/l3io-plan estimate E001` / `E001-S01` | `/l3io-plan estimate <folder>` over a v7 initiative or epic; Sofia's hooks estimate new and changed tickets on their own |
| `auto_elaborate`, `include_estimates`, `plan_output`, `max_turns_per_story` in `l3io-plan`'s `customize.toml` | nothing — a team file still setting them sets nothing |

**Six `l3io-doctor` modes are removed**, because each wrote the 3.x state tree:
`bootstrap-state`, `split-status`, `sort-status`, `reconcile-status`, `migrate-schema` and
`clean-layout` (with its alias `layout-cleanup`). The health check and `stats` now read a v7
initiative through `pm-status.py report`.

**A 3.x project migrates under `bmad migrate`, and `migrate-state` and `redrive` are removed.**
`l3io-pm` ships `migration-1` (3 → 4, ADR-0019). It applies only once v7's initiative layout
exists, so method's own migration runs first; `bmad migrate` lists modules by name, which is
why the order lives in `detect`. Method's migration writes the work-item tree and every
status; ours carries what l3io recorded — story estimates and classes into each epic's
`tickets/l3io.toml`, actuals and completion evidence into `<plan-stem>.l3io.toml` beside each
plan, lanes into the initiative's `tickets/l3io.toml`, and the calibration file, event log,
ADR register and reorg log into `{output_folder}/l3io/` — from any 3.x layout (the sharded
tree, the flat or split `sprint-status*.yaml`, or `_bmad/state/`). A 3.x key that maps to no
v7 ticket or to two, a value v7-era work already set, or a story with actuals and no plan
stops it before anything is written; the plan names the fix (`--map`, or v7's `tickets.py
mark`). The 3.x source is renamed aside as `.legacy` only after every datum verifies.
`/l3io-doctor`'s Check 20 reports when it is pending. The health check's Checks 2, 6 and 7 and
the 3.x half of Check 16 are retired with it, and so is the inline `rename-epic-dirs` action.

**Sixteen `pm-status.py` verbs are removed**, with their last callers:
- `set-status`, `move-epic`, `reparent-story`, `retire-epic`, `reorg-log`, `reorg-undo` and `dump-plan` are removed — status and placement are v7's, written by Sofia and `bmad-build-auto`.
- `list-epics`, `list-stories` and `show` are removed — `report --project-root P --initiative-dir D` replaced them, and `report` no longer reads a 3.x state tree.
- `set-depends-on`, `story-doc-init` and `set-field` are removed — dependencies are v7's `after`, tickets are Sofia's, and a lane is written by `set-lane`.
- `set-lock`, `clear-lock` and `check-lock` are removed — an epic's run is owned through its `l3io/<slug>` branch and worktree, not a lock in a node file.

The sprint level goes from estimation and calibration too: an epic's estimate is the sum of its
tickets plus the epic closure and orchestration bands.

**The backlog is v7's `backlog/` folder; l3io keeps no issues ledger.** `issues.yaml`,
`issues-resolved.yaml` and the eight `pm-status.py` verbs over them are removed.

**`pm-status.py` has no 3.x address any more; the CLI is 18 verbs.** `import-node`,
`import-actual`, `estimate-story`, `estimate-rollup` and `calibration redrive` are removed —
`estimate-entries` is the estimators' v7 address. `set-estimate`, `set-actual`, `add-test-run`
and `verify` take only `--project-root` plus a v7 address (`--ticket-dir DIR --entry ID`, or
`--plan-file PATH`); `--state-root` with node keys, `set-actual --block orchestration`,
`--no-calibrate`, `--flock` and the range and `--time-hours*` flags of `set-estimate` are gone.
Removed: `append-issue`, `update-issue`, `promote-issue`, `schedule-issue`, `resolve-issue`, `list-issues`, `audit-issues`, `repair-issue`, and spec-align's `check-stale`.

| Removed | Replaced by |
|---|---|
| `append-issue` | a ticket Sofia files in `{output_folder}/backlog/` (her TICKETS); `/l3io-doctor harvest-debt` proposes `bmad-defer:` markers as candidate `bug-<slug>` tickets |
| `update-issue`, `promote-issue`, `schedule-issue` | Sofia's REFINE (severity, criteria) and BOARD `move` (into an epic) |
| `resolve-issue` | Sofia's BOARD `mark <ticket> done` or `dropped` |
| `list-issues` | `tickets.py status {output_folder}/backlog`, which `/l3io-doctor stats` (`backlog`, `issues`) prints |
| `audit-issues`, `repair-issue` | `/l3io-doctor triage`, which runs the read-only `scripts/audit-tree.py` (findings 1a–1l over v7's tree) and hands Sofia its repairs |
| `spec-align.py` `sync-plan`, `propose`, `commit`, `reject`, `check-stale` | the `l3io-fact-spec-sync` fact on `bmad-retrospective`: a departure from an architecture spec is a spec-reconciliation action item in the retrospective document, applied by you by asking Winston (`bmad-agent-architect`) to update the document |

`/l3io-doctor triage` and `harvest-debt` write no ticket: closing, moving and filing are
Sofia's. The health check's Check 13 (unconfirmed spec changes) is retired, and its Check 16
also reports a `{output_folder}/l3io/` that git ignores. A 3.x project's `issues.yaml` is left
where it is; nothing reads it. File what is still open as backlog tickets through Sofia.

**The arch and sec viewpoints are lenses, attached by `wire`.** Run `bmad setup l3io-arch` and
`bmad setup l3io-sec`, then `/l3io-doctor wire`: it adds eleven lenses (`l3io-design-integrity`,
`l3io-testability`, `l3io-dependency-policy`, `l3io-observability`, `l3io-stack-rules`, and
`l3io-threat-external`, `-insider`, `-chaos`, `-abuse`, `-design`, `l3io-ai-poisoning`) to
`bmad-review` and to the thorough review of `bmad-code-review`, `bmad-build` and
`bmad-build-auto`, l3io's design review, standards and documentation standard to
`bmad-facilitate` (each scoped to architecture documents), and the core standards and an
`l3io-design-review` menu item to Winston (`bmad-agent-architect`). `wire` reads
`_bmad/custom/rules.toml` and refuses, naming the rule, to write a hook a team rule already
sets. The health check's Check 21 names l3io entries left in a `_bmad/custom/` file of a skill
v7 retired. The `bmad-customize` overlays `l3io-arch-review/assets/customize-architect.md`
described are gone; remove any you authored by hand from it, since wire now adds the same
guidance. The standards moved from the skill's `references/standards-*.md` to
`scripts/standards/standards-*.md`, so `bmad setup` can install them where a wired entry can
load them: repoint a team file of your own that named the old path.

### → 3.7.2

**3.x now also stops on a project that is part-way to BMad v7.** 3.7.0 recognised v7 by a file
that BMad 6.12 ships too, and checked 6.x's manifest first. 6.x's manifest stays after
`bmad setup` until v7's own cleanup removes it. So a project with v7's skills installed, or
with `bmad setup` already run, was still treated as 6.x. 3.7.2 recognises v7 by files only v7
writes, and checks them first. A plain 6.12.x project is unaffected. The v7 section below is
updated from a real v7 install.

### → 3.7.1

**The repository moved to `github.com/LiquidLogicLabs/bmad-extensions`.** Nothing to do: GitHub
redirects the old `ravensorb/bmad-extensions` web, git and raw URLs, so existing installs and
`--custom-source` lines keep working. This release points the marketplace entry, the
installer's default source, the README and each module's help link at the new home directly.
Update any script of your own that names the old URL when convenient.

### → 3.7.0

No migration step. Four changes you may notice:

**1. Skills are found whichever tool BMad installed them for.** BMad 6.12.4 installs into the
chosen tool's own directory — `.cline/skills`, `.kiro/skills`, `.junie/skills` and seventeen
more — and 3.x looked only in `.claude` and `.agents`. On those tools every phase that needs a
BMad skill was skipped without a message, `/l3io-doctor check-deps` reported every skill
missing, and `/l3io-doctor uninstall` removed nothing. All three now work on every tool.

**2. A run on more than one model is priced per model.** `pm-status.py usage` prices each
model's tokens at its own rates. For a mixed window it prints `--tokens-by-model '…'` for
`set-actual` instead of `--tokens-*` and `--model`, and the actual records the split as
`by_model`. Opus 5.5, Sonnet 5.5 and Fable 5.2 are in the rate table.

**3. `claude-sonnet-5` is now priced at $2/$10, not $3/$15.** The launch price became the
standard price. Actuals you recorded at the old rate still pass `verify`: the old card is kept
as history, and `verify` accepts a cost that matches either card. New Sonnet 5 actuals and
estimates price lower than before.

**4. 3.x stops on a BMad v7 install.** `/l3io-execute`, `/l3io-plan` and `/l3io-sync` check the
BMad generation first, and on v7 stop with a message naming l3io 4.x. See "BMad v7" below.

### → 3.6.0

*(Written ahead of the release, which is why it is the first entry you can read before you can
install it.)*

**`pm-status.py` is now a package, and your installed runtime moves with it.** Nothing about
how you run the skills changes, and there is no migration step. Two things are visible.

**1. `_bmad/scripts/pm-status.py` becomes `_bmad/scripts/pm-status/`.** It happens
automatically the first time any of `l3io-execute`, `l3io-plan`, `l3io-sync` or `/l3io-doctor`
activates after the update — the same content-guarded self-install that has always refreshed
that copy, now installing a directory instead of a file.

The old single file is then removed, **but only when its SHA-256 matches a version this
package shipped** (54 are recorded). An unmodified copy we installed is ours to remove. A copy
you patched or pinned matches none of them, so it is **left in place** and the install says so
on stderr:

```
pm-status.py: left <path> in place — it matches no shipped version (patched or pinned?);
nothing invokes it any more
```

That file is then inert — nothing invokes it. If the patch mattered to you, re-apply it to the
package and tell us what it was; if it did not, delete the file.

> **If you invoke the script directly from your own scripts or aliases**, the path is now
> `_bmad/scripts/pm-status/__main__.py`. `uv run` still works exactly as before — a package
> directory keeps the PEP 723 header. Note that `_bmad/scripts/` is BMad's directory and BMad
> wipes it on every install or update; that has always been true, and the self-install at every
> activation is what puts our copy back.

**2. `--help` lists the 43 subcommands in a different ORDER.** This is cosmetic but it is
user-visible, so it is recorded here rather than left to be discovered.

Every individual `<subcommand> --help` body is **byte-identical** to 3.5.2 — no flag, default,
choice or help string changed. Only the top-level listing moved: each module now registers its
own verbs, so they come out grouped (status verbs, then metrics, `self-install`, issues, plan,
`sync-agent-instructions`) where the old single function interleaved them — `usage`,
`calibration` and `rates` used to sit between `archive-epic` and `adr-reserve`, for example.

Preserving the old sequence would have meant keeping a hand-maintained central list of all 43
names and reordering argparse's internals through a private API — reinstating exactly the
structure this change removes, and guaranteed to go stale. Nothing machine-readable reads the
order. **If you have a script that parses `--help` output positionally, it needs updating**;
one that greps for a subcommand name does not.

### → 3.4.5

**`promote-issue` now refuses the same `--key` twice instead of silently collapsing it.**
This can stop a call that worked before, so it leads this entry.

```bash
--key BL-E001-001 --key BL-E001-001   # was: promoted one item, no --title asked for
                                      # now: exit 2, naming what the duplicate would skip
--key BL-E001-001 --key BL-E001-002   # unchanged — still requires --title
```

**Why the duplicate mattered.** Promoting several items into one story requires `--title`,
and that rule reads the key count **after** de-duplication. So a repeated key collapsed to
one and skipped the check: the call asked for two items, produced one story titled from the
first, and never prompted. A user who meant two items and mistyped the second as the first
got a silently smaller result than they asked for.

**`schedule-issue` is deliberately unchanged** and still de-duplicates. Nothing downstream of
it reads the key count, so a repeat there changes nothing observable. The same code shape with
a different consequence, and the comment at each site now says which and why — this is not an
inconsistency to tidy up.

**If you script `promote-issue`,** pass each key once. The refusal names the key and the
check it would have skipped.

### → 3.4.4

**A single-dependency `depends_on` written as a plain string silently dropped the dependency,
and the planner then ran those epics in parallel.** If every `depends_on` in your project is
written as a list — which is what `set-depends-on` writes, and what every example shows — none
of this affects you. Only a hand-authored or externally-round-tripped file can hold a scalar.

```yaml
depends_on: 'E001'      # WRONG — silently dropped
depends_on: ['E001']    # correct
```

**Why a string is worse than a typo.** Iterating a string yields its characters, so `'E001'`
was read as four dependencies — `E`, `0`, `0`, `1` — none of which name an epic. The filter
that drops unknown keys then removed all four, leaving the epic with *no* dependencies at all.
A typo would have failed on the first lookup; this reads exactly like a correctly independent
epic. The phase was marked `parallel: true` and `l3io-execute` would dispatch both epics
concurrently into one working tree.

**What changed.** `pm-status.py` and `plan-graph.py` now both refuse a non-list `depends_on`,
naming the file and the fix. They refuse rather than coerce: a bare string could have been
meant as one key or as several, and picking one would be a guess. `reparent-story` checks every
node *before* its first move, so a refusal can never leave a move half-applied.

**If you have one on disk,** the next `/l3io-plan` or `dump-plan` will stop and name the file.
Change the value to a list.

**Also in this release:** `reparent-story`'s refusals now print one line and exit 2, like every
other command. They previously escaped as a Python traceback with exit 1, which read like a
crash rather than a refusal.

---

**If your repo has an `AGENTS.md` and you run under Claude (or any other harness switch),
`/l3io-doctor` was reporting your instruction block as current while a stale copy sat in the
other file.** The health check's agent-instruction check said ✓, so the upgrade looked
complete.

**What was happening.** The l3io block is written to the file the *running* harness reads —
`CLAUDE.md` under Claude, `AGENTS.md` under Codex, and so on. That rule is right and has not
changed. But a project that switches harness, or that was set up before that rule existed,
keeps our block where the old harness read it. Upgrading under Claude then created a current
block in `CLAUDE.md` and left the old one in `AGENTS.md` untouched — two l3io blocks at
different versions, in one repo, **both live**, because harnesses commonly read more than one
of these files. The check only ever looked at the running harness's file, so it never saw the
other one.

**What changed.** `--apply` now also **refreshes** our block anywhere else it already exists,
and `--check` reports a stale copy (exit 3) instead of silence. The rule that matters is the
distinction between the two halves:

- **Never creates** a block in another harness's file. Running under Claude still never puts
  anything into an `AGENTS.md` that does not already have our block — including when that
  file exists with other content.
- **Always refreshes** a block already there. It carries our marker and our version; a stale
  copy of our own instructions is not neutrality.

It **refreshes rather than removes**, because a project may genuinely still use the other
harness. `--remove` strips the block from every file that has one, and never deletes a file.

**What to do:** run `/l3io-doctor`. The check now names the file and both versions, and the
fix is the ordinary block update.

### → 3.4.3

**The repair the 3.4.2 note said did not exist now exists, and a second, quieter bug in the
same place is fixed.** If you never ran a `reparent-story` or a `/l3io-plan reorg`, nothing
here applies to you.

**The quiet bug first, because it is the one that was still happening.** `reparent-story`
repointed a moved story's `depends_on` and the backlog `ref` fields, but not the `story` field
on a *scheduled* backlog item. The moved story kept the item in its `resolves:` list under its
new key while the item still pointed at the old one — so every reparent of a scheduled story
left a broken link. Unlike the 3.4.2 crash this never raised; the move reported success. Reorg
moves stories as a matter of course, so this fired on ordinary use.

It was not silent, though — `audit-issues` reported it as finding `1b`. The problem was the
repair: `1b`'s only action is `unschedule`, which **discards the scheduling** instead of
restoring it. A clean audit was reachable, at the price of the link.

**New: audit finding `1l`, and `repair-issue --action repoint`.** `1l` reports a backlog
item whose `story` or `ref` still names a story key that no story carries any more **and**
that some story records in its `previous_keys` — which is exactly the fingerprint of a
re-key. When one story records the old key, the finding names it and `repoint` rewrites every
stale field on that item. When several do, the finding is report-only: which story the
reference means is not derivable, and we do not guess.

A scheduled item with an heir now reports as `1l`, **not** `1b` — otherwise triage would be
handed two repairs that undo each other, the lossy one first. A dangling key that no story
records is still `1b` alone, because there `unschedule` is the correct answer.

**What to do if you ran a reparent on an affected version:**

```bash
/l3io-doctor triage
```

Triage runs `audit-issues`, lists every `1l`, and offers the `repoint` for each one that has
an heir. Nothing to decide and nothing to edit.

**It covers both issue files.** A resolved entry carries `story` and `ref` too, and its `ref`
is the field a re-key invalidates most often, because a resolution outlives the story's
placement.

### → 3.4.2

**`reparent-story` crashed on any project with a backlog, and `/l3io-plan reorg` could not
complete.** Affects **3.3.0, 3.4.0 and 3.4.1**. If your project has a `state/issues.yaml` —
any project that has ever deferred an issue — every `reparent-story` raised
`TypeError: 'CommentedSeq' object is not callable` and exited 1.

**The crash landed mid-write, which is why it matters after the fix.** By the time it raised,
the story node had been renamed, its key rewritten, `previous_keys` appended, its document
moved and `depends_on` repointed across other nodes. Only the backlog `ref` fields were
missed. So a failed move still *moved* — leaving a story at its new key with backlog items
still naming the old one.

**What to do:** upgrade. New moves are correct.

**If you already ran one, check for the residue.** A story that moved carries its old key in
`previous_keys`; a backlog item still naming that old key is stale:

```bash
uv run {pm_status} dump-plan --state-root {state-root} --pretty
```

Look for stories with a non-empty `previous_keys`, then search `state/issues.yaml` and
`state/issues-resolved.yaml` for a `ref` matching any of those old keys.

**At 3.4.2 there was no command to repoint a stale `ref`. 3.4.3 added one** — audit finding
`1l` detects the residue and `repair-issue --action repoint` fixes it, both reachable through
`/l3io-doctor triage`. Upgrade past 3.4.2 and run triage rather than working through the
check below. The manual check is kept here only for reading a 3.4.2 project in place.

**Why no test caught it:** `_rewrite_references` guards the backlog block with
`if os.path.exists(issues.yaml)`, and no fixture in the reparent suite created one — so the
crashing line was unreachable from the suite by construction. Three regression tests now
create a real backlog item, and the existing `depends_on` test turned out to cover only the
*first* half of that function.

### → 3.4.1

**Several developers can now work one plan concurrently, and nothing changes if you are one
developer.** `lane_count` absent or `1` means lanes are off: no prompt, no proposal, no
finding, no extra field. If you never ask for lanes you cannot tell the feature shipped.

**What it is for.** Every lock in `pm-status.py` guards one filesystem, and two developers'
clones share none — state is committed to git, so between them concurrency is mediated by
`git merge`. Lanes make that safe by partitioning **whole epics**: each lane writes only its
own `state/{status}/epic-{nnn}/` directory, so git has nothing to reconcile. Measured on two
clones working two epics: the state tree merged with **zero conflicts**.

**`/l3io-setup` now asks how many developers will work the plan in parallel.** Answer 1 and
lanes stay out of your way. Answer more and it proposes which lane owns which epic, reporting
both numbers that matter — how many dependencies still cross a lane boundary, **and** which
lanes sit idle in which phases. Those are different problems: a split that is perfect by
connectivity can still leave one developer waiting on another.

**A lane is a number, never a name.** Who works a lane lives in your own gitignored config, so
it never reaches the repository. The field is numeric because a word cannot be screened —
`backend` and `sarah` are the same shape.

**One new file: `.gitattributes`**, carrying a single rule. `state/events.jsonl` is append-only,
so `merge=union` is literally its semantics; without it, every multi-developer merge conflicts
on that file alone. If you already have a `.gitattributes`, the line is additive.

**What to do:** nothing, unless you want lanes. Then run `/l3io-setup`, answer the lane count,
and `/l3io-plan lanes`.

**What lanes do not solve, stated because it is the thing that bites:** source-file collisions.
The dependency graph proves two epics have no dependency between them and says **nothing** about
whether both rewrite the same module. Lanes partition work, not code.

Also in this release: `/l3io-plan reorg` and `plan-graph.py` reached
`docs/l3io-pm-reference.md`, which had documented neither, and that file's claim that story
elaboration is skipped for `CONFIG` is corrected — it has not been true since ADR-0009.

### → 3.4.0

**If you uninstalled this extension on 3.2.5 through 3.3.1, it did not fully uninstall — and
it told you it had.** `/l3io-doctor uninstall` derives what to remove from each skill's
`payload-manifest.json`, treating anything absent as "not ours, not touched, not mentioned".
The manifest's scope was derived from the *sync groups* rather than from what a skill ships, so
it covered only files synced from `skills/_shared/` — 38% of the payload. Everything
skill-local was invisible to it: every skill's own `SKILL.md` and `customize.toml`, all of
`l3io-doctor`'s migration engine and its readers, `l3io-sync`'s three scripts, the reorg
scripts, all four deprecated forwarder directories — **and `clean-payload.py` itself**, the
script doing the uninstalling.

**What to do if you uninstalled on one of those versions:** reinstall 3.4.0 and uninstall
again. The reinstall restores the skill directories with manifests that now cover everything
they ship, and the second uninstall removes the lot. Do **not** delete the leftovers by hand —
a modified file is reported rather than removed, and that distinction is lost if you clear the
directories yourself.

Nothing is wrong with a project that simply **upgraded** through those versions. The defect is
confined to removal.

**`reorg-analyze.py` is now `plan-graph.py`, and it takes a mode argument.** If you scripted
`reorg-analyze.py` directly — unlikely, it is invoked by step files — use
`plan-graph.py analyze`. The new `plan-graph.py phases` computes the execution order that
`/l3io-plan` previously worked out in prose.

**Reorg optimises a different thing (ADR-0011).** Its objective was the `elapsed_hours`-weighted
critical path; it is now the number of dependencies crossing an epic boundary. The reason is
that a reorg moves stories between sprints and epics — it never edits `depends_on` and never
makes work smaller, so **neither the chain nor the effort was reachable by any move it can
make.** Expect proposals to read differently: "removes three serialisation points" rather than
"saves eleven hours". The second was never something the tool could stand behind.

**A reorg can now tell you when it has made an epic dependency unnecessary**, and give you the
command to drop it (`set-depends-on --remove`, which did not exist before). This is what makes
a reorg's parallelism gain actually arrive: removing the last story edge between two epics left
the epic-level `depends_on` standing, and phases are built from that, so the two epics kept
running in sequence.

**What to do:** nothing required. The reorg report offers the command and says plainly that
dropping the dependency is optional — it may be a sequencing decision no story edge expresses.

### → 3.3.0

**The extension now offers to write a block into your project's own AI instruction file.**
On install or upgrade it detects the harness you are running — Claude, Copilot, Gemini,
Cursor, or the generic `AGENTS.md` convention — and offers to add a marked `l3io` block to
that file, carrying what an agent needs to use this extension: the state layout, the
estimates-and-actuals rule, the fact that estimation calibrates itself from your own history,
and a prompt to check current model rates rather than trusting a stale table.

It is **offered, never silently applied**, and the markers are the point: the block can be
found, replaced on the next upgrade, or removed outright without touching a line you wrote
around it. If you start a session in a different harness later, the extension notices that
harness's file has no block and offers to add one there too, so a project used from both
Claude Code and Copilot ends up with both files current.

This is **not** `/l3io-doctor update-ai-rules`, which has existed since 3.1.3 and does a
different job. Both touch instruction files; only this one owns a marked block.

**What to do:** nothing required. Accept the offer when you see it, or decline — the extension
works either way. `/l3io-doctor uninstall` removes the block before it removes the payload, so
uninstalling does not leave an orphaned block behind. If you want only the block gone, delete
everything between its markers, inclusive; that is what the markers are for, and nothing else
in the file is the extension's to care about.

**`/l3io-plan reorg` proposes a better shape for a plan you already have.** Not a re-plan: it
measures the plan's current shape — critical path, cross-epic dependency edges, sprint
balance — proposes one improvement with the measured evidence behind it, and renders the
result as an ordinary plan summary you accept or reject in about a minute.

Three things worth knowing before you run it:

- It writes **planned work only.** Active and archived epics are read for ordering context and
  never modified.
- **Moved stories are re-keyed.** `E007-S02-004` becomes something like `E003-S01-005`, because
  the key encodes its epic and sprint. The old key is kept in the story's `previous_keys`, and
  `/l3io-sync` uses that to re-point an existing GitHub issue rather than opening a second one.
  If you have an old key written down somewhere, the proposal tells you what it became.
- **Nothing is deleted.** Retiring an epic moves it to `archived/` with the reason recorded.

Every reorg is journaled to `state/reorg-log.yaml`, so you can ask to undo one in plain words
— "undo that reorg". Undo restores *where work sits*, not its numbers: a story returns to the
sprint it came from with a new key, because a vacated key is never reissued to different work.
Undo refuses outright if the plan has changed since the reorg was applied.

**What to do:** nothing required — reorg is opt-in and runs only when you ask for it.

### → 3.2.6

Read this whole section if you are coming from 3.1.x; the first item changes what an epic
costs.

**A `CONFIG` epic now runs the phases it used to skip, and will cost roughly what a `CODE`
epic costs (ADR-0009, shipped in 3.2.2).** The phase matrix's `CONFIG` column had been filled
by analogy to `DOCS`, which is wrong: a documentation epic genuinely has no code to review and
no architecture to drift from, but infrastructure work has interfaces, failure modes, security
exposure and architectural consequence. So a `CONFIG` epic was silently skipping story
elaboration, the technical-AC gate, per-story code review, the epic architecture gate,
architectural drift review, security review and adversarial analysis — and finishing **green**,
because a skipped phase reports skipped, not failed. The symptom in one project was an
infrastructure epic with twenty well-formed state nodes and zero story documents.

**What to do:** nothing to migrate, but **expect your `CONFIG` estimates to under-predict
until new calibration samples accumulate.** Every existing `CONFIG` sample was recorded from a
run that skipped most of its phases, so the learned ratios describe work that is no longer what
runs. They correct themselves as new samples accumulate — the model weights recent samples more
heavily (exponential decay), so the old ones fade rather than having to be purged.

**`install` no longer means "configure a module".** It was claimed by two `/l3io-doctor`
routing rows with no tie-break between them, so which one won was not defined. A user typing
`install` means the extension, not a module's settings, so it now routes to the doctor's
install procedure. Module setup runs only on an explicit `setup` or `configure`.

**New in 3.2.5:** `install.sh`, one entry point that picks the right BMad command for a first
install versus an upgrade; `/l3io-doctor version`, which answers "which l3io am I on?"; and
`schedule-issue`, which attaches a backlog item to a story that **already exists** — previously
the only way to act on a backlog item was `promote-issue`, which creates a new story, so an
item you had already planned into existing work had nowhere to go.

**Epic and sprint keys are now stored canonically at every write site (3.2.3).** `--epic` and
`--sprint` accept six spellings each — `3`, `03`, `003`, `E3`, `E003`, `e003` — and all six
resolve to the same node, but the caller's spelling was being written to disk. One project had
116 bare-digit against 7 `E`-prefixed records in a single `issues.yaml`. Five write sites were
affected, not the two first reported.

**What to do:** nothing. Reads canonicalise too, so existing mixed-spelling records keep
resolving; new writes are uniform from here.

**Security:** 3.2.6 bumps `brace-expansion` past three DoS advisories. 3.3.0 adds a daily
scheduled `npm audit` gate, because the push-triggered one never runs in a week with no
commits — which is exactly the week an advisory lands.

### → 3.1.8

**`/l3io-pm-setup` is gone — and if you are on macOS, `l3io-pm` module registration was
already broken on 3.1.3–3.1.7. Upgrade, then re-run your install.**

3.1.3 added five deprecated forwarders at the old PM skill names. One of them,
`l3io-pm-setup`, was a name BMad's resolver derives meaning from, and that made it unsafe in a
way the other four are not.

BMad finds a module's setup skill by scanning for the **first** directory whose name ends in
`-setup` and returning it — `find_setup_skill()` in `validate-module.py`, and the same scan
inside `PluginResolver` strategy 2. There is no tie-break. With both `l3io-pm-setup/` (the
forwarder — `SKILL.md` and `customize.toml`, and **no `module.yaml` at all**) and
`l3io-setup/` (the real module home) present, the winner is whichever the filesystem returns
first.

That is not uniformly random. `'l3io-pm-setup'` sorts **before** `'l3io-setup'` (`'p'` < `'s'`),
so on any filesystem that returns directory entries in sorted order — **APFS and HFS+, i.e.
macOS**, and many NFS/SMB mounts — the forwarder won *every time*. BMad then registered the
`l3io-pm` module from a directory carrying no `module.yaml`, got nothing, and **exited 0
without warning**. On Linux's ext4 hash ordering the draw happened to favour the real home,
which is why this shipped: every gate in the repo was green over a broken shape.

**What to do:** upgrade to 3.1.8 and re-run `npx bmad-method install`. Nothing in your project
state is affected — this is install-time module registration only. If `/l3io-pm` commands were
missing from BMad's help menu, or `[modules.l3io-pm]` never appeared in your `_bmad/config.toml`,
this was why.

**Use `/l3io-setup`.** It is the canonical name and has been since 3.1.3. There is deliberately
no forwarder at the old name and there will not be one — the rename is clean, the same way
`/l3io-doctor`'s was, and for the same class of reason.

**The general rule, now enforced:** *a deprecated forwarder is safe only at a name the module's
resolver derives no meaning from.* BMad 6.12 has two such derivations — the `*-setup` suffix
(strategy 2) and the exactly-one-skill count (strategy 3, which is why `/l3io-util-doctor` never
got a forwarder). `npm run check:module` gained **rule 11 (`setup-singleton`)**, which fails on
more than one `*-setup` directory per module and names the sorted-order winner in the message.
Rules 8 and 11 now cover both derivations between them.

Found by the downstream extension that builds on this package: its smoke install caught the
same shape on its own tree and the finding was reported back upstream.

**`/l3io-help catalog`'s help-menu code changed from `LPC` to `LPA`.** `LPC` already belonged
to `/l3io-sync sync`, and had since 3.1.3 — two rows claiming one selector means one of the two
capabilities is unreachable from BMad's menu, and which one loses is decided by the menu
builder, not by either row. Typing the code is the only thing affected; both skills were always
reachable by name (`/l3io-help catalog`, `/l3io-sync sync`), which is why this went five
releases unnoticed. `npm run check:module` gained **rule 12 (`menu-code-unique`)** so a repeat
fails in CI: every existing gate over those CSVs compared a row to something *outside* the file
— a directory on disk, a keyword in a routing table — and none of them compared two rows to
each other.

**The four forwarders are now checked for whether they actually forward.** Rules 8 and 11 say
*where* a deprecated forwarder may sit; nothing said whether it sends you to the right place.
`npm run check:module` gained **rule 13 (`forwarder-shape`)**, which asserts that each
forwarder's target exists and is not itself a forwarder, that the body invokes exactly
`skill:<target>` and names no third skill, that the NOTICE line names the two in the right
order (both names present but swapped tells you to migrate *to* the name being removed — and
passes any presence-only test), that the directory carries nothing but `SKILL.md` and
`customize.toml`, and that the rename and removal versions agree between frontmatter and body.
Nothing was wrong with the four — each was made by copying its neighbour and editing five
names, and this time all five were edited. The gate is there because nothing checked that.

It also carries the clause that makes forwarders finite: **the removal version must still be
in the future.** Each of `/l3io-pm-execute`, `/l3io-pm-help`, `/l3io-pm-plan` and
`/l3io-pm-sync` promises removal in 4.0.0, and `postbump` writes the new version into
`package.json`, so the release that reaches 4.0.0 fails this gate until those four directories
and their `marketplace.json` entries are actually deleted. It is the one clause here that
fires on a tree nobody edited.

### → 3.1.4

**A health-check check that could not run, now runs.** `/l3io-doctor` Check 20 (BMad
dependency resolution) documented `bmad-deps.py` without its `verify` subcommand, so argparse
exited 2 — a code the step maps to no branch — and the check silently did nothing. It is the
check that surfaces a required dependency which has vanished from a project, so on 3.1.3 and
earlier a missing dependency would show up later as a phase skipping mid-epic instead. Nothing
to migrate: re-run `/l3io-doctor` and Check 20 will report for the first time.

**Everything else in this release is build tooling** and changes nothing in an installed
project: ruff now lints the package's Python in CI, a new `check:docs` check (30) validates
that documented CLI invocations name a subcommand the script actually registers, and
`smoke:install` no longer leaks its temporary workdir.

### → 3.1.3

**Skill rename for verb-first clarity, plus a cross-module discovery mode.** Eight skills are
now six new-name skills, five deprecated forwarders for the PM skills, and one clean-rename
for the doctor. Also new: `/l3io-help catalog` (or `/l3io-help commands`) — probes the
manifest and prints a per-skill menu of every installed l3io module so users no longer have
to remember which module a skill lives in.

**The rename map:**

| Old (still works via forwarder in 3.1.3) | New (canonical) |
|---|---|
| `/l3io-pm-help` | `/l3io-help` |
| `/l3io-pm-plan` | `/l3io-plan` |
| `/l3io-pm-execute` | `/l3io-execute` |
| `/l3io-pm-sync` | `/l3io-sync` |
| `/l3io-pm-setup` | `/l3io-setup` — forwarder shipped in 3.1.3–3.1.7, **withdrawn in 3.1.8**; see below |
| `/l3io-util-doctor` | `/l3io-doctor` — **clean rename, no forwarder** |
| `/l3io-util-doctor`'s `layout-cleanup` mode | `/l3io-doctor`'s `clean-layout` mode — verb-first, mirrors `clean-legacy`; `layout-cleanup` kept as an alias in 3.1.3+; both removed in 4.0.0 |
| `/l3io-sec-redteam` | unchanged name; its threat viewpoints are also lenses in BMad's review once wired |
| `/l3io-arch-review` | unchanged name; on 4.x `design` routes to Winston (`bmad-agent-architect`) and `review` runs `bmad-review` with its lenses |

**Why the sec and arch personas kept their names:** `/l3io-sec-redteam` and `/l3io-arch-review`
carry named personas that are part of the value; a shorter code alone would erase the identity.
The PM skills carry no persona — they are verbs, and now read as verbs.

**Why `/l3io-util-doctor` has no forwarder:** the standalone modules (`l3io-util`, `l3io-sec`,
`l3io-arch`) resolve their `module-help.csv` under BMad's `_trySingleStandalone` strategy,
which requires **exactly one skill per plugin**. Adding a second skill to `l3io-util` (a
forwarder alongside `l3io-doctor`) would drop the plugin to synthesis and silently ignore the
authored CSV. `l3io-pm` is a multi-skill plugin, so its forwarders are safe **except at a name
the resolver derives meaning from** — which is why `/l3io-pm-setup`'s forwarder was withdrawn
in 3.1.8 (see that section). If you have `/l3io-util-doctor` in scripts or muscle memory,
update to `/l3io-doctor` — the invocation is otherwise identical.

**Forwarder timeline:** the 4 remaining PM forwarders are shipped in 3.1.3 and **removed in 4.0.0**.
Each prints a one-line deprecation notice to stderr before dispatching, so an invocation
still succeeds but is impossible to miss.

**No data migration is required for this release.** The rename touches skill names only; state
files, calibration data, event logs, and every payload script's on-disk contract are
unchanged.

### → 3.1.2 (and prior 3.0.x/3.1.x cuts merged to `main`)

> These earlier 3.0.x/3.1.x cuts are recorded together because they are additive refinements
> on top of the 3.0.0 architecture: list-epics/list-stories read verbs, extras carry-through
> in migrations, additive bootstrap on partial state, and a series of QoL fixes (ADR-prefix
> scanning, story-doc/estimate grading, calibration closure-order, agent contract on the fix
> re-dispatch, plus check 27/28/29 and the `check:bmb` gate).

**No consumer-side migration is required, with one thing to know.** The items below are
additive, but if you are coming from a **pre-3.0 backlog**, see "legacy `deferred` statuses"
below — nothing breaks, and `triage` now offers a one-pass repair instead of several hundred
findings you cannot act on.

**`migrate-adrs` no longer renumbers an ADR you already migrated.** *If you ran, or were about
to run, `migrate-adrs` on a project whose ADRs are already in `docs/adr/`, read this.* The
collision test compared ADR numbers only, so a leftover copy under `epic-*/arch/` of an ADR
already in `docs/adr/` was read as a competing decision and minted under a brand-new number,
with that epic's artifacts rewritten to cite the invented one. On one real project all 14
legacy ADRs were such leftovers, so the run would have created 14 duplicate ADRs and reported
success. A same-number **and same-slug** file is now classified `duplicate`: never moved, never
renumbered, only reported for you to diff and delete. `--apply` on an all-duplicate project is
now a measured no-op — no commit, no number reserved. **Health Check 15 also stopped
recommending the run**, which it previously did to exactly the projects it would harm.

**Legacy `deferred` statuses now have a migration.** Pre-3.0, `deferred` was the resting state
for a deliberately deferred item. `OPEN_ISSUE_STATUSES` is now `(backlog, scheduled)`, so every
such item became an integrity finding (`audit-issues` id `1f`) whose repair text was the literal
string "report only" — one real upgrade produced **453** of them, and `triage` completed having
repaired none. Those items were never at risk; they were just unactionable. Fix them in one
pass:

```bash
uv run {project-root}/_bmad/scripts/pm-status/__main__.py repair-issue \
  --state-root {implementation_artifacts}/state --action normalize-status --all-legacy
```

> On an installed runtime older than 3.6.0 that path is the single file
> `{project-root}/_bmad/scripts/pm-status.py` — see the 3.6.0 entry. Activating any PM skill
> installs the package form, so the path above is the one to use after an upgrade.

`deferred` maps to `backlog` — open and unscheduled. Nothing is closed and no
`issues-resolved.yaml` is created. A status that is not a known legacy value is refused rather
than guessed, and `triage` offers this command itself when it sees more than a handful.

**It is epic-aware, because a flat mapping loses a decision.** `deferred` was a *disposition* —
"we looked at this and decided not now" — and neither current open status carries one. So:

| The item sits behind | What happens |
|---|---|
| an **open** epic | status becomes `backlog`. The loss is harmless: the item is open either way |
| a **closed** epic | it is **resolved** as `deferred`, with a note. It will not be picked up in that epic, and a resolution is the only place a decision can actually live |
| an epic with no state node | **skipped and reported**, untouched — its status cannot be established, and guessing is the error this exists to avoid |

> Found the hard way on a real upgrade: 453 `deferred` alongside 64 `backlog`, of which **444
> sat behind CLOSED epics**. Normalising them turned every one into an undecided finding behind
> a closed epic, and that project's own guard — which refuses to close an epic over an
> undecided finding — went red. A project without such a guard would have taken the loss in
> silence. The items were never at risk; the **decision attached to them** was.

An earlier version mapped every `deferred` to `backlog` and refused outright when both statuses
coexisted. The refusal is gone because it is no longer needed: the harmful case is now handled
rather than rejected.

**The backlog auditor resolves more source shapes, and the health check stops overstating.**
`audit-backlog.py` now understands `closure review (E{nnn}-S{nn})` and a story key followed by
free text, and searches artifact **bodies** rather than only filenames — on one real backlog that
took traceable items from 0 to 49. Health Check 13 previously printed "0 candidates" whether it
found nothing to fix or could not read the backlog at all; it now counts and reports
`evidence: untraceable` separately. Expect the check to say more than it used to on a legacy
backlog. That is the same state as before, described honestly.

**Two new read-only `pm-status.py` verbs — `list-epics` and `list-stories`.** Read-only
enumeration of the state tree that lets a caller stop assembling state paths in shell.
`list-epics --state-root S [--format keys|json]` prints every epic with its status bucket;
`list-stories --state-root S --epic E [--sprint S] [--format keys|json]` prints story keys
under an epic, optionally scoped to one sprint. Absent-vs-empty is distinguished by exit code
(3 vs. 0 empty output). The full verb tables in `docs/l3io-pm-reference.md` and
`docs/l3io-util-reference.md` list them; no other changes to existing verbs.

**`migrate-state` and `bootstrap-state` preserve more source fields.** Both modes now
carry `goal` and `superseded_by` through the migration and land them on the created state
node via `pm-status.py set-field` after `import-node`. The three structured fields —
`depends_on`, `estimate`, `actual` — **now have typed writers too**, so a migration carries
them rather than warning about them: `set-depends-on` for the list, `set-estimate` for the
mapping, and `set-actual --runtime other --tokens-na --no-calibrate` for an actual whose
provenance is legacy. A legacy token total lands as the `N/A` sentinel rather than a
fabricated four-class split, and a bulk import appends no calibration samples — run
`pm-status.py calibration redrive` afterwards if you want them. An extra the reader captured
but the engine cannot route still prints a `WARN` naming the record, field and value.

**`bootstrap-state` now runs additively on a project with partial sharded state.** A project
that has state nodes for some stories and orphan `.md` files for others can now use
`bootstrap-state` to fill in the missing state without touching the existing nodes. The
reader (`read-artifacts.py`) skips story files whose key already has a state node, and only
surfaces inferred sprint/epic records for keys the state tree does not already carry. The
plan lists only the genuinely new work, so `verify_against_plan` passes and existing state
is byte-preserved.

**Internal only — `check 26` (resolver-invariant) exemption reads a body marker, not a
filename.** The one derived exemption for the check now looks for
`<!-- resolver-invariant: canonical-contract -->` in the file body instead of comparing
filenames. Contributors and per-skill maintainers only; no user-visible behavior change.

### → 3.0.0

**Doctor modes removed.** `/l3io-doctor` keyword removals — if a script, alias, or
habit invokes one of these, switch it to the replacement named here.

| Removed keyword | Use instead |
|---|---|
| `normalize` | `sort-status` (naming report) and, on a legacy split layout, `reconcile-status` — `normalize` only ran those two, and on a migrated project it ran nothing but `sort-status` |
| `backlog` | `stats` — `backlog` and `issues` are now aliases for it, so the keyword still works; the per-item table it printed is a section of the `stats` dashboard, from the same single `list-issues --all` call |
| `rename-active` | `/l3io-doctor` — Health Check 1 detects the old filename and renames it inline. There was never a reason to invoke it alone: a renamed flat file is still a legacy layout |
| `rename-epic-dirs` | `/l3io-doctor` — Health Check 10 detects two-digit `epic-{nn}/` artifact directories and renames them inline |
| `overlay` | nothing yet — the mode is held back until `assets/overlays/` ships overlay TOML (Phase 3 of the customization-layer design). All three actions reported "nothing ships yet" by construction; the contract is kept at `skills/l3io-doctor/assets/overlays/overlay-mode.md` |

**`l3io-util-cleanup` removed.**

`/l3io-util-cleanup` was a deprecated forwarder from 2.1.0 onward and has been removed on
`main`. Use `/l3io-doctor` with the same arguments — every mode name is unchanged.

**Module setup no longer routes through `l3io-execute`, `l3io-plan`, `l3io-help`,
or `l3io-sync`.** Those four skills previously loaded `assets/module-setup.md` when you
passed `setup` or `configure`; they no longer carry that file at all — only the
module's home skill, `l3io-setup`, does. If a team script, alias, or habit invoked module
setup through one of the other four skills, switch it to `/l3io-setup`. `l3io-sync`'s
own `setup` mode (GitHub sync setup) is unaffected — it was always a different thing from
module setup.

### → 2.1.1

**`persistent_facts` no longer searches recursively.** The PM skills previously injected
`{project-root}/**/project-context.md` into every subagent — an unbounded recursive glob. It
is now two explicit paths:

```toml
persistent_facts = [
  "file:{project-root}/project-context.md",
  "file:{project-root}/docs/project-context.md",
]
```

**Action required only if your `project-context.md` lives somewhere else.** It will silently
stop being loaded — no error. Restore it by adding your path in
`_bmad/custom/{skill-name}.toml`; the customization model **appends** arrays across layers, so
your path and the defaults are both loaded:

```toml
[workflow]
persistent_facts = ["file:{project-root}/my/path/project-context.md"]
```

Nothing else changes. Subagents also no longer load the full state and metrics contracts at
activation — they carry an operative digest and consult those references on demand — which
cuts token use substantially with no change to which phases run.

### → 2.1.0

**`l3io-util-cleanup` was renamed to `l3io-doctor`.** "Cleanup" described about three of
its sixteen modes, while the default behavior is a diagnose-report-repair health check.

Backward compatible at the time — no action required. `/l3io-util-cleanup` printed a rename
notice and forwarded. Update any scripts, aliases, or team docs that invoke the old name; it
was deprecated, and was removed in 3.0.0 (see above).

**New: progress reporting.** `/l3io-help progress` (which forwards to
`/l3io-doctor stats`) and `/l3io-doctor stats` itself render a plan-aware tree —
which phase, epic, sprint, and stories are in flight. Nothing to migrate, but
one thing to know: per-status dwell times display with a `~` prefix until
`{implementation_artifacts}/state/events.jsonl` accumulates transitions. Before then they are
derived from `updated_at` and are approximate. The log starts recording on your next
`/l3io-execute` run. See [Progress Reporting](l3io-pm-reference.md#progress-reporting).

### From 2.0.0 → 2.0.1+

**State relocated from `{project-root}/_bmad/state/` to `{implementation_artifacts}/state/`,
and sharded into one file per node.** `_bmad/` is installer-owned and gitignored, so state
living there was never committed — which defeated the point of tracking it.

Run `/l3io-doctor` (it will flag `migrate-state`). The original tree is preserved as
`_bmad/state.legacy/`.

### From 1.x → 2.x

The largest jump. Several things changed at once in 2.0.0:

| 1.x | 2.x |
|---|---|
| `/l3io-plan-execution` | `/l3io-plan` |
| `/l3io-pm-sprint-execute` | `/l3io-execute E{nnn}-S{nn}` |
| `/l3io-pm-epic-execute` | `/l3io-execute E{nnn}` |
| `/l3io-sec-agent-redteam` | `/l3io-sec-redteam` |
| flat `sprint-status.yaml` (or the three-file split) | sharded `state/` tree, one file per node |
| nested `src/<module>/<skill>/` | flat `skills/<skill>/` |

Sprint and epic execution **merged into one skill**. `/l3io-execute` takes a scope argument
— no argument runs the whole plan in phase order, `E001` runs one epic, `E001-S01` one sprint.
There is no separate sprint or epic skill to invoke.

Also new in 2.x: `/l3io-help` (state snapshot and next-action recommendation) and
`/l3io-sync` (bidirectional GitHub Issues sync).

Node schema changed with sharding: nodes are stored **bare**, with no `epics:` or `stories:`
list wrapper, and keys are zero-padded (`E001`, `S01`, `E001-S01-001` — not `E1`, `1-0`).
Children are discovered by listing the directory. `migrate-state` handles the conversion; you
do not hand-edit it.

If your sanctum lived at `_bmad/memory/l3io-sec-agent-redteam/`, the current path is
`_bmad/memory/l3io-sec-redteam/`.

### From before 1.0.20

Status files were named `sprint-status-active.yaml`. `/l3io-doctor` detects this (Check 1)
and renames it inline as the first step of the sequence. There is no `rename-active` keyword to
invoke — and there was never a reason to invoke it alone, because a renamed flat file is still
a legacy layout.

## BMad v7: do not run `bmad migrate` on an l3io-pm project yet

*With l3io 4.0.0 installed and set up, do run it — see → 4.0.0: l3io-pm's own `migration-1`
then follows method's. This section is for a project still on l3io 3.x.*

BMad v7 ships a migration that turns a v6 project into its initiative/ticket layout.
`bmad migrate` is not a script: an agent reads each migration's `detect` rules and judges
whether they match. Checked by hand against a real 3.x-shaped project, with v7 at the
pre-release pin `e435a22` (2026-11-12); the detect rules cited below are unchanged at v7.2.1:

- **`migration-1` (6 → 7) matches** on `epics.md` under the planning folder, or on
  `sprint-status.yaml` under `implementation_artifacts` (the legacy flat layout). Nearly every
  project built with BMad 6.x has `epics.md`. (Its third signal, story files whose frontmatter
  carries `route:`, matched none of that project's 616 stories. This package does not write
  `route:`; an earlier version of this note said it did.)
- **`migration-2` (7 preview → 7) can match too**, although it is meant for projects already
  on the v7 preview. It matches any `epic-*/` folder holding a `*-plan.md` file directly. This
  package does not write one, but a hand-written plan file is enough.

When a migration matches, it `git mv`s whole folders into `_bmad-output/initiative-<slug>/`.
It takes a full backup first and writes nothing before you approve its plan, so nothing is
destroyed by surprise. But two migrations competing over one tree is a mess, and ours has to
run in a known order relative to theirs.

**l3io 3.x supports BMad 6.x only; l3io 4.x is the line for BMad v7.** Until l3io 4.0.0 ships,
stay on BMad 6.x. A 3.x skill (`/l3io-execute`, `/l3io-plan`, `/l3io-sync`) run on a v7
project stops at activation and says so, rather than running 6.x paths against v7's layout.
That includes a project part-way through upgrading: one where v7's skills are installed, or
where `bmad setup` has run, even though 6.x's files are still there. Run `/l3io-doctor
check-deps` to see which generation is installed; exit 6 means v7 was detected.

Also observed on a real v7 install at the pre-release pin `e435a22`:

- The preview reported its version as **`6.13.0-next`**; released v7 reports 7.x (v7.2.1's
  method record says `7.2.1`), and l3io 4.x requires 7.0.0.
- **Installing for more than one tool counts as duplicates.** Skills installed for both, say,
  Claude Code and Codex land in `.claude/skills` and `.agents/skills`, and v7's setup offers to
  remove one copy of each. Removing the `.claude/skills` copies may stop Claude Code seeing
  them; keep both if you use both tools.
- v7 removed `bmad-prd`, `bmad-prfaq` and `bmad-product-brief`; their work moved to
  `bmad-facilitate`.
- Leftover 6.x skills such as `bmad-create-story` and `bmad-dev-story` are **not** offered for
  removal, by `bmad setup` or by v7's own 6.x cleanup.

## Verifying the upgrade

On 4.x:

```
/l3io-doctor check     # read-only: confirms nothing is left flagged, including a pending bmad migrate
/l3io-doctor version   # the installed l3io version per skill and module; both pm_status copies agree
```

On 3.x:

```
/l3io-doctor check     # read-only: confirms nothing is left flagged
/l3io-help               # confirms state resolves and recommends the next action
```

`/l3io-help` (3.x only) also warns if `state/` is gitignored — worth checking after a migration, since
state that is not committed defeats the layout.

## Backups and rollback

On 4.x, `bmad migrate` takes a full backup before it writes, and l3io-pm's `migration-1` renames
the 3.x source it read aside as `.legacy` (the sharded tree as `state.legacy/`) only after every
datum verifies. A failed verification keeps the source in place.

On 3.x, every one-time migration preserves what it replaced:

| Backup | Left by |
|---|---|
| `*.yaml.legacy` | `split-status`, `migrate-state` |
| `_bmad/state.legacy/` | `migrate-state` (per-epic → sharded) |
| `_bmad/pm-calibration.yaml.legacy` | `migrate-state` |
| `{implementation_artifacts}/state/pm-calibration.yaml.v1` | first calibration write after a v1 → v2 schema migration (written beside the live calibration file, not under `_bmad/`) |
| `_bmad/migration-backup/` | pre-2.5 `migrate-state` (Stage F's "move" option). The current engine renames sources to `*.yaml.legacy` in place, not to a backup directory — you will only see this if your project was migrated under an older release. |

Nothing deletes these automatically, on either line. Once you have verified the result, remove them with:

```
/l3io-doctor clean-legacy
```

It dry-runs first and confirms before deleting.

## Deprecations

| Deprecated | Since | Replacement | Removal |
|---|---|---|---|
| `/l3io-util-cleanup` | 2.1.0 | `/l3io-doctor` | removed in 3.0.0 |
| `migrate-schema`, `split-status`, `reconcile-status` | — | legacy-only bridging modes; `bmad migrate` reads every 3.x layout directly | removed in 4.0.0 |
| `/l3io-pm-execute`, `/l3io-pm-plan`, `/l3io-pm-help`, `/l3io-pm-sync` | 3.1.3 | `/l3io-execute`, `/l3io-plan`; see [What replaced what](#what-replaced-what) | removed in 4.0.0 |
