#!/usr/bin/env -S uv run --quiet --script
# /// script
# requires-python = ">=3.11"
# dependencies = []
# ///
"""
Tests for l3io-execute's epic-worktree.py (ADR-0022's 2026-12-16 amendment). Run with:
uv run tests/l3io-execute/test-epic-worktree.py

A worktree of a project that ignores `_bmad/` has no `_bmad/` of its own, and BMad v7.2.1
then resolves `{project-root}` to the main checkout's (`config_utils.find_project_root`
follows `commondir`), so a build there would write the main checkout's `{output_folder}`.
`epic-worktree.py add` copies the main checkout's ignored `_bmad/` files into the new
worktree. These tests pin what that copy is: only ignored files, never a tracked one, never
v7's render cache, still ignored in the worktree (so `bmad-build-auto`'s clean-tree check
passes), and gone with a plain `git worktree remove`.
"""
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

_REPO = Path(__file__).resolve().parents[2]
SCRIPT = _REPO / "skills" / "l3io-pm" / "l3io-execute" / "scripts" / "epic-worktree.py"

ENV = {**os.environ, "GIT_AUTHOR_NAME": "t", "GIT_AUTHOR_EMAIL": "t@example.invalid",
       "GIT_COMMITTER_NAME": "t", "GIT_COMMITTER_EMAIL": "t@example.invalid"}
ENV.pop("GIT_DIR", None)


class Seeded(unittest.TestCase):

    # The .gitignore a project commits: "all" ignores _bmad/ whole; "user" commits _bmad/
    # and ignores only what v7's setup ignores (`*.user.toml`, the render cache).
    ignore = "all"

    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp(prefix="test-epic-worktree-")).resolve()
        self.addCleanup(shutil.rmtree, self.tmp, True)
        self.root = self.tmp / "proj"
        self.wt = self.tmp / "proj-l3io-epic-a"
        self.write("_bmad-output/epic-a/epic-a.md", "---\ntype: epic\n---\n")
        self.write("_bmad/scripts/render_skill.py", "# v7's renderer\n")
        self.write("_bmad/method/scripts/tickets.py", "# tickets.py\n")
        self.write("_bmad/config.toml", "[core]\noutput_folder = \"_bmad-output\"\n")
        self.write("_bmad/custom/config.user.toml", "[core]\nactive_initiative = \"epic-a\"\n")
        self.write("_bmad/render/bmad-build-auto/abc/step-01.md", "rendered for the main\n")
        self.write(".claude/skills/bmad-build-auto/SKILL.md", "---\nname: x\n---\n")
        if self.ignore == "all":
            self.write(".gitignore", "/_bmad/\n")
        else:
            self.write("_bmad/custom/.gitignore", "*.user.toml\n")
            self.write("_bmad/render/.gitignore", "*\n!.gitignore\n")
        self.git("init", "-q", "-b", "main")
        self.git("add", "-A")
        self.git("commit", "-q", "-m", "fixture")

    def write(self, rel, text):
        p = self.root / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(text, encoding="utf-8")
        return p

    def git(self, *argv, cwd=None, check=True):
        r = subprocess.run(["git", "-C", str(cwd or self.root), *argv], capture_output=True,
                           text=True, env=ENV)
        if check:
            self.assertEqual(r.returncode, 0, f"git {argv}: {r.stderr}")
        return r

    def add(self, branch="l3io/epic-a", expect=0):
        r = subprocess.run([sys.executable, str(SCRIPT), "add", "--project-root",
                            str(self.root), "--worktree", str(self.wt), "--branch", branch,
                            "--base", "main"], capture_output=True, text=True, env=ENV)
        self.assertEqual(r.returncode, expect, f"stdout: {r.stdout}\nstderr: {r.stderr}")
        return json.loads(r.stdout) if expect == 0 else r


class TestIgnoredBmad(Seeded):

    def test_the_copy_gives_the_worktree_its_own_bmad(self):
        out = self.add()
        self.assertEqual(out["branch"], "l3io/epic-a")
        for rel in ("_bmad/scripts/render_skill.py", "_bmad/method/scripts/tickets.py",
                    "_bmad/config.toml", "_bmad/custom/config.user.toml"):
            self.assertEqual((self.wt / rel).read_text(encoding="utf-8"),
                             (self.root / rel).read_text(encoding="utf-8"), rel)
        self.assertEqual(out["seeded"], 4)

    def test_the_render_cache_is_not_copied(self):
        """Rendered steps carry the main checkout's absolute paths; render_skill.py rebuilds
        the cache in the worktree."""
        self.add()
        self.assertFalse((self.wt / "_bmad" / "render").exists())

    def test_the_seeded_worktree_is_clean(self):
        self.add()
        r = self.git("status", "--porcelain", "--untracked-files=all", cwd=self.wt)
        self.assertEqual(r.stdout, "")
        self.assertEqual(self.git("branch", "--show-current", cwd=self.wt).stdout.strip(),
                         "l3io/epic-a")

    def test_worktree_remove_takes_the_copy_with_it(self):
        self.add()
        self.git("worktree", "remove", str(self.wt))        # never --force: it is clean
        self.assertFalse(self.wt.exists())

    def test_an_existing_path_is_refused_and_left_alone(self):
        self.wt.mkdir()
        (self.wt / "keep").write_text("someone's\n", encoding="utf-8")
        r = self.add(expect=2)
        self.assertIn("already exists", r.stderr)
        self.assertEqual((self.wt / "keep").read_text(encoding="utf-8"), "someone's\n")
        self.assertEqual(self.git("branch", "--list", "l3io/epic-a").stdout, "")

    def test_a_branch_git_refuses_is_a_usage_error(self):
        self.git("branch", "l3io/epic-a")
        r = self.add(expect=2)
        self.assertIn("git worktree add", r.stderr)
        self.assertFalse(self.wt.exists())


class TestCommittedBmad(Seeded):
    """v7's own layout: `_bmad/` committed, personal `*.user.toml` and the render cache
    ignored. Only the personal files are copied, and no tracked file is touched."""

    ignore = "user"

    def test_only_ignored_files_are_copied(self):
        out = self.add()
        self.assertEqual(out["seeded"], 1)
        self.assertEqual((self.wt / "_bmad/custom/config.user.toml").read_text(encoding="utf-8"),
                         "[core]\nactive_initiative = \"epic-a\"\n")
        self.assertEqual(self.git("status", "--porcelain", "--untracked-files=all",
                                  cwd=self.wt).stdout, "")

    def test_a_tracked_file_comes_from_the_base_not_the_main_checkout(self):
        self.write("_bmad/config.toml", "# edited in the main checkout, not committed\n")
        self.add()
        self.assertEqual((self.wt / "_bmad/config.toml").read_text(encoding="utf-8"),
                         "[core]\noutput_folder = \"_bmad-output\"\n")


class TestCopyThatWouldDirty(Seeded):
    """A file ignored in the main checkout's working tree but not on the base branch would
    be an untracked change in the worktree: the worktree is undone and the paths named."""

    def test_unclean_seed_is_undone(self):
        self.write(".gitignore", "/_bmad/\n/extra/\n")          # uncommitted widening
        self.git("rm", "-q", "--cached", ".gitignore")
        self.git("commit", "-q", "-m", "stop committing the .gitignore")
        r = self.add(expect=1)
        self.assertIn("not clean", r.stderr)
        self.assertFalse(self.wt.exists())
        self.assertEqual(self.git("branch", "--list", "l3io/epic-a").stdout, "")


if __name__ == "__main__":
    unittest.main(verbosity=2)
