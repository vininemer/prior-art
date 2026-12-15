"""Tests for install.py: the rules part, against a throwaway home folder."""
import importlib.util
import json
import os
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

    def test_points_roles_at_the_users_t3_instances(self):
        sample = ("# claudeAgent/x stays in comments\n"
                  "workers: claudeAgent/m effort=high\n"
                  "reviewers: codex/g reasoningEffort=xhigh, antigravity/n thought_level=xhigh\n")
        instances = {"claudeAgent": ["claudeAgent_2"], "codex": ["codex"]}
        fitted = install.fit_roles(sample, instances)
        self.assertIn("# claudeAgent/x stays in comments", fitted)
        self.assertIn("workers: claudeAgent_2/m effort=high", fitted)
        # codex is on as it is; antigravity is not in T3 at all, so it is left for orchestrate to report
        self.assertIn("reviewers: codex/g reasoningEffort=xhigh, antigravity/n thought_level=xhigh", fitted)

    def test_without_t3_the_sample_is_copied_as_it_is(self):
        self.assertEqual(install.t3_instances(Path(self.tmp.name)), {})
        install.apply_roles(self.dest, self.sample, instances={})
        self.assertEqual(self.dest.read_text(encoding="utf-8"), self.sample.read_text(encoding="utf-8"))

    def test_reads_the_instances_that_are_on(self):
        settings = Path(self.tmp.name) / ".t3" / "userdata" / "settings.json"
        settings.parent.mkdir(parents=True)
        settings.write_text(
            '{"providerInstances": {"claudeAgent": {"driver": "claudeAgent", "enabled": false},'
            ' "claudeAgent_2": {"driver": "claudeAgent", "enabled": true}, "codex": {"driver": "codex"}}}',
            encoding="utf-8")
        self.assertEqual(install.t3_instances(Path(self.tmp.name)),
                         {"claudeAgent": ["claudeAgent_2"], "codex": ["codex"]})

    def test_undo_removes_the_fitted_copy(self):
        instances = {"claudeAgent": ["claudeAgent_2"]}
        install.apply_roles(self.dest, self.sample, instances=instances)
        self.assertIn("claudeAgent_2/", self.dest.read_text(encoding="utf-8"))
        install.apply_roles(self.dest, self.sample, undo=True, instances=instances)
        self.assertFalse(self.dest.exists())


class Learned(unittest.TestCase):
    """The installer publishes learned skills and, on undo, takes back only learn's own files."""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        base = Path(self.tmp.name)
        self.old_home = os.environ.get("STATE_OF_THE_ART_HOME")
        os.environ["STATE_OF_THE_ART_HOME"] = str(base / "state")
        learn = install._learn()
        src = learn.skills_dir() / "git-learned"
        src.mkdir(parents=True)
        (src / "SKILL.md").write_text("---\nname: git-learned\ndescription: x\n---\n", encoding="utf-8")
        (src / ".sidecar.json").write_text(json.dumps({"created_by": learn.OWNER}), encoding="utf-8")
        self.dest = base / "skills"
        self.dest.mkdir()
        theirs = self.dest / "their-skill"
        theirs.mkdir()
        (theirs / "SKILL.md").write_text("---\nname: their-skill\n---\n", encoding="utf-8")

    def tearDown(self):
        if self.old_home is None:
            os.environ.pop("STATE_OF_THE_ART_HOME", None)
        else:
            os.environ["STATE_OF_THE_ART_HOME"] = self.old_home
        self.tmp.cleanup()

    def test_publish_then_undo_takes_back_only_learns_files(self):
        install.apply_learned(dests=[self.dest])
        self.assertTrue((self.dest / "git-learned" / "SKILL.md").exists())
        (self.dest / "git-learned" / "notes.md").write_text("mine\n", encoding="utf-8")
        install.apply_learned(undo=True, dests=[self.dest])
        self.assertFalse((self.dest / "git-learned" / "SKILL.md").exists())
        self.assertTrue((self.dest / "git-learned" / "notes.md").exists())  # a person's file stays
        self.assertTrue((self.dest / "their-skill" / "SKILL.md").exists())

    def test_dry_run_changes_nothing(self):
        log = install.apply_learned(dry=True, dests=[self.dest])
        self.assertTrue(log)
        self.assertFalse((self.dest / "git-learned").exists())


