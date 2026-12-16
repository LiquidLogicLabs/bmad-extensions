# Overlays — empty by design (Phase 3)

This directory is where `l3io-doctor`'s `overlay` mode will look for customization TOML
this package ships for BMad core skills — `bmad-build`, `bmad-review`, and the story skills. It
holds no TOML on purpose: Phase 1/2 ("scaffold the overlay owner") wrote the mode's contract,
and the overlay **content** is Phase 3.

**The mode itself is not installed.** Its contract lives beside this file as
`overlay-mode.md`, not under `steps/`, and `/l3io-doctor` has no `overlay` keyword — all
three of its actions would report "nothing ships yet" while this directory has no TOML in it.
Phase 3 restores the keyword by moving that contract back under the skill's `steps/`
directory and adding its routing row in `SKILL.md`.

## What was planned here, and where it went on BMad v7

`docs/superpowers/specs/2026-09-20-l3io-customization-layer-design.md` §5 (Phase 3) planned
these overlays for BMad 6.x. On v7 each became an entry `/l3io-doctor wire` writes and `unwire`
removes (`assets/wire-in.toml`, ADR-0020), or was dropped:

- `review_layers` `l3io-spec-alignment` (`spec-align.py check-pointers` against the diff) —
  dropped: on v7.2.1 `check-pointers --story-file` is a readiness check in Sofia's validate,
  reading the story template's own sections; stories carry no `Spec:` pointers.
- `[[workflow.lenses]]` for `l3io-sec-redteam`'s threat lenses and `l3io-arch-review`'s
  standards — the lens entries on `bmad-review` and every thorough review.
- `persistent_facts` — `facts/ac-dimensions.md` on Sofia, the core standards on Winston, and
  `facts/spec-sync.md` on `bmad-retrospective`.
- (no `implementation_handoff` override: implementation is `bmad-build-auto`'s alone, ADR-0018)
- `on_complete` through `pm-status.py` — `build-close` and `epic-close`.

Each overlay is named `<skill>.toml` (e.g. `bmad-build.toml`), using the root key
(`[agent]` or `[workflow]`) that skill's own `customize.toml` requires — see root `CLAUDE.md`'s
Skill Authoring Conventions table.

## The one rule that does not change in Phase 3

**Nothing in this directory is ever written to `{project-root}/_bmad/custom/` by this
package.** BMad Builder is explicit: *"There is no supported pattern for modules to write into
`_bmad/custom/`"* — that space belongs to the end user. `overlay diff` will render a file from here
to a staging path and hand the user one `cp` command; `overlay verify` will check whether they
ran it. If Phase 3 ever needs to change that, it is a decision recorded in an ADR, not a quiet
addition to a script. On v7 that decision was taken for `wire`, not for this
directory: ADR-0020 records it.
