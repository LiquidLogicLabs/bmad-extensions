#!/usr/bin/env -S uv run --quiet --script
# /// script
# requires-python = ">=3.11"
# dependencies = ["tomlkit>=0.13"]
# ///
"""
wire-in.py -- attach l3io entries to a team's BMad v7 customization files, and remove them.

Why this exists (ADR-0020)
--------------------------
BMad v7 resolves every customizable skill from three layers: the skill's shipped
`customize.toml`, the team's `_bmad/custom/<skill>.toml`, and the user's
`_bmad/custom/<skill>.user.toml`. A module has no layer of its own, so attaching our lenses,
facts and hooks means writing into the team's file -- a file the team also edits by hand.
This script is the one place that does it. It is round-trip safe (tomlkit), idempotent,
never overwrites a team's value, and records what it added so `unwire` removes exactly that.

Entry kinds (`assets/wire-in.toml`), and the resolver semantics each one follows
---------------------------------------------------------------------------------
The v7 resolver (`config_utils.structural_merge`) replaces scalars, appends plain arrays,
and merges arrays of tables by `code`, else `id`, when every item carries that field.

  keyed   one table appended to an array of tables (`workflow.lenses`, `agent.menu`).
          Identity is the item's `code`, else its `id` -- the resolver's own order. An item
          the team already holds under that identity wins and ours is not added. The
          identity must start with `l3io-`: an identity equal to a shipped default's would,
          from the team layer, REPLACE BMad's own entry rather than add beside it.
  list    one string appended to a plain array (`activation_steps_*`, `persistent_facts`),
          never twice.
  scalar  a single-slot string hook (`on_complete`, `tickets_after`). Set only when the key
          is absent or empty; any other team value is a refusal naming both values.

A release that rewords an entry
-------------------------------
The ledger records the value each entry last wrote. When the team file still holds that
value and the shipped one has changed, wire replaces it in place and reports `updated`: a
scalar would otherwise read as a team value and be refused, and a list value would be
appended beside the old one, so the host ran both. A value the team has edited since is
theirs, and is left as the kinds above say.

Entries that call a module's script
-----------------------------------
An entry carrying `requires = "<module>"` runs a script that module's `bmad setup` installs
under `{project-root}/_bmad/<module>/scripts/`. It is `skipped`, with nothing written, while
that script is absent: a hook naming a command the project cannot run would fail inside
every invocation of the host skill. Run `wire` again after setting the module up.

Team rules (`_bmad/custom/rules.toml`)
--------------------------------------
BMad v7.2.1 adds a cross-skill team layer: `[[rules]]` tables, each with `match` (fnmatch
globs over skill names, default every skill) and a `[rules.workflow]` / `[rules.agent]`
payload. For each skill a matching rule merges BEFORE that skill's `<skill>.toml`
(`config_utils.load_customization_for_roots`, :1450-1495 at v7.2.1), so a value we write
into `<skill>.toml` silently beats a rule the team set for that key. Before writing, wire
therefore reads `rules.toml` and treats a matching rule's value like a team value: a
different single-value hook is `refused` naming the rule, an equal one is `present`, a list
value the rule already holds is `present` (writing it again would list it twice), and a
keyed entry the rule holds under our identity is `yielded`. A hook an earlier wire already
wrote over a rule is reported `refused` too, since it is overriding the team's rule now.
`rules.user.toml` is a person's layer, merged after `<skill>.toml`; it is not read here.

Byte-exact unwire
-----------------
The ledger (`{output_folder}/l3io/wire-in.json`) keeps, per file, the bytes it held before
our first write and the SHA-256 of what we last wrote. If the file still hashes to that,
unwire puts the old bytes back (or deletes a file we created). If the team has edited it
since, unwire removes only the entries it recorded, each only while it still equals what
we wrote, and says so. A later wire over a team-edited file voids the saved bytes, because
restoring them would discard the team's edit.

Stale hosts
-----------
`stale` reads and writes nothing but reports each `_bmad/custom/<skill>.toml` holding l3io
entries for a skill no entry targets any more -- `bmad-architecture`'s, left by a wire run
before v7.2.1 retired that skill. No skill reads such a file, so what it holds never runs.
`recorded`: the ledger names the file, so `unwire` then `wire` removes it (byte-exact, as
above) and re-homes the entries. `unrecorded`: no ledger names it; the l3io entries in it are
the team's to delete by hand.

Exit codes: 0 done (or nothing to do), 3 one or more refusals -- nothing written for those
entries, everything else applied -- 2 usage, an invalid entries file, or a TOML parse error.
"""
from __future__ import annotations

