#!/usr/bin/env python3
# /// script
# requires-python = ">=3.11"
# dependencies = ["tomlkit>=0.13"]
# ///
"""
Tests for wire-in.py. Run with:
  uv run tests/l3io-doctor/test-wire-in.py

Every case builds a project in a temp dir and drives the real script through subprocess,
so the exit code and the bytes on disk are the ones `/l3io-doctor wire` produces. The team
files are written as raw text, never through tomlkit, so a byte comparison measures what
the script did rather than what a serializer would have done. Each fixture first asserts
that what it planted is really there, so a case cannot pass over a fixture that silently
held nothing.
"""
import json
import shutil
import subprocess
import sys
import tempfile
import tomllib
import unittest
from pathlib import Path

_REPO = Path(__file__).resolve().parents[2]
_SCRIPT = _REPO / "skills" / "l3io-util" / "l3io-doctor" / "scripts" / "wire-in.py"
_ASSET = _REPO / "skills" / "l3io-util" / "l3io-doctor" / "assets" / "wire-in.toml"

# A team file with comments, a trailing comment, keys in no particular order, a hand-added
# lens, and a scalar hook sitting between two tables.
TEAM_REVIEW = """\
# Team overrides for bmad-review. Hand-edited; keep the comments.
[workflow]
reader_type = "engineers"   # not the default
# guidance before facts, on purpose
review_guidance = ["Prefer small diffs."]

[[workflow.lenses]]
# our in-house lens
instruction = "Check the licence headers."
code = "licence-headers"
name = "Licence headers"
"""

ENTRIES = """\
[[entry]]
id = "lens"
skill = "bmad-review"
kind = "keyed"
path = "workflow.lenses"
[entry.value]
code = "l3io-test-lens"
name = "l3io test lens"
instruction = "Look."

[[entry]]
id = "fact"
skill = "bmad-review"
kind = "list"
path = "workflow.persistent_facts"
value = "file:{project-root}/docs/l3io-facts.md"

[[entry]]
id = "hook"
skill = "bmad-build"
kind = "scalar"
path = "workflow.on_complete"
value = "Run the l3io capture."
"""

REQUIRING = """
[[entry]]
id = "needs-pm"
skill = "bmad-build"
kind = "list"
path = "workflow.activation_steps_prepend"
requires = "l3io-pm"
value = "Run the l3io-pm build-open."
"""


class Base(unittest.TestCase):
    def setUp(self):
        self.root = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.root, True)
        (self.root / "_bmad" / "custom").mkdir(parents=True)
        self.out = self.root / "_bmad-output"
        self.entries = self.root / "entries.toml"
        self.entries.write_text(ENTRIES, encoding="utf-8")

    def team(self, skill, text):
        path = self.root / "_bmad" / "custom" / f"{skill}.toml"
        path.write_bytes(text.encode("utf-8"))
        self.assertEqual(path.read_bytes(), text.encode("utf-8"))
        return path

    def run_cli(self, cmd, *extra, entries=True):
        argv = [sys.executable, str(_SCRIPT), cmd, "--project-root", str(self.root),
                "--output-folder", str(self.out)]
        if cmd == "wire" and entries:
            argv += ["--entries", str(self.entries)]
        p = subprocess.run(argv + list(extra), capture_output=True, text=True)
        return p.returncode, p.stdout, p.stderr

    @property
    def ledger(self):
        return self.out / "l3io" / "wire-in.json"

    def snapshot(self):
        custom = self.root / "_bmad" / "custom"
        return {p.name: p.read_bytes() for p in sorted(custom.iterdir())}