class AntigravityInsideT3(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.home = Path(self.tmp.name)
        self.src = self.home / ".gemini" / "config" / "plugins" / install.NAME
        (self.src / "skills" / "review").mkdir(parents=True)
        (self.src / "skills" / "review" / "SKILL.md").write_text("review\n", encoding="utf-8")
        (self.src / "__pycache__").mkdir()
        (self.src / "__pycache__" / "x.pyc").write_bytes(b"\0")
        self.cfg = self.home / ".t3" / "userdata" / "providers" / "antigravity" / "abc" / "config"
        (self.cfg / "plugins" / "someone-elses").mkdir(parents=True)
        self.dest = self.cfg / "plugins" / install.NAME

    def tearDown(self):
        self.tmp.cleanup()

    def test_copies_the_plugin_then_stays_quiet_then_undo_removes_only_ours(self):
        self.assertEqual(install.apply_t3_antigravity(self.home, dry=True), [f"copy {self.dest}"])
        self.assertFalse(self.dest.exists())
        install.apply_t3_antigravity(self.home)
        self.assertEqual((self.dest / "skills" / "review" / "SKILL.md").read_text(encoding="utf-8"), "review\n")
        self.assertFalse((self.dest / "__pycache__").exists())
        self.assertEqual(install.apply_t3_antigravity(self.home), [])
        (self.src / "skills" / "review" / "SKILL.md").write_text("review v2\n", encoding="utf-8")
        self.assertEqual(install.apply_t3_antigravity(self.home), [f"update {self.dest}"])
        install.apply_t3_antigravity(self.home, undo=True)
        self.assertFalse(self.dest.exists())
        self.assertTrue((self.cfg / "plugins" / "someone-elses").is_dir())

    def test_without_t3_nothing_happens(self):
        self.assertEqual(install.apply_t3_antigravity(Path(self.tmp.name) / "nobody"), [])


class Tools(unittest.TestCase):
    """Backlog.md and Engram are installed when missing; Engram is set up only for agents that exist."""

    def commands(self, on_path, engram_file=False):
        from unittest import mock
        with tempfile.TemporaryDirectory() as tmp, \
                mock.patch.object(install.shutil, "which", lambda name: f"/bin/{name}" if name in on_path else None), \
                mock.patch.dict(os.environ, {"GOBIN": tmp}):
            if engram_file:
                install.engram_bin().write_text("", encoding="utf-8")
            return install.tool_commands()

    def test_installs_both_then_sets_engram_up_for_each_agent(self):
        cmds, notes = self.commands({"npm", "go", "claude", "codex", "agy"})
        self.assertEqual(cmds[0], ["npm", "i", "-g", "backlog.md"])
        self.assertEqual(cmds[1], ["go", "install", install.ENGRAM])
        self.assertEqual([c[1:] for c in cmds[2:]], [["setup", "claude-code"], ["setup", "codex"],
                                                     ["setup", "antigravity-cli"]])
        self.assertEqual(notes, [])

    def test_agents_that_are_missing_get_no_setup(self):
        cmds, _ = self.commands({"npm", "go", "codex"})
        self.assertEqual([c[1:] for c in cmds if "setup" in c], [["setup", "codex"]])

    def test_without_node_or_go_it_says_what_is_missing(self):
        cmds, notes = self.commands({"claude"})
        self.assertEqual(cmds, [])
        self.assertEqual(len(notes), 2)

    def test_engram_off_the_path_is_found_in_gos_bin_folder(self):
        cmds, _ = self.commands({"backlog", "claude"}, engram_file=True)
        self.assertEqual(len(cmds), 1)
        self.assertEqual(cmds[0][1:], ["setup", "claude-code"])

    def test_a_missing_program_is_an_error_not_a_crash(self):
        self.assertFalse(install.run(["no-such-program-for-state-of-the-art", "setup"]))

    def test_dry_run_runs_no_tool(self):
        import contextlib
        import io
        from unittest import mock

        def refuse(cmd):
            raise AssertionError(f"--dry-run ran {cmd}")
        out = io.StringIO()
        with tempfile.TemporaryDirectory() as tmp, \
                mock.patch.object(install, "run", refuse), \
                mock.patch.object(install.Path, "home", lambda: Path(tmp)), \
                mock.patch.object(install.shutil, "which", lambda name: f"/bin/{name}" if name in {"npm", "go", "claude"} else None), \
                mock.patch.dict(os.environ, {"GOBIN": tmp, "STATE_OF_THE_ART_HOME": tmp}), \
                contextlib.redirect_stdout(out):
            install.main(["--dry-run"])
        self.assertIn("would run: npm i -g backlog.md", out.getvalue())

    def test_a_setup_that_hangs_is_an_error_not_a_crash(self):
        import subprocess
        from unittest import mock

        def hang(*a, **kw):
            assert kw.get("stdin") is subprocess.DEVNULL  # a question gets "no", never a hidden wait
            raise subprocess.TimeoutExpired(a[0], kw.get("timeout"))
        with mock.patch.object(install.subprocess, "run", hang):
            self.assertFalse(install.run(["engram", "setup", "claude-code"]))

    def test_no_cloud_command(self):
        cmds, _ = self.commands({"npm", "go", "claude", "codex", "agy"})
        self.assertFalse(any("cloud" in part for c in cmds for part in c))


class Workflows(unittest.TestCase):
    def setUp(self):
        from unittest import mock
        self.tmp = tempfile.TemporaryDirectory()
        self.home = Path(self.tmp.name)
        env = mock.patch.dict(os.environ)
        env.start()
        self.addCleanup(env.stop)
        os.environ.pop("T3CODE_WORKFLOWS", None)

    def tearDown(self):
        self.tmp.cleanup()

    def test_copies_into_t3_then_stays_quiet_then_undo_removes(self):
        (self.home / ".t3").mkdir()
        dest = self.home / ".t3" / "workflows" / "sota-after-merge.ts"
        self.assertEqual(install.apply_workflows(self.home, dry=True), [f"create {dest}"])
        self.assertFalse(dest.exists())
        install.apply_workflows(self.home)
        self.assertEqual(dest.read_text(encoding="utf-8"),
                         (ROOT / "workflows" / "sota-after-merge.ts").read_text(encoding="utf-8"))
        self.assertEqual(install.apply_workflows(self.home), [])
        install.apply_workflows(self.home, undo=True)
        self.assertFalse(dest.exists())

    def test_without_t3_nothing_happens(self):
        self.assertEqual(install.apply_workflows(self.home), [])

    def test_the_workflow_parses(self):
        import shutil
        import subprocess
        node = shutil.which("node")
        if not node:
            self.skipTest("node is not installed")
        p = subprocess.run([node, "--check", str(ROOT / "workflows" / "sota-after-merge.ts")], capture_output=True, text=True)
        self.assertEqual(p.returncode, 0, p.stderr)


if __name__ == "__main__":
    unittest.main()