import argparse
import fnmatch
import hashlib
import json
import os
import re
import subprocess
import sys
import tempfile
import tomllib
from pathlib import Path
from typing import Any

try:
    import tomlkit
    from tomlkit.exceptions import TOMLKitError
    from tomlkit.items import AoT, Array, Table
except ImportError:  # pragma: no cover
    sys.stderr.write("error: tomlkit is required. Run this script with `uv run`.\n")
    sys.exit(2)

EXIT_OK, EXIT_USAGE, EXIT_REFUSED = 0, 2, 3
KINDS = ("keyed", "list", "scalar")
IDENTITY_FIELDS = ("code", "id")  # config_utils._KEYED_MERGE_FIELDS, in its order
OUR_PREFIX = "l3io-"
SKILL_RE = re.compile(r"^[a-z0-9][a-z0-9-]*$")
PATH_RE = re.compile(r"^[A-Za-z0-9_-]+(\.[A-Za-z0-9_-]+)+$")
LEDGER_VERSION = 1
# What `requires` may name, and the installed file whose presence satisfies it: a file each
# module declares under `[skill] scripts`, so `bmad setup <module>` is what installs it.
REQUIRES = {
    "l3io-pm": "_bmad/l3io-pm/scripts/pm_status/__main__.py",
    "l3io-arch": "_bmad/l3io-arch/scripts/standards/standards-core.md",
    "l3io-sec": "_bmad/l3io-sec/scripts/lenses/l3io-threat-external.md",
}
DEFAULT_ENTRIES = Path(__file__).resolve().parent.parent / "assets" / "wire-in.toml"
RULES_REL = "_bmad/custom/rules.toml"
RULE_SURFACES = ("agent", "workflow")


class UsageError(Exception):
    pass


def sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def atomic_write(path: Path, data: bytes) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp = tempfile.mkstemp(prefix=f".{path.name}.", dir=path.parent)
    try:
        with os.fdopen(fd, "wb") as fh:
            fh.write(data)
        os.replace(tmp, path)
    except BaseException:
        if os.path.exists(tmp):
            os.unlink(tmp)
        raise


def plain(value: Any) -> Any:
    return value.unwrap() if hasattr(value, "unwrap") else value


# --------------------------------------------------------------------------- config


def resolve_output_folder(root: Path, override: str | None) -> Path:
    """`core.output_folder` from BMad's resolver, `{project-root}` expanded.

    v7 returns the value as written in `_bmad/config.toml`, which is the literal
    `{project-root}/_bmad-output`; taking it unexpanded would put the ledger in a directory
    named `{project-root}`. A resolver that is present but fails is fatal rather than a
    fallback: a ledger written somewhere a later unwire does not look is unrecoverable.
    """
    if override:
        value = override
    else:
        value = "{project-root}/_bmad-output"
        resolver = root / "_bmad" / "scripts" / "resolve_config.py"
        if resolver.is_file():
            proc = subprocess.run(
                [sys.executable, str(resolver), "--project-root", str(root),
                 "--key", "core.output_folder"],
                capture_output=True, text=True, check=False)
            if proc.returncode != 0:
                raise UsageError(f"{resolver} failed (exit {proc.returncode}): "
                                 f"{proc.stderr.strip()}")
            try:
                found = json.loads(proc.stdout).get("core.output_folder")
            except json.JSONDecodeError as e:
                raise UsageError(f"{resolver} printed non-JSON: {e}") from e
            if isinstance(found, str) and found.strip():
                value = found
    value = value.replace("{project-root}", str(root))
    out = Path(value)
    return out if out.is_absolute() else root / out


def ledger_path(output_folder: Path) -> Path:
    return output_folder / "l3io" / "wire-in.json"