class TestWireIn(Base):
    def test_wire_in_is_idempotent(self):
        review = self.team("bmad-review", TEAM_REVIEW)
        code, out, err = self.run_cli("wire")
        self.assertEqual(code, 0, out + err)
        first, ledger = self.snapshot(), self.ledger.read_bytes()
        self.assertIn("l3io-test-lens", review.read_text())
        self.assertIn("Run the l3io capture.", (review.parent / "bmad-build.toml").read_text())

        code, out, err = self.run_cli("wire")
        self.assertEqual(code, 0, out + err)
        self.assertEqual(self.snapshot(), first)
        self.assertEqual(self.ledger.read_bytes(), ledger)
        self.assertEqual(review.read_text().count("l3io-test-lens"), 1)
        self.assertNotIn("applied", out)

    def test_unwire_restores_bytes(self):
        self.team("bmad-review", TEAM_REVIEW)
        build = self.team("bmad-build", '# build overrides\n[workflow]\non_complete = ""\n')
        before = self.snapshot()
        code, out, err = self.run_cli("wire")
        self.assertEqual(code, 0, out + err)
        self.assertNotEqual(self.snapshot(), before, "wire changed nothing to undo")
        self.assertIn('on_complete = "Run the l3io capture."', build.read_text())

        code, out, err = self.run_cli("unwire")
        self.assertEqual(code, 0, out + err)
        self.assertEqual(self.snapshot(), before)
        self.assertFalse(self.ledger.exists())

    def test_wire_in_refuses_nonempty_string_hook(self):
        build = self.team("bmad-build", '[workflow]\non_complete = "Run the team script."\n')
        before = build.read_bytes()
        code, out, err = self.run_cli("wire")
        self.assertEqual(code, 3, out + err)
        line = next(x for x in out.splitlines() if x.startswith("refused"))
        for needle in ("_bmad/custom/bmad-build.toml", "workflow.on_complete",
                       "Run the team script.", "Run the l3io capture."):
            self.assertIn(needle, line)
        self.assertEqual(build.read_bytes(), before)
        ledger = json.loads(self.ledger.read_text())
        self.assertNotIn("_bmad/custom/bmad-build.toml", ledger["files"])
        # The refusal is per entry: the others still landed.
        self.assertIn("l3io-test-lens",
                      (build.parent / "bmad-review.toml").read_text())

    def test_wire_in_preserves_team_comments(self):
        review = self.team("bmad-review", TEAM_REVIEW)
        code, out, err = self.run_cli("wire")
        self.assertEqual(code, 0, out + err)
        text = review.read_text()
        for line in TEAM_REVIEW.splitlines():
            self.assertIn(line, text)
        self.assertTrue(text.startswith(TEAM_REVIEW.split("\n[[workflow.lenses]]")[0]))
        lenses = tomllib.loads(text)["workflow"]["lenses"]
        self.assertEqual([x["code"] for x in lenses], ["licence-headers", "l3io-test-lens"])

    def test_unwire_never_removes_a_team_entry(self):
        review = self.team("bmad-review", TEAM_REVIEW)
        code, out, err = self.run_cli("wire")
        self.assertEqual(code, 0, out + err)
        # A team edit after wire: the saved bytes are now stale, so unwire must go entry
        # by entry and keep both the hand-added lens and the new one.
        text = review.read_text() + (
            '\n[[workflow.lenses]]\ncode = "team-later"\ninstruction = "Added after wire."\n')
        review.write_text(text)
        self.assertEqual(len(tomllib.loads(review.read_text())["workflow"]["lenses"]), 3)

        code, out, err = self.run_cli("unwire")
        self.assertEqual(code, 0, out + err)
        data = tomllib.loads(review.read_text())
        self.assertEqual([x["code"] for x in data["workflow"]["lenses"]],
                         ["licence-headers", "team-later"])
        self.assertNotIn("persistent_facts", data["workflow"])
        self.assertIn("# our in-house lens", review.read_text())

    def test_keyed_entry_yields_to_team_entry_with_same_code(self):
        team = TEAM_REVIEW + (
            '\n[[workflow.lenses]]\ncode = "l3io-test-lens"\ninstruction = "Team version."\n')
        review = self.team("bmad-review", team)
        code, out, err = self.run_cli("wire")
        self.assertEqual(code, 0, out + err)
        lenses = tomllib.loads(review.read_text())["workflow"]["lenses"]
        ours = [x for x in lenses if x["code"] == "l3io-test-lens"]
        self.assertEqual(ours, [{"code": "l3io-test-lens", "instruction": "Team version."}])
        self.assertIn("yielded", out)
        recorded = json.loads(self.ledger.read_text())["files"]["_bmad/custom/bmad-review.toml"]
        self.assertNotIn("lens", [r["id"] for r in recorded["entries"]])

        code, out, err = self.run_cli("unwire")
        self.assertEqual(code, 0, out + err)
        self.assertEqual(review.read_bytes(), team.encode("utf-8"))


