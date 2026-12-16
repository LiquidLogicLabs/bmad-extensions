#!/usr/bin/env bash
# Re-record the v7-status-{program,core,edge,solo}.json fixtures with BMad v7's own tickets.py.
#
# Usage: tests/l3io-plan/fixtures/record-v7-containers.sh <path to tickets.py at the pin>
#   (bmod-method/scripts/tickets.py, with its sibling frontmatter.py beside it)
#
# The JSON is what `tickets.py status` prints for the two container shapes v7.2.1 added beside
# an initiative: a program (`program-suite`) holding two initiatives nested in its `tickets/`
# folder, the second waiting on the first, and a standalone top-level epic (`epic-solo`) whose
# status has `tickets` and no `epics`. `v7-status-core.json` and `v7-status-edge.json` are the
# program's two initiatives, each holding one epic.
set -euo pipefail

tickets_py="${1:?usage: $0 <tickets.py>}"
here="$(cd "$(dirname "$0")" && pwd)"
work="$(mktemp -d)"
trap 'rm -rf "$work"' EXIT

mkdir -p "$work/_bmad"
out="$work/_bmad-output"

w() { mkdir -p "$(dirname "$1")"; cat >"$1"; }
container() { w "$1/$(basename "$1").md" <<<"---
type: $2
---
# $(basename "$1")"; }

prog="$out/program-suite"
container "$prog" program
w "$prog/tickets/tickets.toml" <<'T'
[[initiative]]
id = 1
slug = "initiative-core"
title = "Core"

[[initiative]]
id = 2
slug = "initiative-edge"
title = "Edge"
after = [{ initiative = 1, needs = "sign-in for the edge to protect" }]
T
for pair in core:epic-auth:Login edge:epic-cdn:Cache; do
  IFS=: read -r ini epic title <<<"$pair"
  container "$prog/tickets/initiative-$ini" initiative
  w "$prog/tickets/initiative-$ini/tickets/tickets.toml" <<T
[[epic]]
id = 1
slug = "$epic"
title = "$title epic"
T
  container "$prog/tickets/initiative-$ini/tickets/$epic" epic
  w "$prog/tickets/initiative-$ini/tickets/$epic/tickets/tickets.toml" <<T
[[entry]]
id = 1
type = "story"
title = "$title"
T
done

container "$out/epic-solo" epic
w "$out/epic-solo/tickets/tickets.toml" <<'T'
[[entry]]
id = 1
type = "story"
title = "First"

[[entry]]
id = 2
type = "story"
title = "Second"
after = [1]
T

cd "$work"
st() { uv run --quiet "$tickets_py" --project-root . status "$1"; }
st "$prog" >"$here/v7-status-program.json"
st "$prog/tickets/initiative-core" >"$here/v7-status-core.json"
st "$prog/tickets/initiative-edge" >"$here/v7-status-edge.json"
st "$out/epic-solo" >"$here/v7-status-solo.json"