def load_ledger(path: Path) -> dict:
    if not path.is_file():
        return {"version": LEDGER_VERSION, "files": {}}
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as e:
        raise UsageError(f"ledger {path} is not valid JSON: {e}") from e
    if not isinstance(data, dict) or not isinstance(data.get("files"), dict):
        raise UsageError(f"ledger {path} has no `files` map")
    return data


def save_ledger(path: Path, ledger: dict) -> None:
    if not ledger["files"]:
        if path.exists():
            path.unlink()
        return
    atomic_write(path, (json.dumps(ledger, indent=2, sort_keys=True) + "\n").encode())


# --------------------------------------------------------------------------- entries


def load_entries(path: Path, include_test_only: bool) -> list[dict]:
    try:
        doc = tomlkit.parse(path.read_text(encoding="utf-8")).unwrap()
    except OSError as e:
        raise UsageError(f"cannot read entries file {path}: {e}") from e
    except (TOMLKitError, UnicodeDecodeError) as e:
        raise UsageError(f"entries file {path} is not valid TOML: {e}") from e
    raw = doc.get("entry", [])
    if not isinstance(raw, list):
        raise UsageError(f"{path}: `entry` must be an array of tables")
    seen: set[str] = set()
    entries = []
    for i, e in enumerate(raw):
        where = f"{path}: entry {i + 1}"
        if not isinstance(e, dict):
            raise UsageError(f"{where}: not a table")
        eid, skill, kind, dotted = e.get("id"), e.get("skill"), e.get("kind"), e.get("path")
        if not isinstance(eid, str) or not eid or eid in seen:
            raise UsageError(f"{where}: `id` must be a unique non-empty string")
        seen.add(eid)
        if not isinstance(skill, str) or not SKILL_RE.match(skill):
            raise UsageError(f"{where} ({eid}): `skill` must be a skill name, got {skill!r}")
        if kind not in KINDS:
            raise UsageError(f"{where} ({eid}): `kind` must be one of {', '.join(KINDS)}")
        if not isinstance(dotted, str) or not PATH_RE.match(dotted):
            raise UsageError(f"{where} ({eid}): `path` must be a dotted key such as "
                             f"`workflow.lenses`, got {dotted!r}")
        value = e.get("value")
        if kind == "keyed":
            if not isinstance(value, dict):
                raise UsageError(f"{where} ({eid}): a keyed entry's `value` is a table")
            field = next((f for f in IDENTITY_FIELDS if f in value), None)
            ident = value.get(field) if field else None
            if not isinstance(ident, str) or not ident.startswith(OUR_PREFIX):
                raise UsageError(f"{where} ({eid}): a keyed entry needs a `code` or `id` "
                                 f"starting with `{OUR_PREFIX}`, got {ident!r}")
            e = {**e, "field": field, "ident": ident}
        elif not isinstance(value, str) or not value:
            raise UsageError(f"{where} ({eid}): a {kind} entry's `value` is a non-empty string")
        req = e.get("requires")
        if req is not None and req not in REQUIRES:
            raise UsageError(f"{where} ({eid}): `requires` must be one of "
                             f"{', '.join(sorted(REQUIRES))}, got {req!r}")
        if e.get("test_only") and not include_test_only:
            continue
        entries.append(e)
    return entries


# --------------------------------------------------------------------------- team rules


def load_team_rules(root: Path) -> list[tuple[str, tuple[str, ...], dict]]:
    """`[[rules]]` from the team's `_bmad/custom/rules.toml`: (label, patterns, payload).

    Read the way v7 reads it (`config_utils._parse_rules_data` at v7.2.1): `match` absent
    means every skill, a string is one pattern, a list several. A file v7 would refuse is a
    usage error here too, because the team's every render already fails on it.
    """
    path = root / RULES_REL
    if not path.is_file():
        return []
    try:
        data = tomllib.loads(path.read_text(encoding="utf-8-sig"))
    except (tomllib.TOMLDecodeError, UnicodeDecodeError) as err:
        raise UsageError(f"{RULES_REL}: not valid TOML, nothing written: {err}") from err
    raw = data.get("rules", [])
    if not isinstance(raw, list):
        raise UsageError(f"{RULES_REL}: `rules` must be an array of tables ([[rules]])")
    out = []
    for i, rule in enumerate(raw):
        if not isinstance(rule, dict):
            raise UsageError(f"{RULES_REL}: rules[{i}] must be a table")
        match = rule.get("match", "*")
        patterns = (match,) if isinstance(match, str) else match
        if (not isinstance(patterns, (list, tuple)) or not patterns
                or not all(isinstance(x, str) and x.strip() for x in patterns)):
            raise UsageError(f"{RULES_REL}: rules[{i}].match must be a pattern string or a "
                             f"non-empty list of them")
        rid = rule.get("id")
        label = f"rule {rid!r}" if isinstance(rid, str) and rid.strip() else f"rules[{i}]"
        payload = {k: rule[k] for k in RULE_SURFACES if isinstance(rule.get(k), dict)}
        out.append((label, tuple(x.strip() for x in patterns), payload))
    return out