class TestUpgrade(Base):
    """A release that rewords a hook. Found by R3 at v7.2.1: re-running wire after an upgrade
    refused l3io's own earlier `on_complete` as a team value, and appended a reworded list
    value beside the old one, so the host ran both."""

    def upgrade(self, old, new):
        self.entries.write_text(ENTRIES.replace(old, new), encoding="utf-8")

    def test_a_reworded_scalar_hook_replaces_our_earlier_value(self):
        self.run_cli("wire")
        self.upgrade("Run the l3io capture.", "Run the l3io capture, v2.")
        code, out, err = self.run_cli("wire")
        self.assertEqual(code, 0, out + err)
        self.assertIn("updated", out)
        build = self.root / "_bmad" / "custom" / "bmad-build.toml"
        self.assertEqual(tomllib.loads(build.read_text())["workflow"]["on_complete"],
                         "Run the l3io capture, v2.")

    def test_a_reworded_list_value_replaces_ours_rather_than_adding_a_second(self):
        self.run_cli("wire")
        self.upgrade("docs/l3io-facts.md", "docs/l3io-facts-v2.md")
        code, out, err = self.run_cli("wire")
        self.assertEqual(code, 0, out + err)
        review = self.root / "_bmad" / "custom" / "bmad-review.toml"
        facts = tomllib.loads(review.read_text())["workflow"]["persistent_facts"]
        self.assertEqual(facts, ["file:{project-root}/docs/l3io-facts-v2.md"])

    def test_a_reworded_keyed_entry_replaces_ours(self):
        self.run_cli("wire")
        self.upgrade('instruction = "Look."', 'instruction = "Look harder."')
        code, out, err = self.run_cli("wire")
        self.assertEqual(code, 0, out + err)
        review = self.root / "_bmad" / "custom" / "bmad-review.toml"
        lenses = tomllib.loads(review.read_text())["workflow"]["lenses"]
        self.assertEqual([x["instruction"] for x in lenses], ["Look harder."])

    def test_unwire_after_an_upgrade_restores_the_bytes_before_the_first_wire(self):
        self.team("bmad-review", TEAM_REVIEW)
        before = self.snapshot()
        self.run_cli("wire")
        self.upgrade("Run the l3io capture.", "Run the l3io capture, v2.")
        self.upgrade("docs/l3io-facts.md", "docs/l3io-facts-v2.md")
        self.run_cli("wire")
        code, out, err = self.run_cli("unwire")
        self.assertEqual(code, 0, out + err)
        self.assertEqual(self.snapshot(), before)

    def test_a_team_edit_of_our_scalar_is_still_refused(self):
        self.run_cli("wire")
        build = self.root / "_bmad" / "custom" / "bmad-build.toml"
        build.write_text('[workflow]\non_complete = "The team rewrote it."\n', encoding="utf-8")
        self.upgrade("Run the l3io capture.", "Run the l3io capture, v2.")
        code, out, err = self.run_cli("wire")
        self.assertEqual(code, 3, out + err)
        self.assertIn("The team rewrote it.", build.read_text())


