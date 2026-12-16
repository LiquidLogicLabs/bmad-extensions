# Story readiness dimensions

This is the one canonical statement of what a refined story must cover before it is built.
On BMad v7 it is a session fact for Sofia (`bmad-agent-po`): REFINE writes these dimensions,
and the l3io readiness check in her validate (`spec-align.py check-pointers --story-file`)
enforces them. Neither restates this file.

**There is no second format.** Every dimension is written into the sections v7's story
template already has (Sofia's `story-template.md`): Description, Requirements, Invariants &
Boundaries, Verification and Notes. Do not add acceptance-criteria headings of your own. Write
Requirements as v7 asks — flat atomic EARS clauses, one `shall` each, citing the parent's ids
verbatim — and these dimensions are what those clauses must between them cover.

Infrastructure and configuration stories use the **same** dimensions as code stories, in
different vocabulary. A Terraform module, a pipeline or a policy is held to the same eight
questions; only the words change. Each dimension below gives a CODE line and a CONFIG line;
some add an ALL line that applies to every work type.

## Where each dimension lives

```
## Business dimensions
### Description
### Traced requirements

## Technical dimensions
### Interfaces
### Error handling
### Observability
### Security
### Testability
### Existing library
```

| Dimension | Written as | The check passes when |
|---|---|---|
| Description | `## Description` | it holds 1–2 filled outcome sentences |
| Traced requirements | frontmatter `covers`, cited in `## Requirements` | `covers` names the parent ids and a Requirements item cites each one verbatim; a story with no `parent` numbers its own items `REQ-01`, … |
| Interfaces | a Requirements item or invariant, named by a Notes `Decision:` line | the line names an id this story carries, or says `N/A — <reason>` |
| Error handling | a Requirements item in `IF … THEN` form | one exists, or a Notes `Decision: Error handling — N/A — <reason>` says why none applies |
| Observability | a Requirements item or invariant, named by a Notes `Decision:` line | as Interfaces |
| Security | a Requirements item or invariant, named by a Notes `Decision:` line | as Interfaces |
| Testability | `## Verification`: the table, and the `Verify:` line | every Requirements id has a row whose first cell cites it, and `Verify:` is filled. Never N/A |
| Existing library | a Requirements item or invariant, named by a Notes `Decision:` line | as Interfaces |

## The Decision line

Four dimensions have no section of their own in v7's template, so a story says where it
covers each one with a `Decision:` line in `## Notes` — the marker v7 already allows there.
Write exactly one per dimension, its name first:

```
- Decision: Interfaces — <id>[, <id>…]
- Decision: Observability — <id>[, <id>…]
- Decision: Security — <id>[, <id>…]
- Decision: Existing library — <id>[, <id>…]
```

- `<id>` is a Requirements item of this story (`E01-REQ-04`, `REQ-02`) or a binding invariant
  it lists (`INV-1`). An id the story does not carry fails the check.
- `N/A — <reason>` in place of the ids marks a dimension that does not apply. The reason is
  required: an absent dimension and an inapplicable one look identical otherwise.
- A date may follow the marker, as v7 dates its decisions: `- Decision (2026-12-16): Security —
  N/A — no new input surface`.
- `Error handling` takes a Decision line only to be marked N/A; otherwise it is an
  `IF … THEN` item. `Testability` takes none.
- Any other `Decision:` line is the story's own and is left alone.

## When the check applies

It mirrors what v7 itself holds to full criteria:

- **Checked:** a `type: story` with `refined: true`, or with no `refined` line and real
  Requirements items.
- **Not yet:** `refined: false` — REFINE is not finished; v7 lists it under `ready_to_refine`.
- **Not at all:** a story pulled with no `refined` line and only a `Verify:` under
  Requirements (its entry lets the build take it as it is); a story in v7.0/7.1's generic
  ticket template (`## Done when`, no `## Verification`), which v7 keeps valid; a `bug` or
  `spike`, whose templates carry their own criteria; and a container, whose stories carry its
  criteria.
- **Not repeated:** `tickets.py trace` already resolves `covers` against the parent and checks
  `context:` paths, and Sofia's own Ticket check judges EARS wording.

`modules.l3io-pm.business_ac_required` (default `"CODE,MIXED"`) names the work types for which
a business finding blocks; for the rest it is reported and does not block. The technical
dimensions always block.

## Business dimensions

### Description

- CODE: the observable result for the user or caller, stated so a reviewer can tell whether it happened.
- CONFIG: the operational result, stated as who benefits and what they can now do.
  Example: "support can trace a failed deploy to its triggering change without reading raw logs", not "the pipeline is restructured".
- ALL: what this story deliberately leaves out goes under Invariants & Boundaries as a `Must not change:` line or in the epic's Boundaries, not here.

### Traced requirements

- ALL: `covers` lists the parent epic's `E0X-REQ-xx` / `REQ-NN` ids (or the initiative's `CAP-N` when it has no epics), and each is cited verbatim by a Requirements item. A standalone `backlog/` story has no `covers` and numbers its own items `REQ-01`, ….

## Technical dimensions

### Interfaces

- CODE: function, API and data-model signatures, with types, required fields and versioning.
- CONFIG: module inputs and outputs, variable types and defaults, and the contract other stacks consume.
- ALL: inspect the siblings of every path the story adds or changes and state the conventions they set — companion files, index/barrel or enumeration registration, any per-directory pattern.
  Example: a new `.mjs` module where every module has a `.d.mts` sibling needs its own; a new Terraform module where every module has `variables.tf` and `outputs.tf` needs both.

### Error handling

- CODE: invalid input, timeouts, empty and boundary values, and what the caller sees on failure.
- CONFIG: partial apply, rollback and re-run safety, drift, and what state a half-finished deployment leaves.

### Observability

- CODE: structured logs, metrics and traces, with a correlation ID carried across calls.
- CONFIG: pipeline correlation IDs, deployment and audit logs, and alerts on the resources created.
- ALL: an `(OKR-N)` measurement item counts when it records what an operator needs, not only the business metric.

### Security

- CODE: input validation, authentication and authorisation, secrets handling and data exposure.
- CONFIG: IAM and role assignments, secrets and key storage, and network exposure and segmentation.

### Testability

- CODE: unit, integration and contract tests, and how dependencies are isolated.
- CONFIG: plan or what-if output reviewed before apply, policy checks, and a post-deploy validation.
- ALL: the Check Method column says where the new tests or checks live and how they are named, as the neighbouring ones establish.
  Example (shape only; read the real siblings, do not copy): a suite named for its module, or a policy check wired in beside the others.

### Existing library

- CODE: which library or platform capability already covers this, or why custom code is warranted.
- CONFIG: which published module, action or built-in resource already covers this, or why a bespoke one is warranted.
  Example: use the published `azure/login` action rather than scripting `az login` by hand, or state why its version pin is unacceptable here.
- ALL: when the answer constrains the build (use this library, keep that module), write it as a Requirements item or invariant and name its id; when nothing existing applies, `N/A — <reason>` says what was looked for.