def rule_values(rules, skill: str, dotted: str) -> list[tuple[str, Any]]:
    """(label, value) for each rule matching `skill` that sets `dotted`, in merge order."""
    found = []
    for label, patterns, payload in rules:
        if not any(fnmatch.fnmatchcase(skill, pat) for pat in patterns):
            continue
        node: Any = payload
        for part in dotted.split("."):
            if not isinstance(node, dict) or part not in node:
                break
            node = node[part]
        else:
            found.append((label, node))
    return found


def rule_conflict(e: dict, mine: dict | None, have: Any, rules) -> tuple[str, str] | None:
    """(status, detail) when a matching team rule already decides this entry, else None."""
    dotted, kind, where = e["path"], e["kind"], f"{RULES_REL} ({{}})"
    for label, value in reversed(rule_values(rules, e["skill"], dotted)):
        src = where.format(label)
        if kind == "keyed":
            if isinstance(value, list) and any(
                    isinstance(item, dict) and item.get(e["field"]) == e["ident"]
                    for item in value) and not mine:
                return "yielded", (f"{dotted} already holds a team entry with "
                                   f"{e['field']}={e['ident']} from {src}; the team's wins")
        elif kind == "list":
            if isinstance(value, list) and e["value"] in value and not mine:
                return "present", f"{dotted} already holds {e['value']!r} from {src} (the team's)"
        else:
            # A skill's own file merges after rules.toml, so a value the team already sets
            # there -- even "" -- has overridden the rule; only nothing, or ours, is judged.
            ours_there = bool(mine) and have == e["value"]
            if (have is not None and not ours_there) or not isinstance(value, str) or not value:
                return None
            if value == e["value"]:
                if mine:
                    return None
                return "present", f"{dotted} already = {value!r} from {src} (the team's)"
            verb = ("l3io's value, written by an earlier wire, overrides" if mine
                    else "writing l3io's value would override")
            return "refused", (f"{dotted} is set by the team in {src} to {value!r}; l3io "
                               f"wants {e['value']!r}, and {verb} that rule for "
                               f"{e['skill']} (its own file merges after rules.toml). Compose "
                               f"the two in the rule, or narrow its match, then re-run")
    return None


# --------------------------------------------------------------------------- tree walking


def find_parent(doc, dotted: str):
    """The container holding the last key of `dotted`, or None if a segment is absent.
    Raises TypeError when a segment exists but is not a table."""
    node = doc
    for part in dotted.split(".")[:-1]:
        if part not in node:
            return None
        node = node[part]
        if not isinstance(node, (Table, dict)):
            raise TypeError(f"`{part}` is not a table")
    return node


def ensure_parent(doc, dotted: str) -> tuple[Any, list[str]]:
    """The parent table of `dotted`, creating missing tables; returns those it created."""
    node, created, prefix = doc, [], []
    for part in dotted.split(".")[:-1]:
        prefix.append(part)
        if part not in node:
            node[part] = tomlkit.table(is_super_table=True)
            created.append(".".join(prefix))
        node = node[part]
        if not isinstance(node, (Table, dict)):
            raise TypeError(f"`{'.'.join(prefix)}` is not a table")
    return node, created


def custom_rel(skill: str) -> str:
    return f"_bmad/custom/{skill}.toml"


def recorded(rec: dict | None, eid: str) -> dict | None:
    if not rec:
        return None
    return next((x for x in rec["entries"] if x["id"] == eid), None)