class TestWireInEdges(Base):
    def test_created_file_is_deleted_by_unwire(self):
        review = self.root / "_bmad" / "custom" / "bmad-review.toml"
        self.assertFalse(review.exists())
        code, out, err = self.run_cli("wire")
        self.assertEqual(code, 0, out + err)
        self.assertTrue(review.exists())
        code, out, err = self.run_cli("unwire")
        self.assertEqual(code, 0, out + err)
        self.assertFalse(review.exists())
        self.assertFalse((review.parent / "bmad-build.toml").exists())

    def test_created_file_with_team_additions_survives_unwire(self):
        code, out, err = self.run_cli("wire")
        self.assertEqual(code, 0, out + err)
        build = self.root / "_bmad" / "custom" / "bmad-build.toml"
        build.write_text(build.read_text() + 'review = "thorough"\n')
        code, out, err = self.run_cli("unwire")
        self.assertEqual(code, 0, out + err)
        self.assertEqual(tomllib.loads(build.read_text()), {"workflow": {"review": "thorough"}})

    def test_parse_error_writes_nothing(self):
        self.team("bmad-build", "[workflow\n")
        code, out, err = self.run_cli("wire")
        self.assertEqual(code, 2, out + err)
        self.assertIn("bmad-build.toml", err)
        self.assertFalse((self.root / "_bmad" / "custom" / "bmad-review.toml").exists())
        self.assertFalse(self.ledger.exists())

    def test_keyed_identity_must_carry_our_prefix(self):
        self.entries.write_text(ENTRIES.replace('"l3io-test-lens"', '"adversarial"'))
        code, out, err = self.run_cli("wire")
        self.assertEqual(code, 2, out + err)
        self.assertIn("l3io-", err)

    def test_shipped_entries_are_test_only_or_require_a_module(self):
        shipped = tomllib.loads(_ASSET.read_text())["entry"]
        self.assertTrue(all(e.get("test_only") or e.get("requires") for e in shipped))
        code, out, err = self.run_cli("wire", entries=False)
        self.assertEqual(code, 0, out + err)
        self.assertEqual(self.snapshot(), {}, "no module is installed, so nothing is wired")
        code, out, err = self.run_cli("wire", "--include-test-only", entries=False)
        self.assertEqual(code, 0, out + err)
        self.assertIn("l3io-wire-in-self-test",
                      (self.root / "_bmad" / "custom" / "bmad-review.toml").read_text())

    def test_requires_absent_module_skips(self):
        """An entry that calls a module's declared script is skipped, with nothing written,
        while that module's script is not installed; installed, it applies."""
        self.entries.write_text(ENTRIES + REQUIRING)
        code, out, err = self.run_cli("wire", "--format", "json")
        self.assertEqual(code, 0, out + err)
        status = {r["id"]: r["status"] for r in json.loads(out)["results"]}
        self.assertEqual(status["needs-pm"], "skipped", out)
        self.assertEqual(status["hook"], "applied", out)
        build = (self.root / "_bmad" / "custom" / "bmad-build.toml").read_text()
        self.assertNotIn("l3io-pm build-open", build)
        main = self.root / "_bmad" / "l3io-pm" / "scripts" / "pm_status" / "__main__.py"
        main.parent.mkdir(parents=True)
        main.write_text("")
        code, out, err = self.run_cli("wire", "--format", "json")
        self.assertEqual(code, 0, out + err)
        status = {r["id"]: r["status"] for r in json.loads(out)["results"]}
        self.assertEqual(status["needs-pm"], "applied", out)
        self.assertIn("l3io-pm build-open",
                      (self.root / "_bmad" / "custom" / "bmad-build.toml").read_text())

    def test_requires_names_a_known_module(self):
        self.entries.write_text(ENTRIES + REQUIRING.replace('"l3io-pm"', '"l3io-nope"'))
        code, out, err = self.run_cli("wire")
        self.assertEqual(code, 2, out + err)
        self.assertIn("l3io-nope", err)

    def test_output_folder_expands_project_root(self):
        scripts = self.root / "_bmad" / "scripts"
        scripts.mkdir()
        (scripts / "resolve_config.py").write_text(
            "import json\nprint(json.dumps("
            "{'core.output_folder': '{project-root}/custom-out'}))\n")
        argv = [sys.executable, str(_SCRIPT), "wire", "--project-root", str(self.root),
                "--entries", str(self.entries)]
        p = subprocess.run(argv, capture_output=True, text=True)
        self.assertEqual(p.returncode, 0, p.stdout + p.stderr)
        self.assertTrue((self.root / "custom-out" / "l3io" / "wire-in.json").is_file())
        self.assertFalse(any("{project-root}" in str(x) for x in self.root.rglob("*")))


