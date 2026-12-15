"""Tests for the init skill's init.py. Run: python -m unittest discover -s tests -v"""
import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
SCRIPT = REPO / "skills" / "init" / "scripts" / "init.py"
sys.path.insert(0, str(SCRIPT.parent))
import init  # noqa: E402

AGENTS = """# Demo

- Build: `npm run build`
- Test: `npm test`
"""
CONFIG = """project_name: "demo"
default_status: "A fazer"
statuses: ["A fazer", "Em obra", "Entregue"]
check_active_branches: true
"""


def git(root, *args):
    subprocess.run(["git", *args], cwd=str(root), check=True, capture_output=True)


class Base(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name) / "repo"
        self.root.mkdir()

    def tearDown(self):
        self.tmp.cleanup()

    def write(self, rel, text):
        p = self.root / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(text, encoding="utf-8")
        return p

    def ready_repo(self):
        self.write("AGENTS.md", AGENTS)
        self.write("CLAUDE.md", "@AGENTS.md\n")
        self.write("package.json", json.dumps({"scripts": {"build": "echo b", "test": "echo t"}}))
        self.write("backlog/config.yml", CONFIG)

    def failing(self):
        return init.readiness(self.root)["failing"]


class Readiness(Base):
    def test_ready_repo_passes_everything(self):
        self.ready_repo()
        res = init.readiness(self.root)
        self.assertEqual((res["status"], res["failing"]), ("ready", []))

    def test_ready_repo_runs_its_commands(self):
        self.ready_repo()
        self.write("AGENTS.md", f"- Build: none (nothing to build)\n- Test: `\"{sys.executable}\" -c \"print(1)\"`\n")
        res = init.readiness(self.root, run=True)
        self.assertEqual(res["status"], "ready", res["checks"])
        self.assertIn("tests-run", [c["id"] for c in res["checks"]])

    def test_failing_tests_fail_the_run(self):
        self.ready_repo()
        self.write("AGENTS.md", f"- Build: none (nothing)\n- Test: `\"{sys.executable}\" -c \"raise SystemExit(3)\"`\n")
        res = init.readiness(self.root, run=True)
        self.assertIn("tests-run", res["failing"])
        self.assertIn("exited 3", [c for c in res["checks"] if c["id"] == "tests-run"][0]["detail"])

    def test_a_command_that_hangs_fails_with_a_reason(self):
        from unittest import mock
        self.ready_repo()
        self.write("AGENTS.md", f"- Build: none (nothing)\n- Test: `\"{sys.executable}\" -c \"import time; time.sleep(5)\"`\n")
        with mock.patch.object(init, "RUN_TIMEOUT", 1):
            res = init.readiness(self.root, run=True)
        self.assertIn("tests-run", res["failing"])
        self.assertIn("did not finish", [c for c in res["checks"] if c["id"] == "tests-run"][0]["detail"])

    def test_build_none_with_a_quoted_reason_runs_nothing(self):
        self.ready_repo()
        self.write("AGENTS.md", f"- Build: none (pure Python, see `pyproject.toml`)\n- Test: `\"{sys.executable}\" -c \"print(1)\"`\n")
        res = init.readiness(self.root, run=True)
        self.assertNotIn("build-runs", [c["id"] for c in res["checks"]])

    def test_repo_without_instructions(self):
        self.assertEqual(self.failing(), ["agent-file", "build-command", "test-command",
                                          "tool-files-point-to-agent-file", "roadmap"])

    def test_claude_file_must_point_to_agents(self):
        self.ready_repo()
        self.write("CLAUDE.md", "Use pnpm.\n")
        self.assertEqual(self.failing(), ["tool-files-point-to-agent-file"])

    def test_gemini_file_must_point_to_agents_too(self):
        self.ready_repo()
        self.write("GEMINI.md", "Be brief.\n")
        check = {c["id"]: c for c in init.readiness(self.root)["checks"]}["tool-files-point-to-agent-file"]
        self.assertFalse(check["pass"])
        self.assertIn("GEMINI.md", check["detail"])

    def test_roadmap_must_read_other_branches(self):
        self.ready_repo()
        self.write("backlog/config.yml", CONFIG.replace("true", "false"))
        self.assertEqual(self.failing(), ["roadmap"])

    def test_roadmap_needs_the_three_columns(self):
        self.ready_repo()
        self.write("backlog/config.yml", CONFIG.replace('"Em obra", ', ""))
        self.assertEqual(self.failing(), ["roadmap"])

    def test_this_repository_is_ready(self):
        res = init.readiness(REPO)
        self.assertEqual(res["failing"], [], res["checks"])