def apply_entry(doc, e: dict, rec: dict | None, rules=()) -> tuple[str, str, dict | None]:
    """Apply one entry to `doc`. Returns (status, detail, ledger record or None)."""
    dotted, leaf, kind = e["path"], e["path"].split(".")[-1], e["kind"]
    mine = recorded(rec, e["id"])
    try:
        parent = find_parent(doc, dotted)
    except TypeError as err:
        return "refused", f"{dotted}: {err}", None
    current = parent.get(leaf) if parent is not None else None
    have = plain(current) if current is not None else None
    clash = rule_conflict(e, mine, have, rules)
    if clash:
        return clash[0], clash[1], None

    if kind == "keyed":
        if current is not None and not isinstance(current, (AoT, list)):
            return "refused", f"{dotted} is not an array of tables", None
        for item in current or []:
            if isinstance(item, (Table, dict)) and plain(item.get(e["field"])) == e["ident"]:
                if mine and plain(item) == mine["value"] != e["value"]:
                    item.clear()
                    for k, v in e["value"].items():
                        item[k] = v
                    return "updated", f"{dotted} {e['field']}={e['ident']}", {
                        **mine, "value": e["value"]}
                if mine:
                    return "already", f"{dotted} {e['field']}={e['ident']}", None
                return ("yielded", (f"{dotted} already holds a team entry with "
                                    f"{e['field']}={e['ident']}; the team's wins"), None)
    elif kind == "list":
        if current is not None and not isinstance(current, (Array, list)):
            return "refused", f"{dotted} is not an array", None
        if current is not None and e["value"] in plain(current):
            if mine:
                return "already", f"{dotted} holds {e['value']!r}", None
            return "present", f"{dotted} already holds {e['value']!r} (the team's)", None
        if mine and current is not None and mine["value"] in plain(current):
            current[plain(current).index(mine["value"])] = e["value"]
            return "updated", f"{dotted} holds {e['value']!r}", {**mine, "value": e["value"]}
    else:
        if have == e["value"]:
            if mine:
                return "already", f"{dotted} = {e['value']!r}", None
            return "present", f"{dotted} already = {e['value']!r} (the team's)", None
        if mine and have == mine["value"]:
            parent[leaf] = e["value"]
            return "updated", f"{dotted} = {e['value']!r}", {**mine, "value": e["value"]}
        if have is not None and have != "":
            return ("refused", (f"{dotted} is already set by the team to {have!r}; l3io "
                                f"wants {e['value']!r}. A single-value hook holds one value -- "
                                f"compose the two by hand or clear the team's value, then "
                                f"re-run"), None)

    parent, created = ensure_parent(doc, dotted)
    record = {"id": e["id"], "kind": kind, "path": dotted, "created": created,
              "value": e["value"]}
    if kind == "keyed":
        if leaf not in parent:
            parent[leaf] = tomlkit.aot()
            created.append(dotted)
        table = tomlkit.table()
        for k, v in e["value"].items():
            table[k] = v
        parent[leaf].append(table)
        record.update(field=e["field"], ident=e["ident"])
    elif kind == "list":
        if leaf not in parent:
            parent[leaf] = tomlkit.array()
            created.append(dotted)
        parent[leaf].append(e["value"])
    else:
        record["prior"] = "absent" if leaf not in parent else ""
        parent[leaf] = e["value"]
    return "applied", dotted, record


# --------------------------------------------------------------------------- wire