class TestTeamRules(Base):
    """v7.2.1's `_bmad/custom/rules.toml` merges BEFORE a skill's own `<skill>.toml`
    (config_utils.load_customization_for_roots, :1450-1495), so a value wire writes there
    would silently beat a team rule for the same key. Wire reads the rules first and reports."""

    def rules(self, text):
        path = self.root / "_bmad" / "custom" / "rules.toml"
        path.write_bytes(text.encode("utf-8"))
        self.assertEqual(path.read_bytes(), text.encode("utf-8"))
        return path

    def test_a_rule_setting_the_hook_refuses_and_writes_nothing_for_it(self):
        rules = self.rules('[[rules]]\nid = "team-close"\nmatch = ["bmad-build*"]\n'
                           '[rules.workflow]\non_complete = "Run the team close."\n')
        before = rules.read_bytes()
        code, out, err = self.run_cli("wire")
        self.assertEqual(code, 3, out + err)
        line = next(x for x in out.splitlines() if x.startswith("refused"))
        for needle in ("_bmad/custom/bmad-build.toml", "workflow.on_complete", "rules.toml",
                       "'team-close'", "Run the team close.", "Run the l3io capture."):
            self.assertIn(needle, line)
        self.assertFalse((self.root / "_bmad" / "custom" / "bmad-build.toml").exists())
        self.assertEqual(rules.read_bytes(), before, "wire never edits the team's rules")
        self.assertIn("l3io-test-lens",
                      (self.root / "_bmad" / "custom" / "bmad-review.toml").read_text())

    def test_a_rule_matching_another_skill_is_ignored(self):
        self.rules('[[rules]]\nmatch = "bmad-agent-*"\n[rules.workflow]\non_complete = "x"\n')
        code, out, err = self.run_cli("wire")
        self.assertEqual(code, 0, out + err)
        self.assertIn("Run the l3io capture.",
                      (self.root / "_bmad" / "custom" / "bmad-build.toml").read_text())

    def test_a_rule_with_no_match_applies_to_every_skill(self):
        self.rules('[[rules]]\n[rules.workflow]\non_complete = "Everyone closes this way."\n')
        code, out, _ = self.run_cli("wire")
        self.assertEqual(code, 3, out)
        self.assertIn("Everyone closes this way.", out)

    def test_a_rule_holding_our_value_is_present_not_duplicated(self):
        self.rules('[[rules]]\nmatch = "bmad-review"\n[rules.workflow]\n'
                   'persistent_facts = ["file:{project-root}/docs/l3io-facts.md"]\n'
                   '[[rules.workflow.lenses]]\ncode = "l3io-test-lens"\ninstruction = "Team copy."\n'
                   '[[rules]]\nmatch = "bmad-build"\n[rules.workflow]\n'
                   'on_complete = "Run the l3io capture."\n')
        code, out, err = self.run_cli("wire")
        self.assertEqual(code, 0, out + err)
        statuses = {line.split()[1]: line.split()[0] for line in out.splitlines()}
        self.assertEqual(statuses, {"_bmad/custom/bmad-review.toml": "present",
                                    "_bmad/custom/bmad-build.toml": "present"}, out)
        self.assertIn("yielded", out)
        self.assertEqual(self.snapshot().keys(), {"rules.toml"}, "nothing to write")

    def test_a_team_value_in_the_skill_file_already_beats_the_rule(self):
        self.rules('[[rules]]\nmatch = "bmad-build"\n[rules.workflow]\non_complete = "Rule."\n')
        build = self.team("bmad-build", '[workflow]\non_complete = ""\n')
        code, out, err = self.run_cli("wire")
        self.assertEqual(code, 0, out + err)
        self.assertIn('on_complete = "Run the l3io capture."', build.read_text())

    def test_a_rule_added_after_wire_is_reported(self):
        code, out, err = self.run_cli("wire")
        self.assertEqual(code, 0, out + err)
        self.rules('[[rules]]\nmatch = "bmad-build"\n[rules.workflow]\non_complete = "Later."\n')
        code, out, _ = self.run_cli("wire")
        self.assertEqual(code, 3, out)
        line = next(x for x in out.splitlines() if x.startswith("refused"))
        self.assertIn("earlier wire, overrides", line)

    def test_an_invalid_rules_file_writes_nothing(self):
        self.rules("[[rules]\n")
        code, out, err = self.run_cli("wire")
        self.assertEqual(code, 2, out + err)
        self.assertIn("rules.toml", err)
        self.assertEqual(self.snapshot().keys(), {"rules.toml"})
        self.assertFalse(self.ledger.exists())


