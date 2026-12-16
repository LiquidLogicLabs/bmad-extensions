# v7 fixture

A real BMad v7 project, built from a pinned upstream commit. It is used to check the v7
layer design's claims against an install rather than against source reading.

```bash
tests/fixtures/v7/make-fixture.sh 5b9138e610fb5f9d16e302b4be3f5f031f440864 /tmp/v7fixture
```

The fixture is built on demand, not committed: it is an install, and v7 rewrites `_bmad/` on
every setup. The pin is v7.2.1 (2026-12-06), the same commit as `PIN` in
`scripts/fetch-bmad-tool.mjs`.

What was observed on it is recorded in
`docs/superpowers/specs/2026-10-16-bmad-v7-layer-design.md` §13.5.