class Lint(Base):
    def problems(self, *paths):
        return init.lint(self.root, list(paths) or None)

    def test_budget(self):
        self.write("AGENTS.md", "x\n" * 200)
        self.assertEqual(self.problems(), [])
        self.write("AGENTS.md", "x\n" * 201)
        self.assertIn("over the budget of 200", self.problems()[0])

    def test_references_get_more_room(self):
        self.write("skills/a/references/long.md", "x\n" * 300)
        self.assertEqual(self.problems(), [])
        self.write("skills/a/references/long.md", "x\n" * 301)
        self.assertIn("over the budget of 300", self.problems()[0])

    def test_script_that_does_not_exist(self):
        self.write("package.json", json.dumps({"scripts": {"test": "x"}}))
        self.write("AGENTS.md", "Run `npm run lint` before committing.\n")
        self.assertIn("`npm run lint` is not a script", self.problems()[0])

    def test_command_in_a_code_block_counts(self):
        self.write("package.json", json.dumps({"scripts": {"test": "x"}}))
        self.write("AGENTS.md", "```bash\npnpm run deploy\n```\n")
        self.assertEqual(len(self.problems()), 1)

    def test_make_target_that_does_not_exist(self):
        self.write("Makefile", "test:\n\techo ok\n")
        self.write("AGENTS.md", "- Test: `make test`\n- Lint: `make lint`\n")
        self.assertEqual(len(self.problems()), 1)
        self.assertIn("make lint", self.problems()[0])

    def test_make_in_prose_is_not_a_command(self):
        self.write("Makefile", "test:\n\techo ok\n")
        self.write("AGENTS.md", "Do not make changes to the schema. A check you cannot make pass is a gap.\n"
                                "- Test: `make -C sub test`\n")
        self.assertEqual(self.problems(), [])

    def test_examples_and_comments_are_not_commands(self):
        self.write("Makefile", "test:\n\techo ok\n")
        self.write("AGENTS.md", "```mermaid\nflowchart LR\n  a[make sense] --> b\n```\n"
                                "```bash\n# make sure the tests pass\nmake test\nmake lint\n```\n")
        found = self.problems()
        self.assertEqual(len(found), 1)
        self.assertIn("make lint", found[0])

    def test_pnpm_and_yarn_scripts_without_run(self):
        self.write("package.json", json.dumps({"scripts": {"test": "x"}}))
        self.write("AGENTS.md", "- Test: `pnpm test`\n- Lint: `yarn lint`\n- Setup: `pnpm install`\n")
        found = self.problems()
        self.assertEqual(len(found), 1)
        self.assertIn("yarn lint", found[0])

    def test_command_with_no_manifest(self):
        self.write("AGENTS.md", "- Build: `npm run build`\n- Test: `make test`\n")
        found = self.problems()
        self.assertEqual(len(found), 2)
        self.assertTrue(any("package.json" in p for p in found) and any("Makefile" in p for p in found))

    def test_a_subfolder_uses_its_own_package_json(self):
        self.write("packages/web/package.json", json.dumps({"scripts": {"build": "x"}}))
        self.write("packages/web/AGENTS.md", "- Build: `pnpm build`\n")
        self.assertEqual(self.problems(), [])

    def test_words_after_pnpm_in_prose_are_not_scripts(self):
        self.write("package.json", json.dumps({"scripts": {"test": "x"}}))
        self.write("AGENTS.md", "Use `pnpm or yarn`, not npm.\n```bash\necho \"pnpm is fast\"\npnpm pkg get name\n```\n")
        self.assertEqual(self.problems(), [])
        self.write("AGENTS.md", "- Lint: `pnpm lint --fix`\n")
        self.assertIn("pnpm lint", self.problems()[0])

    def test_inline_triple_backticks_open_no_fence(self):
        self.write("AGENTS.md", "```x``` is inline code.\nSee [docs](nope.md).\n")
        self.assertIn("nope.md", self.problems()[0])

    def test_a_skills_example_commands_are_not_this_repos(self):
        self.write("Makefile", "test:\n\techo ok\n")
        self.write("skills/a/SKILL.md", "This project runs its tests with `make check`.\n")
        self.assertEqual(self.problems(), [])

    def test_nested_fences_stay_one_example(self):
        self.write("Makefile", "test:\n\techo ok\n")
        self.write("AGENTS.md", "````markdown\n```bash\nmake lint\n```\nDo not make changes. [x](nope.md)\n````\n"
                                "- Test: `make test`\n")
        self.assertEqual(self.problems(), [])

    def test_link_syntax_inside_code_is_not_a_link(self):
        self.write("AGENTS.md", "Write links as `[label](path/to/file.md)`.\n")
        self.assertEqual(self.problems(), [])

    def test_ignored_folders_are_not_linted(self):
        git(self.root, "init", "-q")
        self.write(".gitignore", "scratch/\n")
        self.write("scratch/SKILL.md", "x\n" * 250)
        self.assertEqual(self.problems(), [])

    def test_broken_path(self):
        self.write("src/app.py", "")
        self.write("AGENTS.md", "Entry point: `src/app.py`. Config: `src/config.py`. See [docs](docs/guide.md).\n")
        found = self.problems()
        self.assertEqual(len(found), 2)
        self.assertTrue(any("src/config.py" in p for p in found))
        self.assertTrue(any("docs/guide.md" in p for p in found))

    def test_path_in_a_code_block_does_not_count(self):
        self.write("AGENTS.md", "```\ncat src/missing.py\n```\n")
        self.assertEqual(self.problems(), [])

    def test_skill_text_names_files_of_other_projects(self):
        self.write("skills/a/SKILL.md", "Read `db/schema.rb` in the project. See [x](references/x.md).\n")
        self.write("skills/a/references/x.md", "ok\n")
        self.assertEqual(self.problems(), [])

    def test_only_instruction_files(self):
        self.write("docs/long.md", "x\n" * 900)
        self.assertEqual(self.problems(), [])

    def test_this_repository_passes(self):
        self.assertEqual(init.lint(REPO), [])