def cmd_wire(args) -> tuple[int, list[dict]]:
    root = Path(args.project_root).resolve()
    entries = load_entries(Path(args.entries) if args.entries else DEFAULT_ENTRIES,
                           args.include_test_only)
    lpath = ledger_path(resolve_output_folder(root, args.output_folder))
    ledger = load_ledger(lpath)
    rules = load_team_rules(root)

    by_file: dict[str, list[dict]] = {}
    for e in entries:
        by_file.setdefault(custom_rel(e["skill"]), []).append(e)

    # Parse every target before writing any, so a parse error writes nothing at all.
    parsed = {}
    for rel in by_file:
        path = root / rel
        before = path.read_bytes() if path.is_file() else None
        try:
            doc = tomlkit.parse(before.decode("utf-8")) if before is not None else \
                tomlkit.document()
        except (TOMLKitError, UnicodeDecodeError) as err:
            raise UsageError(f"{rel}: not valid TOML, nothing written: {err}") from err
        parsed[rel] = (path, before, doc)

    results, refused, ledger_dirty = [], False, False
    for rel, file_entries in by_file.items():
        path, before, doc = parsed[rel]
        rec = ledger["files"].get(rel)
        new_records = []
        for e in file_entries:
            missing = e.get("requires") and not (root / REQUIRES[e["requires"]]).is_file()
            if missing:
                results.append({"id": e["id"], "file": rel, "status": "skipped",
                                "detail": (f"{e['requires']} is not set up "
                                           f"({REQUIRES[e['requires']]} is absent); run "
                                           f"`bmad setup {e['requires']}`, then wire again")})
                continue
            status, detail, record = apply_entry(doc, e, rec, rules)
            refused |= status == "refused"
            results.append({"id": e["id"], "file": rel, "status": status, "detail": detail})
            if record:
                new_records.append(record)
        if not new_records:
            continue
        after = doc.as_string().encode("utf-8")
        atomic_write(path, after)
        before_bytes = before if before is not None else b""
        if rec is None:
            rec = {"created": before is None, "pre_wire": before_bytes.decode("utf-8"),
                   "entries": []}
            ledger["files"][rel] = rec
        elif sha256(before_bytes) != rec.get("post_wire_sha256"):
            # Edited since our last write: the saved bytes would discard that edit.
            rec["pre_wire"] = None
            rec["created"] = rec.get("created", False) or before is None
        rec["entries"] = [x for x in rec["entries"]
                          if x["id"] not in {r["id"] for r in new_records}] + new_records
        rec["post_wire_sha256"] = sha256(after)
        ledger_dirty = True
    if ledger_dirty:
        save_ledger(lpath, ledger)
    return (EXIT_REFUSED if refused else EXIT_OK), results


# --------------------------------------------------------------------------- unwire


def remove_entry(doc, r: dict) -> str:
    dotted, leaf = r["path"], r["path"].split(".")[-1]
    try:
        parent = find_parent(doc, dotted)
    except TypeError:
        parent = None
    if parent is None or leaf not in parent:
        return "gone"
    current = parent[leaf]
    if r["kind"] == "keyed":
        for i, item in enumerate(current):
            if isinstance(item, (Table, dict)) and plain(item.get(r["field"])) == r["ident"]:
                if plain(item) != r["value"]:
                    return "left (edited since wire)"
                del current[i]
                break
        else:
            return "gone"
    elif r["kind"] == "list":
        values = plain(current)
        if not isinstance(values, list) or r["value"] not in values:
            return "gone"
        del current[values.index(r["value"])]
    else:
        if plain(current) != r["value"]:
            return "left (edited since wire)"
        if r.get("prior") == "absent":
            del parent[leaf]
        else:
            parent[leaf] = ""
    for dotted_created in sorted(r.get("created", []), key=lambda p: -p.count(".")):
        try:
            holder = find_parent(doc, dotted_created)
        except TypeError:
            continue
        key = dotted_created.split(".")[-1]
        if holder is not None and key in holder and len(holder[key]) == 0:
            del holder[key]
    return "removed"


