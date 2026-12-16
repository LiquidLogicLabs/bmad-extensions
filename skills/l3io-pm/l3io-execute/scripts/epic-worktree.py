#!/usr/bin/env -S uv run --quiet --script
# /// script
# requires-python = ">=3.11"
# dependencies = []
# ///
"""epic-worktree.py -- make one epic's git worktree, seeded so v7 runs inside it.

    epic-worktree.py add --project-root P --worktree W --branch B --base BASE

Creates the worktree `W` on a new branch `B` made from `BASE`, then copies into it every file
of the main checkout's `_bmad/`, `.claude/skills/` and `.agents/skills/` that git IGNORES,
and nothing else. A worktree is a checkout of a commit, so it holds only what is committed;
a project that ignores `_bmad/` (or only its personal `*.user.toml` files) would get a
worktree with no `_bmad/` of its own, and BMad v7 resolves `{project-root}` in such a
worktree to the MAIN checkout's (`config_utils.find_project_root`, via `commondir`): its
builds would then read and write the main checkout's `{output_folder}`, not the epic's
branch. With the copy, the nearest `_bmad/` above the worktree is its own, so
`resolve_config.py`, `render_skill.py` and `tickets.py` all resolve inside it (measured on a
v7.2.1 fixture; ADR-0022's 2026-12-16 amendment).

Ignored files stay ignored in the worktree -- the ignore rules are the committed
`.gitignore`s and the shared `info/exclude` -- so the copy is untracked, never committed,
and `bmad-build-auto`'s clean-tree check still passes. Tracked files are never overwritten:
they come from `BASE`. `_bmad/render/` is skipped: it is v7's render cache, keyed per
checkout, and is rebuilt on demand. `git worktree remove W` removes the copy with the
worktree, because git counts no ignored file against a clean worktree.

Prints {"worktree", "branch", "base", "seeded"} (`seeded`: how many files were copied).
Exit 0; 1 when the seeded worktree is not clean (it is removed again and the paths named);
2 on usage, including a worktree path that already exists or a branch git refuses.
"""
from __future__ import annotations

import argparse
import json
import os
import shutil
import subprocess
import sys

sys.dont_write_bytecode = True

SEED_ROOTS = ("_bmad", os.path.join(".claude", "skills"), os.path.join(".agents", "skills"))
SKIP = (os.path.join("_bmad", "render") + os.sep,)


def die(msg: str, code: int = 2) -> None:
    sys.stderr.write(f"epic-worktree.py: {msg}\n")
    sys.exit(code)


def git(root: str, *argv) -> subprocess.CompletedProcess:
    return subprocess.run(["git", "-C", root, *argv], capture_output=True, text=True,
                          check=False)


def ignored_files(root: str) -> list:
    """Every ignored, untracked file under the seed roots of `root`, relative to it."""
    roots = [r for r in SEED_ROOTS if os.path.isdir(os.path.join(root, r))]
    if not roots:
        return []
    r = git(root, "ls-files", "-z", "--others", "--ignored", "--exclude-standard", "--",
            *roots)
    if r.returncode:
        die(f"git ls-files in {root} failed: {r.stderr.strip()}")
    return sorted(p for p in r.stdout.split("\0") if p and not p.startswith(SKIP))


def seed(root: str, worktree: str) -> int:
    n = 0
    for rel in ignored_files(root):
        src, dst = os.path.join(root, rel), os.path.join(worktree, rel)
        if os.path.lexists(dst):
            continue                                  # never replace what the branch holds
        os.makedirs(os.path.dirname(dst), exist_ok=True)
        if os.path.islink(src):
            os.symlink(os.readlink(src), dst)
        elif os.path.isfile(src):
            shutil.copy2(src, dst)
        else:
            continue
        n += 1
    return n


def cmd_add(a) -> int:
    root = os.path.realpath(a.project_root)
    worktree = os.path.abspath(a.worktree)
    if os.path.lexists(worktree):
        die(f"{worktree} already exists; a worktree there may be another session's")
    r = git(root, "worktree", "add", "-b", a.branch, worktree, a.base)
    if r.returncode:
        die(f"git worktree add -b {a.branch} {worktree} {a.base} failed: "
            f"{(r.stderr or r.stdout).strip()}")
    n = seed(root, worktree)
    dirty = git(worktree, "status", "--porcelain", "--untracked-files=all").stdout
    if dirty.strip():
        # Ours, made a moment ago from BASE and holding nothing but the copy: undo it whole.
        git(root, "worktree", "remove", "--force", worktree)
        git(root, "branch", "-D", a.branch)
        die("the seeded worktree is not clean, so bmad-build-auto would refuse it; these "
            "copied files are not ignored on " + a.base + ":\n" + dirty.rstrip(), 1)
    sys.stdout.write(json.dumps({"worktree": worktree, "branch": a.branch, "base": a.base,
                                 "seeded": n}) + "\n")
    return 0


def main() -> int:
    ap = argparse.ArgumentParser(description="make one epic's seeded git worktree")
    sub = ap.add_subparsers(dest="cmd", required=True)
    add = sub.add_parser("add", help="create the worktree and seed it")
    add.add_argument("--project-root", required=True, help="the main checkout")
    add.add_argument("--worktree", required=True, help="the new worktree's path")
    add.add_argument("--branch", required=True, help="the new branch, l3io/<slug>")
    add.add_argument("--base", required=True, help="the branch or commit to start from")
    a = ap.parse_args()
    return cmd_add(a)


if __name__ == "__main__":
    sys.exit(main())