class Register(Base):
    def test_records_the_main_folder_under_the_plans_key(self):
        from unittest import mock
        git(self.root, "init", "-q")
        self.write("a.txt", "a\n")
        git(self.root, "add", "-A")
        git(self.root, "-c", "user.name=t", "-c", "user.email=t@t", "commit", "-q", "-m", "a")
        tree = Path(self.tmp.name) / "tree"
        git(self.root, "worktree", "add", "-q", str(tree))
        calls, real_run = [], subprocess.run

        def fake_run(cmd, **kw):
            if cmd[0] != "t3":
                return real_run(cmd, **kw)  # git runs for real, so the main folder is really looked up
            calls.append(cmd)
            return subprocess.CompletedProcess(cmd, 0, "", "")
        with mock.patch.object(init, "t3_cli", return_value="t3"), mock.patch.object(init.subprocess, "run", fake_run):
            res = init.register(tree)
        self.assertEqual(res["status"], "registered")
        self.assertEqual(calls[0][:4], ["t3", "workflow", "store", "set"])
        self.assertTrue(calls[0][4].startswith(init.STORE_PREFIX + "repo-"))
        self.assertEqual(json.loads(calls[0][5]), {"path": self.root.resolve().as_posix()})

    def test_without_t3_it_says_so(self):
        from unittest import mock
        with mock.patch.object(init, "t3_cli", return_value=None):
            self.assertEqual(init.register(self.root)["status"], "skipped")