def cmd_unwire(args) -> tuple[int, list[dict]]:
    root = Path(args.project_root).resolve()
    lpath = ledger_path(resolve_output_folder(root, args.output_folder))
    ledger = load_ledger(lpath)
    results, code = [], EXIT_OK
    for rel in list(ledger["files"]):
        rec, path = ledger["files"][rel], root / rel
        if not path.is_file():
            results.append({"file": rel, "status": "gone", "detail": "file no longer exists"})
            del ledger["files"][rel]
            continue
        now = path.read_bytes()
        if sha256(now) == rec.get("post_wire_sha256") and rec.get("pre_wire") is not None:
            if rec.get("created"):
                path.unlink()
                results.append({"file": rel, "status": "deleted",
                                "detail": "created by wire and unchanged since"})
            else:
                atomic_write(path, rec["pre_wire"].encode("utf-8"))
                results.append({"file": rel, "status": "restored",
                                "detail": "unchanged since wire; pre-wire bytes restored"})
            del ledger["files"][rel]
            continue
        try:
            doc = tomlkit.parse(now.decode("utf-8"))
        except (TOMLKitError, UnicodeDecodeError) as err:
            results.append({"file": rel, "status": "error", "detail": f"not valid TOML: {err}"})
            code = EXIT_USAGE
            continue
        for r in reversed(rec["entries"]):
            results.append({"file": rel, "id": r["id"], "status": remove_entry(doc, r),
                            "detail": f"{r['path']} (file edited since wire)"})
        if rec.get("created") and len(doc) == 0:
            path.unlink()
            results.append({"file": rel, "status": "deleted",
                            "detail": "created by wire; held nothing but our entries"})
        else:
            after = doc.as_string().encode("utf-8")
            if after != now:
                atomic_write(path, after)
        del ledger["files"][rel]
    save_ledger(lpath, ledger)
    return code, results


# --------------------------------------------------------------------------- stale

# Files under `_bmad/custom/` that are no skill's customization layer.
NOT_A_HOST = re.compile(r"^(config|rules)(\.user)?\.toml$|\.user\.toml$|-config\.toml$")
# What an l3io entry leaves in a file no ledger records: our identity or a module path.
L3IO_MARK = re.compile(r"""(?:\b(?:id|code)\s*=\s*["']l3io-)|_bmad/l3io-""")


def cmd_stale(args) -> tuple[int, list[dict]]:
    root = Path(args.project_root).resolve()
    entries = load_entries(Path(args.entries) if args.entries else DEFAULT_ENTRIES, True)
    hosts = {custom_rel(e["skill"]) for e in entries}
    ledger = load_ledger(ledger_path(resolve_output_folder(root, args.output_folder)))
    custom = root / "_bmad" / "custom"
    results = []
    for path in sorted(custom.glob("*.toml")) if custom.is_dir() else ():
        rel = path.relative_to(root).as_posix()
        if rel in hosts or NOT_A_HOST.search(path.name):
            continue
        rec = ledger["files"].get(rel)
        if rec is not None:
            ids = ", ".join(r["id"] for r in rec.get("entries", [])) or "none recorded"
            results.append({"file": rel, "status": "recorded",
                            "detail": f"no entry targets {path.stem} now; wired: {ids}. "
                                      "Run unwire, then wire"})
        elif L3IO_MARK.search(path.read_text(encoding="utf-8-sig", errors="replace")):
            results.append({"file": rel, "status": "unrecorded",
                            "detail": f"no entry targets {path.stem} now and no ledger "
                                      "records the file; delete its l3io entries by hand"})
    return EXIT_OK, results


# --------------------------------------------------------------------------- CLI


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(description="Attach l3io entries to, or remove them from, "
                                "a team's _bmad/custom/<skill>.toml files (ADR-0020).")
    sub = p.add_subparsers(dest="cmd", required=True)
    for name in ("wire", "unwire", "stale"):
        s = sub.add_parser(name)
        s.add_argument("--project-root", required=True)
        s.add_argument("--output-folder",
                       help="override core.output_folder (where the ledger lives)")
        s.add_argument("--format", choices=("text", "json"), default="text")
        if name in ("wire", "stale"):
            s.add_argument("--entries", help="entries file (default: assets/wire-in.toml)")
        if name == "wire":
            s.add_argument("--include-test-only", action="store_true",
                           help="also apply entries marked test_only")
    return p


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        code, results = {"wire": cmd_wire, "unwire": cmd_unwire,
                         "stale": cmd_stale}[args.cmd](args)
    except UsageError as err:
        sys.stderr.write(f"error: {err}\n")
        return EXIT_USAGE
    if args.format == "json":
        print(json.dumps({"command": args.cmd, "exit": code, "results": results}, indent=2))
    else:
        if not results:
            print(f"{args.cmd}: nothing to do")
        for r in results:
            label = f"{r['file']} [{r['id']}]" if "id" in r else r["file"]
            print(f"{r['status']:<9} {label}: {r['detail']}")
    return code


if __name__ == "__main__":
    sys.exit(main())
