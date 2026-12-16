# ADR-0018 — Amend ADR-0006's dependency inventory for v7

**Status:** Accepted (user, 2026-11-16)
**Date:** 2026-11-16
**Amends:** ADR-0006, for the 4.x line
**Spec:** §10, §13.2, §13.5

## Context

ADR-0006 keeps an inventory of the BMad skills we depend on, with a status per skill. v7
changes several of them. Measured at `e435a22`: the preview reports `6.13.0-next`;
`bmad-sprint-planning` is absent; `bmad-prd`, `bmad-prfaq` and `bmad-product-brief` moved into
`bmad-facilitate`.

## Decision

The 4.x inventory records:
- `removed`: `bmad-sprint-planning`, `bmad-check-implementation-readiness`,
  `bmad-create-epics-and-stories`, `bmad-prd`, `bmad-prfaq` and `bmad-product-brief`.
- renamed: `bmad-help` → `bmad`; module code `bmm` → `method`.
- no fallback chain to the 6.x shims. A leftover `bmad-create-story` or `bmad-dev-story` is
  never preferred on 4.x, and v7 does not offer to remove them (§13.5).
- version checks accept `6.13.0-next` as the preview, not only `7.*`.

## Consequences

`bmad-deps.py` on 4.x is a v7 checker. The 6.x inventory stays with 3.x.

## Amendment (2026-12-16) — re-baselined at v7.2.1

The inventory is now verified against v7.2.1 (`5b9138e6`), whose records report `7.2.1`; the
`6.13.0-next` reading above describes the preview pin only, and every module record requires
`bmad` 7.0.0 or later. v7.2.1 also retires `bmad-architecture` (replaced by Winston,
`bmad-agent-architect`, whose documents run in `bmad-facilitate`), `bmad-ux` (replaced by
`bmad-agent-ux-designer`) and renames `bmad-help` to `bmad`; each is `removed` with its
replacement. An entry whose `replaced_by` names a skill that is itself `removed` now fails
`check:docs` check 16, so `bmad-architect`, `bmad-ux-review` and
`bmad-check-implementation-readiness` name the skill that replaces them at v7.2.1.