class Hook(Base):
    def setUp(self):
        super().setUp()
        self.home = Path(self.tmp.name) / "home"
        self.env = {**os.environ, "STATE_OF_THE_ART_HOME": str(self.home)}
        git(self.root, "init", "-q")
        self.write("AGENTS.md", "x\n" * 250)  # already too long before the agent started
        git(self.root, "add", ".")
        git(self.root, "-c", "user.name=t", "-c", "user.email=t@example.com", "commit", "-q", "-m", "x")

    def hook(self, agy=False, session="s1", cwd=None):
        payload = {"cwd": str(cwd or self.root)}
        if agy:
            payload["conversationId"] = "c1"
        else:
            payload["session_id"] = session
        p = subprocess.run([sys.executable, str(SCRIPT), "hook"], input=json.dumps(payload),
                           capture_output=True, text=True, env=self.env)
        return json.loads(p.stdout) if p.stdout.strip() else None

    def test_unchanged_file_does_not_hold(self):
        self.assertIsNone(self.hook())

    def test_changed_file_over_budget_holds_then_lets_go(self):
        self.write("rules/new.md", "x\n" * 210)
        outs = [self.hook() for _ in range(init.MAX_HOOK_BLOCKS + 1)]
        for o in outs[:-1]:
            self.assertEqual(o["decision"], "block")
            self.assertIn("rules/new.md", o["reason"])
        self.assertEqual(set(outs[-1]), {"systemMessage"})

    def test_stopping_in_a_subfolder_still_holds(self):
        self.write("packages/api/x.py", "")
        self.write("AGENTS.md", "x\n" * 260)
        self.assertEqual(self.hook(cwd=self.root / "packages" / "api")["decision"], "block")

    def test_file_name_with_accents(self):
        self.write("rules/revisão.md", "x\n" * 210)
        self.assertIn("revisão.md", self.hook()["reason"])

    def test_reverting_the_file_resets_the_count(self):
        self.write("rules/new.md", "x\n" * 210)
        for _ in range(init.MAX_HOOK_BLOCKS):
            self.hook()
        (self.root / "rules" / "new.md").unlink()
        self.assertIsNone(self.hook())
        self.write("rules/other.md", "x\n" * 210)
        self.assertEqual(self.hook()["decision"], "block")

    def test_antigravity_warns_on_the_last_hold_then_lets_go(self):
        self.write("rules/new.md", "x\n" * 210)
        outs = [self.hook(agy=True) for _ in range(init.MAX_HOOK_BLOCKS + 1)]
        self.assertEqual([o["decision"] for o in outs[:-1]], ["continue"] * init.MAX_HOOK_BLOCKS)
        self.assertIn("last attempt", outs[-2]["reason"])
        self.assertIsNone(outs[-1])

    def test_each_session_has_its_own_count(self):
        self.write("rules/new.md", "x\n" * 210)
        for _ in range(init.MAX_HOOK_BLOCKS):
            self.hook(session="first")
        self.assertEqual(self.hook(session="second")["decision"], "block")

    def test_fixed_file_resets(self):
        self.write("rules/new.md", "x\n" * 210)
        self.hook()
        self.write("rules/new.md", "short\n")
        self.assertIsNone(self.hook())
        self.assertFalse((self.home / "lint").exists() and any((self.home / "lint").iterdir()))

    def test_outside_git_does_nothing(self):
        plain = Path(self.tmp.name) / "plain"
        plain.mkdir()
        (plain / "AGENTS.md").write_text("x\n" * 300, encoding="utf-8")
        self.assertIsNone(init.hook_decision({"cwd": str(plain)}, False))


if __name__ == "__main__":
    unittest.main()
