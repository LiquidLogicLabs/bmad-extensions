# ADR-0010: Business acceptance criteria — authored always, blocked by policy

## Status

Accepted — 2026-10-02.

Number allocated through `pm-status.py adr-reserve`, not chosen by hand; see ADR-0005.

## Context

Stories carried technical acceptance criteria and nothing saying what the story was *for*.
Stories now gain a `## Business acceptance criteria` section, above the technical one, with two
parts: `Outcome`, carrying a resolving `Spec:` pointer into the project's specs, and `Non-goals`,
which takes none — a negative scope statement has nothing to resolve against.

The open question was how a project turns the requirement on and off without the criteria ending
up written nowhere.

## Decision

**Authoring is unconditional; blocking is configurable.** The enricher writes business ACs for
every story regardless of policy. Only a story whose resolved policy is `required` **fails** the
gate on them.

If "not required" also meant "not written", the setting would decay into business ACs existing
nowhere — the exact outcome the change exists to prevent. Policy decides whether a missing or
weak section stops a story, never whether the section is produced.

### The setting is a scalar, in `modules.l3io-pm`

`business_ac_required` is a comma-separated scalar, default `"CODE,MIXED"`. Two reasons it is
neither an array nor per-skill:

1. **Merge semantics.** BMad core's resolver merges scalars by override and arrays by
   concatenation — `config_utils.py`'s `_merge_arrays` returns `list(base) + list(override)` for
   a non-keyed array. Verified against the installed core resolver rather than assumed. An array
   could therefore only ever be *widened* by a team overlay and never narrowed: once any layer
   added a work type, no project could turn the requirement off for it.
2. **One home.** A per-skill `customize.toml` setting would let the enriching skill (`l3io-plan`)
   and the gating skill (`l3io-execute`) disagree about the same story.

### Per-story resolution

1. The story is in `{ui_facing_stories}` → `required`.
2. Else its `work_type` is in `business_ac_required` → `required`.
3. Else `advisory`.

### An unrecognised work type halts

A work type in the setting that is not a known type **halts** rather than being dropped. A
silently dropped typo resolves to "advisory" and disables the gate precisely where someone meant
to enable it.

### `TAC_HEADING` must never be renamed

`check_story()` in `spec-align.py` treats any story lacking the exact h2 held in `TAC_HEADING` as
pre-provenance: its `technical` result is `None` and the function moves on. Renaming that
constant makes every story's technical section unrecognisable at once. Under `--story` (the
ready-for-dev gate) that fails loudly. Under `--all` (the epic-closure sweep) it goes **quiet**,
reporting only INFO — and because that branch skips the rest of the story, its business ACs go
unchecked too. It is the single most dangerous edit to that file. Changing the heading is a
migration, not a rename.

### Migration

A story with no business section is **pre-business**: reported as INFO under `--all`, and a
failure only under `--story --business required`. This mirrors the existing pre-provenance rule,
so existing projects do not newly go red.

## Consequences

- Every newly enriched story carries business ACs whatever the policy; a project setting
  `business_ac_required` narrower than the default still gets the text, just without the block.
- Existing stories are not failed retroactively — only at the moment they next pass the
  ready-for-dev gate under a `required` policy.
- Anyone touching `TAC_HEADING`, or the h2 text it matches, must treat it as a migration of every
  consuming project's stories.
- A typo in `business_ac_required` stops work loudly instead of weakening the gate quietly.

## Amendment (2026-12-16) — readiness is read from v7.2.1's story template; no l3io sections

BMad v7.2.1's story template (`bmad-agent-po/assets/story-template.md`) already carries what
the two l3io sections said: `## Description` is the outcome, `covers` plus verbatim
`E0X-REQ-xx`/`REQ-NN` citations in `## Requirements` trace it to the parent, EARS `IF … THEN`
items are the failure paths, and `## Verification` is a per-requirement table plus a `Verify:`
line. Writing `## Business acceptance criteria` and `## Technical acceptance criteria` beside
them was a second criteria format in the same file, with `Outcome` duplicating Description and
`Non-goals` duplicating `Must not change:`, and with `Spec:` pointers duplicating `context:` and
References, which `tickets.py trace` already resolves. Decided by the user (D4 of
`docs/superpowers/plans/2026-12-16-v7.2.1-alignment.md`).

**Decision.** l3io adds no section to a story. `spec-align.py check-pointers --story-file`, the
Ticket check wired into Sofia's validate, reads the dimensions from the template's own sections,
as `skills/_shared/ac-dimensions.md` (Sofia's session fact) maps them:

- business — **Description** (filled) and **Traced requirements** (`covers` non-empty and each id
  cited by a Requirements item; a story with no `parent` numbers its own `REQ-NN` items);
- technical — **Error handling** (an `IF … THEN` item), **Testability** (a Verification row
  per Requirements id and a filled `Verify:`; never N/A), and **Interfaces**, **Observability**,
  **Security** and **Existing library**, each a `- Decision: <dimension> — <id>[, <id>…]` line
  in `## Notes` naming a Requirements item or binding `INV-N` of the story, or
  `- Decision: <dimension> — N/A — <reason>`. `Decision:` is a marker v7 already allows in a
  story's Notes, so the convention needs no template change and is greppable. Error handling
  takes a Decision line only to be marked N/A.

What v7 already enforces is not repeated: `trace` resolves `covers` against the parent
(`dangling_covers`, `uncovered_ids`) and checks `context:` paths, and Sofia's own Ticket check
judges EARS wording.

**What v7 tolerates is tolerated.** A story is held to the dimensions only when v7 holds it to
full criteria: `refined: false` (REFINE unfinished), a story pulled with no `refined` line and
only a `Verify:` under Requirements, a v7.0/7.1 generic-template story (`## Done when`, no
`## Verification`), a `bug` and a `spike` all pass with an `INFO` line. A container is refused.

**`business_ac_required` keeps its name and meaning.** v7 tickets carry no work type, but the
checking agent still passes `--work-type` for what the ticket changes, and the policy still
decides only whether a business finding blocks. Authoring stays unconditional: REFINE writes
the Description and traced ids for every story, as v7 asks anyway. The scalar and
halt-on-unknown-type rules above stand.

**Superseded above:** the `## Business acceptance criteria` section (`Outcome`, `Non-goals`),
the `Spec:` provenance rule, the `TAC_HEADING` warning — there is no heading left to rename;
the new equivalent hazard is renaming a dimension, which check 13 now compares across
`DIMENSIONS`, `BUSINESS_DIMENSIONS`, `DECISION_DIMENSIONS` and `ac-dimensions.md` — and the
pre-business / pre-provenance migration rule. `check-pointers --story`, `--all` and the
`sections` subcommand, which read only the 3.x tree, are removed; nothing in 4.x, the
migration included, called them, and `/l3io-doctor`'s health Check 11 (the `--all` sweep) is
retired. The subcommand keeps the name `check-pointers` because every wired project's
`workflow.checks.ticket` entry invokes it by that name.

**Known limit.** A team that sets Sofia's `workflow.ticket_template` to its own template gets a
story without these sections, and the check fails it. Such a team unwires
`l3io-check-technical-ac` or maps its template onto these sections.
