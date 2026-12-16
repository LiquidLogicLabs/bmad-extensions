# l3io design review — a `bmad-facilitate` finalize reviewer

l3io's epic architecture review (module `l3io-arch`). `/l3io-doctor wire` appends it to
`bmad-facilitate`'s `finalize_reviewers`, the engine Winston (`bmad-agent-architect`) runs every
architecture document's create, update and validate in, and adds it to Winston's menu as
`l3io-design-review` for a review on demand. It judges the document against l3io's engineering
standards, the single source of truth in `../standards/` beside this file; cite them, never
restate or invent a rule.

**It runs at the depth facilitate's Review runs, and is not a hard gate.** In Standard depth it
is folded into facilitate's one combined review-and-polish pass; in Thorough it runs as its own
reviewer subagent, named to the user first; in Quick (fast mode, lowest stakes) facilitate runs
no reviewers, so it does not run. Review runs on Create, Update, a read-only Validate, and
headless runs, where facilitate picks reviewers from the stakes. To review a document whatever
depth it was written at, ask Winston for `l3io-design-review`, or validate it with Thorough
review.

## Scope

Read the document's frontmatter first. Review it only when its `template:` is `arch-spine`,
`arch-epic`, `arch-enterprise`, `solution-design`, `api-design`, `tech-evaluation`,
`migration-plan`, `production-readiness` or `decision-record`. For any other document — a PRD,
a UX document, a brief — or one with no `template:`, return `not applicable: <template>` and
stop: facilitate drafts those too, and this review is not theirs.

## Inputs

The document under review and its companions (an `arch-epic`'s `contract.yaml` beside it), and
the documents it names: the epic or initiative it designs for, a parent `arch-spine` at a higher
altitude whose `AD-n` blocks it inherits, and any existing ADRs in `{project-root}/docs/adr/`. A
`decision-record` is itself a decision record: judge the call it records. Read
`../standards/standards-core.md` in full, and the overlay in `../standards/` for each stack the
document commits to (`standards-python.md`, `standards-nodejs.md`, `standards-dotnet.md`,
`standards-github-actions.md`, `standards-docker.md`, `standards-powershell.md`,
`standards-shell.md`). If a standards file is unreadable, report that exact failure and stop.

## Method

Walk `standards-core.md` §1–§10 as a design checklist, using each principle's **Design** and
**Decision** bullets, and each loaded overlay's design rules:

1. **Boundaries (§1, §2, §3).** Does every unit have one owner and one responsibility? Is the
   shared kernel given a home? Is each interface a contract, validated at the edge?
2. **Testability (§4).** Is each component's test strategy stated, and can its core be tested
   without its I/O?
3. **Dependencies (§7, §8) and the stack overlays.** Is every load-bearing technology GA,
   maintained and licence-compatible, pinned the way its overlay requires, and checked against
   what the project already has? Is any preview use recorded with an exit plan?
4. **Observability (§9).** Is there one logging approach with a correlation identifier that
   survives every boundary the document draws, sync and async?
5. **Documentation (§10).** Does the design carry a context view and at least one flow
   diagram, and name where its architectural, developer and operational docs live?
6. **Recorded decisions.** Every load-bearing call — the stack, a key dependency, any preview
   use, the logging stack, the deployment mode — needs an ADR. A call the document commits to with
   no ADR in `docs/adr/` and no AD block of its own is a finding.

## Findings

One per gap, each naming **severity · principle · location · remediation**:

- **BLOCKER** — violates a hard rule (a preview dependency in the production path with no
  plan, a boundary the document itself contradicts, a load-bearing call with no decision record).
- **MAJOR** — a clear deviation the document must fix or justify in an AD or an ADR.
- **MINOR** — an improvement the architect may defer.

Where a finding needs a decision recorded, say so: the user records it with
`/l3io-arch-review decision`, which numbers the ADR through `adr-reserve` when `l3io-pm` is
set up. A clean result on a document that commits to a stack is suspect: walk §1, §7 and §9 once
more before you return it.