class TestStaleHosts(Base):
    """BMad v7.2.1 retires `bmad-architecture` (method's retired.toml), so the entries a
    pre-v7.2.1 wire wrote into `_bmad/custom/bmad-architecture.toml` are read by no skill.
    `stale` names such a file; when the ledger records it, unwire then wire clears it."""

    OLD_HOST = ENTRIES.replace('skill = "bmad-review"\nkind = "keyed"',
                               'skill = "bmad-architecture"\nkind = "keyed"', 1)

    def stale(self, *extra):
        argv = [sys.executable, str(_SCRIPT), "stale", "--project-root", str(self.root),
                "--output-folder", str(self.out), "--format", "json", *extra]
        p = subprocess.run(argv, capture_output=True, text=True)
        self.assertEqual(p.returncode, 0, p.stdout + p.stderr)
        return {r["file"]: r for r in json.loads(p.stdout)["results"]}

    def test_a_retired_host_wired_earlier_is_recorded_and_unwire_wire_clears_it(self):
        self.assertIn("bmad-architecture", self.OLD_HOST)
        self.entries.write_text(self.OLD_HOST, encoding="utf-8")
        code, out, err = self.run_cli("wire")
        self.assertEqual(code, 0, out + err)
        arch = self.root / "_bmad" / "custom" / "bmad-architecture.toml"
        self.assertIn("l3io-test-lens", arch.read_text())
        self.entries.write_text(ENTRIES, encoding="utf-8")         # the release moved it
        found = self.stale("--entries", str(self.entries))
        self.assertEqual(list(found), ["_bmad/custom/bmad-architecture.toml"])
        rec = found["_bmad/custom/bmad-architecture.toml"]
        self.assertEqual(rec["status"], "recorded")
        self.assertIn("lens", rec["detail"])
        self.assertIn("unwire, then wire", rec["detail"])
        for cmd in ("unwire", "wire"):
            code, out, err = self.run_cli(cmd)
            self.assertEqual(code, 0, out + err)
        self.assertFalse(arch.exists(), "unwire deletes the file wire created")
        self.assertEqual(self.stale("--entries", str(self.entries)), {})
        self.assertIn("l3io-test-lens",
                      (self.root / "_bmad" / "custom" / "bmad-review.toml").read_text())

    def test_unrecorded_file_holding_our_entries_is_reported(self):
        self.team("bmad-architecture", '[[workflow.finalize_reviewers]]\n'
                  'code = "l3io-arch-design-review"\n')
        found = self.stale("--entries", str(self.entries))
        self.assertEqual(found["_bmad/custom/bmad-architecture.toml"]["status"], "unrecorded")

    def test_config_rules_user_and_team_only_files_are_not_stale(self):
        self.team("config", '[modules.l3io-pm]\nlane_count = 2\n')
        self.team("rules", '[[rules]]\nid = "l3io-x"\n[rules.workflow]\nx = "_bmad/l3io-pm/"\n')
        self.team("bmad-agent-dev", '[agent]\nicon = "x"\n')
        self.team("bmad-build.user", 'code = "l3io-mine"\n')
        self.assertEqual(self.stale("--entries", str(self.entries)), {})

    def test_the_shipped_entries_no_longer_target_bmad_architecture(self):
        self.team("bmad-architecture", '[workflow]\nexternal_sources = '
                  '["_bmad/l3io-arch/scripts/standards/standards-core.md"]\n')
        self.assertEqual(self.stale()["_bmad/custom/bmad-architecture.toml"]["status"],
                         "unrecorded")


if __name__ == "__main__":
    unittest.main()
