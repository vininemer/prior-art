"""Tests for install.py: the rules part, against a throwaway home folder."""
import importlib.util
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("install", ROOT / "install.py")
install = importlib.util.module_from_spec(spec)
spec.loader.exec_module(install)

RULES = sorted((ROOT / "rules").glob("*.md"))
MINE = "# My own rules\n\nKeep answers short.\n"


class Rules(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.home = Path(self.tmp.name)
        (self.home / ".claude").mkdir()
        (self.home / ".codex").mkdir()
        self.agents = self.home / ".codex" / "AGENTS.md"
        self.claude = self.home / ".claude" / "rules" / install.NAME

    def tearDown(self):
        self.tmp.cleanup()

    def snapshot(self):
        return {p.relative_to(self.home).as_posix(): p.read_text(encoding="utf-8")
                for p in self.home.rglob("*") if p.is_file()}

    def test_repo_has_the_always_on_rules(self):
        names = {p.stem for p in RULES}
        self.assertTrue({"ask-questions", "context7", "research-routing", "clear-plans"} <= names)
        for p in RULES:
            self.assertTrue(p.read_text(encoding="utf-8").startswith("---\ntrigger: always_on\n"), p.name)

    def test_install_writes_claude_copies_and_one_codex_block(self):
        install.apply_rules(self.home, RULES)
        self.assertEqual(sorted(p.name for p in self.claude.glob("*.md")), [p.name for p in RULES])
        text = self.agents.read_text(encoding="utf-8")
        self.assertEqual(text.count(install.BEGIN), 1)
        self.assertEqual(text.count(install.END), 1)
        self.assertNotIn("trigger: always_on", text)  # front matter is for Antigravity only
        self.assertIn("# Asking the user", text)

    def test_second_run_changes_nothing(self):
        install.apply_rules(self.home, RULES)
        before = self.snapshot()
        self.assertEqual(install.apply_rules(self.home, RULES), [])
        self.assertEqual(self.snapshot(), before)

    def test_text_outside_the_block_is_kept(self):
        self.agents.write_text(MINE, encoding="utf-8")
        install.apply_rules(self.home, RULES)
        self.assertTrue(self.agents.read_text(encoding="utf-8").startswith(MINE))
        install.apply_rules(self.home, RULES, undo=True)
        self.assertEqual(self.agents.read_text(encoding="utf-8"), MINE)

    def test_text_after_the_block_survives_an_update(self):
        install.apply_rules(self.home, RULES[:1])
        self.agents.write_text(self.agents.read_text(encoding="utf-8") + "\n" + MINE, encoding="utf-8")
        install.apply_rules(self.home, RULES)
        text = self.agents.read_text(encoding="utf-8")
        self.assertEqual(text.count(install.BEGIN), 1)
        self.assertTrue(text.endswith(MINE))

    def test_a_removed_rule_disappears_on_the_next_run(self):
        install.apply_rules(self.home, RULES)
        install.apply_rules(self.home, RULES[1:])
        self.assertFalse((self.claude / RULES[0].name).exists())
        self.assertNotIn(RULES[0].read_text(encoding="utf-8").split("\n# ")[1][:20],
                         self.agents.read_text(encoding="utf-8"))

    def test_undo_removes_only_what_it_added(self):
        (self.home / ".claude" / "rules").mkdir(parents=True)
        (self.home / ".claude" / "rules" / "mine.md").write_text(MINE, encoding="utf-8")
        before = self.snapshot()
        install.apply_rules(self.home, RULES)
        install.apply_rules(self.home, RULES, undo=True)
        self.assertEqual(self.snapshot(), before)

    def test_dry_run_changes_nothing_but_reports(self):
        log = install.apply_rules(self.home, RULES, dry=True)
        self.assertTrue(log)
        self.assertEqual(self.snapshot(), {})

    def test_agents_not_installed_are_skipped(self):
        for d in (".claude", ".codex"):
            (self.home / d).rmdir()
        self.assertEqual(install.apply_rules(self.home, RULES), [])
        self.assertEqual(self.snapshot(), {})


class Roles(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        base = Path(self.tmp.name)
        self.sample = base / "sample.md"
        self.sample.write_text("workers: claudeAgent/some-model\n", encoding="utf-8")
        self.dest = base / "config" / install.NAME / "roles.md"

    def tearDown(self):
        self.tmp.cleanup()

    def test_copies_the_sample_when_there_is_none(self):
        install.apply_roles(self.dest, self.sample)
        self.assertEqual(self.dest.read_text(encoding="utf-8"), self.sample.read_text(encoding="utf-8"))

    def test_never_overwrites_the_users_file(self):
        self.dest.parent.mkdir(parents=True)
        self.dest.write_text("workers: codex/mine\n", encoding="utf-8")
        self.assertEqual(install.apply_roles(self.dest, self.sample), [])
        self.assertEqual(self.dest.read_text(encoding="utf-8"), "workers: codex/mine\n")

    def test_undo_keeps_an_edited_file(self):
        install.apply_roles(self.dest, self.sample)
        self.dest.write_text("workers: codex/mine\n", encoding="utf-8")
        install.apply_roles(self.dest, self.sample, undo=True)
        self.assertTrue(self.dest.exists())

    def test_undo_removes_the_untouched_sample(self):
        install.apply_roles(self.dest, self.sample)
        install.apply_roles(self.dest, self.sample, undo=True)
        self.assertFalse(self.dest.exists())


if __name__ == "__main__":
    unittest.main()
