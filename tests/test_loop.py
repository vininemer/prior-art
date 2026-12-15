"""Tests for loop.py. Run: python -m unittest discover -s tests -v"""
import datetime as dt
import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "skills" / "loop" / "scripts" / "loop.py"
sys.path.insert(0, str(SCRIPT.parent))
sys.path.insert(0, str(ROOT / "skills" / "research" / "scripts"))
import loop  # noqa: E402
import pa  # noqa: E402

AUTHOR = "claudeAgent/claude-opus-5-5"
OTHER = "codex/gpt-6.3-astra"
PASS_CMD = f'"{sys.executable}" -c "import sys; sys.exit(0)"'
FAIL_CMD = f'"{sys.executable}" -c "import sys; print(\'boom\'); sys.exit(3)"'


def git(cwd, *args):
    subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=", "-c", "commit.gpgsign=false", *args],
                   cwd=str(cwd), check=True, capture_output=True)


class Base(unittest.TestCase):
    """A throwaway project and a throwaway STATE_OF_THE_ART_HOME."""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        base = Path(self.tmp.name)
        self.home = base / "home"
        self.project = base / "proj"
        self.project.mkdir()
        self.env = {**os.environ, "STATE_OF_THE_ART_HOME": str(self.home)}
        self.env.pop("PRIOR_ART_HOME", None)
        self.patch = mock.patch.dict(os.environ, {"STATE_OF_THE_ART_HOME": str(self.home)})
        self.patch.start()
        # The test runner may itself run inside an agent session: no session id leaks in.
        for name in loop.SESSION_ENV:
            self.env.pop(name, None)
            os.environ.pop(name, None)

    def tearDown(self):
        self.patch.stop()
        self.tmp.cleanup()

    def git_project(self):
        git(self.project, "init", "-q")
        (self.project / ".gitignore").write_text("*.log\n", encoding="utf-8")
        (self.project / "app.py").write_text("x = 1\n", encoding="utf-8")
        git(self.project, "add", "-A")
        git(self.project, "commit", "-q", "-m", "init")

    def run_loop(self, *args, cwd=None, env=None):
        p = subprocess.run([sys.executable, str(SCRIPT), *args], cwd=str(cwd or self.project), env=env or self.env,
                           capture_output=True, text=True, encoding="utf-8")
        out = json.loads(p.stdout) if p.stdout.strip().startswith("{") else p.stdout
        return p.returncode, out, p.stderr

    def hook(self, agy=False, session=None, cwd=None, **extra):
        if agy:  # Antigravity payload: camelCase common fields
            payload = {"cwd": str(cwd or self.project), "conversationId": session or "c1", "hookEventName": "Stop",
                       "continuationActive": False, "terminationReason": "NO_TOOL_CALL"}
        else:
            payload = {"cwd": str(cwd or self.project), "hook_event_name": "Stop", "stop_hook_active": False}
            if session:
                payload["session_id"] = session
        payload.update(extra)
        p = subprocess.run([sys.executable, str(SCRIPT), "hook"], input=json.dumps(payload), env=self.env,
                           capture_output=True, text=True)
        return p.returncode, p.stdout

    def rev(self):
        """The revision label `status` prints: what a reviewer or CI run is handed."""
        return self.run_loop("status")[1]["revision"]

    def edit(self, text="x = 2\n"):
        (self.project / "app.py").write_text(text, encoding="utf-8")

    def review(self, verdict="Ready", reviewers=OTHER, revision=None):
        return self.run_loop("review", "--verdict", verdict, "--author", AUTHOR, "--reviewers", reviewers,
                             "--revision", revision or self.rev())

    def state(self):
        root = loop.loops_root(self.project)
        dirs = [d for d in root.iterdir() if d.is_dir()]
        return json.loads((dirs[0] / "loop.json").read_text(encoding="utf-8"))

    def active(self):
        return (loop.loops_root(self.project) / ".active").exists()


class ProjectKey(Base):
    def test_same_key_as_research(self):
        self.assertEqual(loop.project_key(self.project), pa._default_root(self.project).name)

    def test_state_lives_outside_the_project(self):
        root = loop.loops_root(self.project)
        self.assertEqual(root.parent, self.home / "loops")
        self.run_loop("start", "add a flag", "--check", PASS_CMD)
        self.assertEqual(sorted(p.name for p in self.project.iterdir()), [])


class Revision(Base):
    def test_git_revision_tracks_changes(self):
        self.git_project()
        r0 = loop.revision(self.project)
        self.assertEqual(r0, loop.revision(self.project))
        self.assertFalse(r0["dirty"])
        self.edit()
        r1 = loop.revision(self.project)
        self.assertNotEqual(r0["id"], r1["id"])
        self.assertIn("+changes-", r1["head"])
        (self.project / "new.py").write_text("y = 1\n", encoding="utf-8")
        r2 = loop.revision(self.project)
        self.assertNotEqual(r1["id"], r2["id"])
        (self.project / "new.py").write_text("y = 2\n", encoding="utf-8")
        self.assertNotEqual(r2["id"], loop.revision(self.project)["id"])

    def test_ignored_files_do_not_count(self):
        self.git_project()
        r0 = loop.revision(self.project)
        (self.project / "out.log").write_text("noise", encoding="utf-8")
        self.assertEqual(r0["id"], loop.revision(self.project)["id"])

    def test_check_caches_do_not_count_without_gitignore(self):
        self.git_project()
        (self.project / ".gitignore").unlink()
        git(self.project, "commit", "-q", "-am", "no ignore")
        r0 = loop.revision(self.project)
        cache = self.project / "__pycache__"
        cache.mkdir()
        (cache / "app.cpython-313.pyc").write_bytes(b"\x00")
        (self.project / ".pytest_cache").mkdir()
        (self.project / ".pytest_cache" / "v").write_text("x", encoding="utf-8")
        self.assertEqual(r0["id"], loop.revision(self.project)["id"])

    def test_passing_python_check_keeps_the_revision(self):
        self.git_project()
        (self.project / ".gitignore").unlink()
        (self.project / "test_app.py").write_text(
            "import unittest\nimport app\n\n\nclass T(unittest.TestCase):\n    def test_x(self):\n        self.assertTrue(app.x)\n",
            encoding="utf-8")
        git(self.project, "add", "-A")
        git(self.project, "commit", "-q", "-m", "tests")
        self.run_loop("start", "a", "--check", f'"{sys.executable}" -m unittest')
        self.edit()
        code, out, _ = self.run_loop("check", "--run")
        self.assertEqual(code, 0, out)
        self.assertNotIn("changed_files", out["recorded"])

    def test_lesson_note_does_not_change_revision(self):
        self.git_project()
        r0 = loop.revision(self.project)
        note = self.project / "docs" / "learnings" / "cache-key.md"
        note.parent.mkdir(parents=True)
        note.write_text("# Cache key\n", encoding="utf-8")
        self.assertEqual(r0["id"], loop.revision(self.project)["id"])
        git(self.project, "add", "-A")
        git(self.project, "commit", "-q", "-m", "lesson")
        self.assertEqual(r0["id"], loop.revision(self.project)["id"])

    def test_subdirectory_sees_whole_repository(self):
        self.git_project()
        sub = self.project / "pkg"
        sub.mkdir()
        (sub / "m.py").write_text("z = 1\n", encoding="utf-8")
        r0 = loop.revision(sub)
        self.edit()  # a change outside the subdirectory
        self.assertNotEqual(r0["id"], loop.revision(sub)["id"])

    def test_without_git(self):
        (self.project / "a.txt").write_text("a", encoding="utf-8")
        r0 = loop.revision(self.project)
        self.assertEqual(r0["vcs"], "none")
        (self.project / "a.txt").write_text("ab", encoding="utf-8")
        self.assertNotEqual(r0["id"], loop.revision(self.project)["id"])


class Verdicts(Base):
    def test_not_ready_does_not_count(self):
        self.git_project()
        self.run_loop("start", "a", "--check", PASS_CMD)
        self.edit()
        self.run_loop("check", "--run")
        code, out, _ = self.review(verdict="Not ready")
        self.assertEqual(code, 0, out)
        self.assertFalse(out["gate"]["pass"])
        self.assertIn("Not ready", out["gate"]["missing"][0])
        code, out, _ = self.review(verdict="Ready with fixes")
        self.assertTrue(out["gate"]["pass"], out)
        self.assertEqual(out["recorded"]["verdict"], "ready-with-fixes")


class ModelFamily(unittest.TestCase):
    def test_families(self):
        self.assertEqual(loop.model_family("claudeAgent_2/claude-opus-5-5"), "anthropic")
        self.assertEqual(loop.model_family("codex/gpt-6.3-astra"), "openai")
        self.assertEqual(loop.model_family("antigravity/gemini-4-neon"), "google")
        self.assertEqual(loop.model_family("codex/o4-mini"), "openai")
        self.assertEqual(loop.model_family("someagent/mystery-7b"), "unknown")

    def test_family_table_matches_review_and_orchestrate(self):
        import importlib.util
        root = Path(__file__).resolve().parent.parent / "skills"
        tables = []
        for name, path in (("review", root / "review" / "scripts" / "review.py"),
                           ("roles", root / "orchestrate" / "scripts" / "roles.py")):
            spec = importlib.util.spec_from_file_location(f"{name}_for_family", path)
            mod = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(mod)
            tables.append(mod.FAMILIES)
        self.assertEqual(loop.FAMILIES, tables[0])
        self.assertEqual(loop.FAMILIES, tables[1])


class Commands(Base):
    def test_start_needs_a_check(self):
        code, _, err = self.run_loop("start", "add a flag")
        self.assertNotEqual(code, 0)
        self.assertIn("--check", err)
        code, out, _ = self.run_loop("start", "add a flag", "--no-check", "docs only")
        self.assertEqual(code, 0, out)

    def test_one_active_loop_per_project(self):
        self.assertEqual(self.run_loop("start", "a", "--check", PASS_CMD)[0], 0)
        code, _, err = self.run_loop("start", "b", "--check", PASS_CMD)
        self.assertNotEqual(code, 0)
        self.assertIn("already active", err)
        self.assertEqual(self.run_loop("start", "b", "--check", PASS_CMD, "--force")[0], 0)

    def test_same_family_review_is_refused(self):
        self.run_loop("start", "a", "--check", PASS_CMD)
        code, _, err = self.review(reviewers="claudeAgent/claude-sonnet-5-5")
        self.assertNotEqual(code, 0)
        self.assertIn("another model family", err)
        self.assertEqual(self.review()[0], 0)

    def test_blocked_review_does_not_count(self):
        self.git_project()
        self.run_loop("start", "a", "--check", PASS_CMD)
        self.edit()
        self.run_loop("review", "--verdict", "blocked", "--note", "no reviewer from another family",
                      "--revision", self.rev())
        code, out, _ = self.run_loop("check", "--run")
        self.assertEqual(code, 0, out)
        self.assertFalse(out["gate"]["pass"])
        self.assertIn("BLOCKED", out["gate"]["missing"][0])

    def test_check_run_records_exit_code_and_log(self):
        self.run_loop("start", "a", "--check", FAIL_CMD)
        code, out, _ = self.run_loop("check", "--run")
        self.assertEqual(code, 1)
        self.assertFalse(out["recorded"]["passed"])
        self.assertEqual(out["recorded"]["exit_code"], 3)
        self.assertIn("boom", out["output_tail"])

    def test_reported_check_needs_evidence(self):
        self.run_loop("start", "a", "--check", PASS_CMD)
        self.assertNotEqual(self.run_loop("check", "--result", "pass", "--revision", self.rev())[0], 0)
        code, out, _ = self.run_loop("check", "--result", "pass", "--evidence", "https://ci.example/run/1",
                                     "--revision", self.rev())
        self.assertEqual(code, 0, out)
        self.assertEqual(out["recorded"]["source"], "reported")

    def test_gate_needs_review_and_check_on_the_same_revision(self):
        self.git_project()
        self.run_loop("start", "a", "--check", PASS_CMD)
        self.edit()
        self.review()
        self.edit("x = 3\n")  # a review fix lands after the review
        code, out, _ = self.run_loop("check", "--run")
        self.assertFalse(out["gate"]["pass"])
        self.assertIn("older revision", " ".join(out["gate"]["missing"]))
        code, out, _ = self.review()
        self.assertTrue(out["gate"]["pass"], out)

    def test_finish_refuses_until_done_then_incomplete_lists_gaps(self):
        self.git_project()
        self.run_loop("start", "a", "--check", PASS_CMD)
        self.edit()
        code, out, _ = self.run_loop("finish")
        self.assertEqual(code, 1)
        self.assertEqual(len(out["missing"]), 2)
        self.assertTrue(self.active())
        code, out, _ = self.run_loop("finish", "--incomplete")
        self.assertEqual(code, 0)
        self.assertEqual(out["status"], "incomplete")
        self.assertEqual(len(out["missing"]), 2)
        self.assertFalse(self.active())

    def test_finish_complete_with_pending_lesson(self):
        self.git_project()
        self.run_loop("start", "a", "--check", PASS_CMD, "--mode", "pr")
        self.edit()
        self.review()
        self.run_loop("check", "--run")
        self.run_loop("lesson", "--pending", "the cache key ignores the locale")
        code, out, _ = self.run_loop("finish", "--pr", "https://example.invalid/pr/1")
        self.assertEqual(code, 0, out)
        self.assertEqual(out["status"], "complete")
        self.assertEqual(out["lesson"]["status"], "pending")
        self.assertIn("lesson_note", out)
        self.assertEqual(out["pr"], "https://example.invalid/pr/1")
        self.assertFalse(self.active())

    def test_no_check_project_ends_unverified_never_complete(self):
        self.git_project()
        self.run_loop("start", "a", "--no-check", "a docs-only repository")
        self.edit()
        code, out, _ = self.review()
        self.assertTrue(out["gate"]["pass"], out)  # the agent may stop...
        self.assertFalse(out["gate"]["verified"])  # ...but nothing ran the code
        self.assertIn("unverified", out["gate"]["unverified"])
        code, out, _ = self.run_loop("status")
        self.assertFalse(out["done"])
        code, out, _ = self.run_loop("finish")
        self.assertEqual(code, 0, out)
        self.assertEqual(out["status"], "unverified")
        self.assertEqual(out["check"], "none: a docs-only repository")
        self.assertFalse(self.active())

    def test_cycle_budget_warns(self):
        self.run_loop("start", "a", "--check", PASS_CMD, "--max-cycles", "2")
        self.assertNotIn("warning", self.run_loop("cycle", "second")[1])
        self.assertIn("warning", self.run_loop("cycle", "third")[1])


class Hook(Base):
    def started_with_work(self, mode="cycle"):
        self.git_project()
        self.run_loop("start", "add a flag", "--check", PASS_CMD, "--mode", mode)
        self.edit()

    def test_silent_without_loop(self):
        self.assertEqual(self.hook(), (0, ""))
        self.assertEqual(loop.hook_decision({"cwd": str(self.project)}, False), None)

    def test_antigravity_always_gets_json(self):
        code, out = self.hook(agy=True)
        self.assertEqual((code, json.loads(out)), (0, {}))

    def test_silent_before_anything_changed(self):
        self.git_project()
        self.run_loop("start", "add a flag", "--check", PASS_CMD)
        self.assertEqual(self.hook(), (0, ""))

    def test_blocks_three_times_then_declares_incomplete(self):
        self.started_with_work()
        outs = [json.loads(self.hook()[1]) for _ in range(loop.MAX_HOOK_BLOCKS + 1)]
        for o in outs[:-1]:
            self.assertEqual(o["decision"], "block")
            self.assertIn("review", o["reason"])
            self.assertIn("check", o["reason"])
        self.assertEqual(set(outs[-1]), {"systemMessage"})  # Codex rejects unknown Stop output fields
        self.assertIn("INCOMPLETE", outs[-1]["systemMessage"])
        self.assertFalse(self.active())
        self.assertEqual(self.state()["status"], "incomplete")
        self.assertEqual(self.hook(), (0, ""))  # and quiet afterwards

    def test_antigravity_never_continues_more_than_the_cap(self):
        self.started_with_work()
        outs = [json.loads(self.hook(agy=True)[1]) for _ in range(loop.MAX_HOOK_BLOCKS + 3)]
        continues = [o for o in outs if o.get("decision") == "continue"]
        self.assertEqual(len(continues), loop.MAX_HOOK_BLOCKS)  # 3, not 4
        self.assertEqual(outs[:loop.MAX_HOOK_BLOCKS], continues)
        self.assertIn("INCOMPLETE", continues[-1]["reason"])  # the last one says how to end
        self.assertNotIn("INCOMPLETE", continues[0]["reason"])
        self.assertEqual(outs[loop.MAX_HOOK_BLOCKS:], [{}] * 3)
        self.assertFalse(self.active())
        self.assertEqual(self.state()["status"], "incomplete")

    def test_antigravity_cancel_or_busy_never_continues(self):
        self.started_with_work()
        for extra in ({"terminationReason": "USER_CANCELED"}, {"fullyIdle": False}):
            payload = dict({"cwd": str(self.project), "conversationId": "c1"}, **extra)
            self.assertIsNone(loop.hook_decision(payload, True), extra)  # the function itself, not only the plugin hook
            self.assertEqual(json.loads(self.hook(agy=True, **extra)[1]), {}, extra)
        self.assertEqual(self.state()["hook_blocks"], 0)  # and no attempt was spent
        self.assertTrue(self.active())

    def test_silent_when_review_and_check_pass_on_same_revision(self):
        self.started_with_work()
        self.review()
        self.run_loop("check", "--run")
        self.assertEqual(self.hook(), (0, ""))
        self.assertTrue(self.active())  # a cycle loop stays open between cycles

    def test_pr_mode_without_check_closes_as_unverified(self):
        self.git_project()
        self.run_loop("start", "docs", "--no-check", "docs only", "--mode", "pr")
        self.edit()
        self.review()
        self.assertEqual(self.hook(), (0, ""))
        self.assertFalse(self.active())
        self.assertEqual(self.state()["status"], "unverified")

    def test_pr_mode_closes_when_verified(self):
        self.started_with_work(mode="pr")
        self.review()
        self.run_loop("check", "--run")
        self.assertEqual(self.hook(), (0, ""))
        self.assertFalse(self.active())
        self.assertEqual(self.state()["status"], "complete")

    def test_pending_lesson_never_blocks(self):
        self.started_with_work()
        self.review()
        self.run_loop("check", "--run")
        self.run_loop("lesson", "--pending", "worth a test later")
        self.assertIsNone(loop.hook_decision({"cwd": str(self.project)}, False))

    def test_edit_after_verification_blocks_again(self):
        self.started_with_work()
        self.review()
        self.run_loop("check", "--run")
        self.edit("x = 9\n")
        out = loop.hook_decision({"cwd": str(self.project)}, False)
        self.assertEqual(out["decision"], "block")
        self.assertIn("older revision", out["reason"])

    def test_wait_holds_only_while_code_is_unchanged(self):
        self.started_with_work()
        self.run_loop("wait", "Approve the plan?")
        self.assertIsNone(loop.hook_decision({"cwd": str(self.project)}, False))
        self.edit("x = 5\n")
        self.assertEqual(loop.hook_decision({"cwd": str(self.project)}, False)["decision"], "block")

    def test_stale_loop_is_ignored(self):
        self.started_with_work()
        root = loop.loops_root(self.project)
        d = root / (root / ".active").read_text(encoding="utf-8").strip()
        state = json.loads((d / "loop.json").read_text(encoding="utf-8"))
        old = dt.datetime.now(dt.timezone.utc) - dt.timedelta(hours=loop.STALE_HOURS + 1)
        state["updated_at"] = old.isoformat(timespec="seconds")
        (d / "loop.json").write_text(json.dumps(state), encoding="utf-8")
        self.assertIsNone(loop.hook_decision({"cwd": str(self.project)}, False))


class LatestResultCounts(Base):
    """Finding 1: an earlier pass and an earlier Ready must not outvote a later failure."""

    def test_later_failure_and_not_ready_override_earlier_success(self):
        self.git_project()
        self.run_loop("start", "a", "--check", PASS_CMD, "--mode", "pr")
        self.edit()
        self.assertEqual(self.run_loop("check", "--run")[0], 0)
        self.assertTrue(self.review()[1]["gate"]["pass"])
        # Then CI fails on the same revision, and a second review says Not ready.
        code, out, _ = self.run_loop("check", "--result", "fail", "--evidence", "https://ci.example/run/2",
                                     "--revision", self.rev())
        self.assertEqual(code, 1)
        code, out, _ = self.review(verdict="Not ready")
        self.assertFalse(out["gate"]["pass"])
        missing = " ".join(out["gate"]["missing"])
        self.assertIn("FAILED", missing)
        self.assertIn("Not ready", missing)
        out = loop.hook_decision({"cwd": str(self.project)}, False)
        self.assertEqual(out["decision"], "block")
        self.assertTrue(self.active())
        code, out, _ = self.run_loop("finish")
        self.assertEqual(code, 1)
        self.assertEqual(out["status"], "not done")
        # The report shows the same entries the gate judged.
        out = self.run_loop("status")[1]
        self.assertEqual(out["review"]["verdict"], "not-ready")
        self.assertFalse(out["check"]["passed"])
        self.assertEqual(out["check"]["evidence"], "https://ci.example/run/2")
        self.assertFalse(out["done"])

    def test_a_new_pass_after_the_failure_counts_again(self):
        self.git_project()
        self.run_loop("start", "a", "--check", PASS_CMD)
        self.edit()
        self.review()
        self.run_loop("check", "--result", "fail", "--evidence", "ci/1", "--revision", self.rev())
        code, out, _ = self.run_loop("check", "--run")
        self.assertTrue(out["gate"]["pass"], out)


class EvidenceBelongsToThisCode(Base):
    """Finding 2: evidence for other code, or for another command, never counts."""

    def test_reported_check_for_an_older_revision_is_refused(self):
        self.git_project()
        self.run_loop("start", "a", "--check", PASS_CMD)
        self.edit()
        old = self.rev()
        self.edit("x = 3\n")  # the code changed while CI ran on the previous version
        code, _, err = self.run_loop("check", "--result", "pass", "--evidence", "https://ci.example/run/1",
                                     "--revision", old)
        self.assertNotEqual(code, 0)
        self.assertIn("other code", err)
        self.assertEqual(self.state()["checks"], [])

    def test_review_for_an_older_revision_is_refused(self):
        self.git_project()
        self.run_loop("start", "a", "--check", PASS_CMD)
        self.edit()
        old = self.rev()
        self.edit("x = 3\n")
        code, _, err = self.review(revision=old)
        self.assertNotEqual(code, 0)
        self.assertIn("other code", err)
        self.assertEqual(self.state()["reviews"], [])

    def test_revision_is_required(self):
        self.git_project()
        self.run_loop("start", "a", "--check", PASS_CMD)
        code, _, err = self.run_loop("review", "--verdict", "Ready", "--author", AUTHOR, "--reviewers", OTHER)
        self.assertNotEqual(code, 0)
        self.assertIn("--revision", err)
        code, _, err = self.run_loop("check", "--result", "pass", "--evidence", "ci/1")
        self.assertNotEqual(code, 0)
        self.assertIn("--revision", err)

    def test_a_commit_counts_only_while_nothing_changed_beyond_it(self):
        self.git_project()
        self.run_loop("start", "a", "--check", PASS_CMD)
        self.edit()
        git(self.project, "commit", "-q", "-am", "work")
        sha = subprocess.run(["git", "rev-parse", "HEAD"], cwd=str(self.project), capture_output=True,
                             text=True).stdout.strip()
        code, out, err = self.run_loop("check", "--result", "pass", "--evidence", "ci/1", "--revision", sha)
        self.assertEqual(code, 0, err)
        self.edit("x = 4\n")  # uncommitted work on top: the commit no longer describes the code
        code, _, err = self.run_loop("check", "--result", "pass", "--evidence", "ci/2", "--revision", sha[:12])
        self.assertNotEqual(code, 0)
        self.assertIn("other code", err)

    def test_a_passing_subset_does_not_replace_the_configured_check(self):
        self.git_project()
        self.run_loop("start", "a", "--check", FAIL_CMD)
        self.edit()
        self.review()
        code, _, err = self.run_loop("check", "--run", "--command", PASS_CMD)
        self.assertNotEqual(code, 0)
        self.assertIn("set-check", err)
        self.assertEqual(self.state()["checks"], [])
        code, _, err = self.run_loop("check", "--result", "pass", "--evidence", "ci/1", "--revision", self.rev(),
                                     "--command", PASS_CMD)
        self.assertNotEqual(code, 0)
        self.assertEqual(self.run_loop("check", "--run")[0], 1)  # the configured check still fails

    def test_a_recorded_check_change_is_the_only_way_to_swap_it(self):
        self.git_project()
        self.run_loop("start", "a", "--check", PASS_CMD)
        self.edit()
        self.review()
        self.run_loop("check", "--run")
        code, out, _ = self.run_loop("set-check", FAIL_CMD, "--reason", "the user: run the integration suite too")
        self.assertEqual(code, 0, out)
        code, out, _ = self.run_loop("status")
        self.assertIn("has not run", " ".join(out["missing"]))  # the old check's pass no longer counts
        self.assertEqual(self.run_loop("check", "--run", "--command", FAIL_CMD)[0], 1)
        self.assertEqual(self.state()["check_changes"][0]["reason"], "the user: run the integration suite too")


class Ownership(Base):
    """Finding 3: other sessions in the same folder never spend or close the owner's loop."""

    def owned_loop(self, owner="owner-1"):
        self.git_project()
        env = dict(self.env, STATE_OF_THE_ART_SESSION=owner)
        code, out, err = self.run_loop("start", "add a flag", "--check", PASS_CMD, env=env)
        self.assertEqual(code, 0, err)
        self.assertEqual(out["session"], owner)
        self.edit()

    def test_other_sessions_are_ignored(self):
        self.owned_loop()
        for _ in range(loop.MAX_HOOK_BLOCKS + 2):
            self.assertEqual(self.hook(session="intruder"), (0, ""))
            self.assertEqual(json.loads(self.hook(agy=True, session="intruder")[1]), {})
        self.assertTrue(self.active())
        self.assertEqual(self.state()["hook_blocks"], 0)
        self.assertEqual(json.loads(self.hook(session="owner-1")[1])["decision"], "block")

    def test_session_found_in_the_agent_environment(self):
        self.git_project()
        env = dict(self.env, CLAUDE_CODE_SESSION_ID="cc-42")
        self.assertEqual(self.run_loop("start", "a", "--check", PASS_CMD, env=env)[1]["session"], "cc-42")

    def test_an_unowned_loop_is_claimed_by_the_first_stop_after_work(self):
        self.git_project()
        code, out, _ = self.run_loop("start", "a", "--check", PASS_CMD)
        self.assertIsNone(out["session"])
        self.assertIn("session_note", out)
        self.edit()
        self.assertEqual(json.loads(self.hook(session="first")[1])["decision"], "block")
        self.assertEqual(self.hook(session="second"), (0, ""))
        self.assertEqual(self.state()["session"], "first")

    def test_a_nested_folder_finds_the_loop(self):
        self.owned_loop()
        sub = self.project / "pkg" / "deep"
        sub.mkdir(parents=True)
        out = json.loads(self.hook(session="owner-1", cwd=sub)[1])
        self.assertEqual(out["decision"], "block")
        code, out, _ = self.run_loop("status", cwd=sub)  # the commands resolve the same project
        self.assertEqual(code, 0, out)
        self.assertEqual(out["goal"], "add a flag")

    def test_start_from_a_nested_folder_uses_the_top_level(self):
        self.git_project()
        sub = self.project / "pkg"
        sub.mkdir()
        self.assertEqual(self.run_loop("start", "a", "--check", PASS_CMD, cwd=sub)[0], 0)
        self.assertTrue(self.active())
        self.assertEqual(Path(self.state()["project"]), self.project.resolve())


class StatePaths(Base):
    """Finding 7: a long goal crashed `start` on Windows (WinError 206)."""

    def test_a_long_goal_keeps_the_state_path_short(self):
        goal = "make the export handle every locale and timezone combination correctly " * 12
        code, out, err = self.run_loop("start", goal, "--check", PASS_CMD)
        self.assertEqual(code, 0, err)
        self.assertLessEqual(len(out["slug"]), len("20260101-000000-") + loop.MAX_GOAL_SLUG)
        self.assertEqual(self.state()["goal"], goal)

    def test_a_state_home_too_deep_gives_a_clear_error(self):
        deep = self.home / ("d" * 100) / ("e" * 100)
        env = dict(self.env, STATE_OF_THE_ART_HOME=str(deep))
        code, _, err = self.run_loop("start", "a", "--check", PASS_CMD, env=env)
        self.assertNotEqual(code, 0)
        self.assertIn("too long", err)
        self.assertNotIn("Traceback", err)


APPROVED_PLAN = """---
status: approved
approved_by: codex/gpt-6.3-astra
contract: confirmed
contract_hash: {hash}
---

# Flag

A flag that prints the version. Nothing else changes. The risk is a typo in the output.

## Map

```mermaid
flowchart LR
  A[no flag] --> B[flag] --> C[version printed]
```

## Story

As a user I want a version flag.

## Acceptance criteria

- **AC-1** WHEN the user passes the flag THE SYSTEM SHALL print the version. Check: a test.
- **AC-2** The help text reads well. Check (manual): the author reads it.

## Technical details

- File: `app.py`.
"""


class Verify(Base):
    """A verifier who did not write the code checks each acceptance criterion of the plan."""

    def setUp(self):
        super().setUp()
        self.git_project()
        sys.path.insert(0, str(ROOT / "skills" / "plan" / "scripts"))
        import plan  # noqa: E402
        draft = APPROVED_PLAN.format(hash="x")
        text = APPROVED_PLAN.format(hash=plan.check_text(draft)["contract_hash"])
        self.plan = Path(self.tmp.name) / "plan.md"
        self.plan.write_text(text, encoding="utf-8")
        code, out, err = self.run_loop("start", "add a flag", "--check", PASS_CMD, "--plan", str(self.plan))
        self.assertEqual(code, 0, err)
        self.edit()
        self.run_loop("check", "--run")
        self.review()

    def verify(self, *results, verifier=OTHER, revision=None):
        args = ["verify", "--verifier", verifier, "--author", AUTHOR, "--revision", revision or self.rev()]
        for r in results:
            args += ["--result", r]
        return self.run_loop(*args)

    def test_plan_must_be_approved(self):
        self.plan.write_text(self.plan.read_text(encoding="utf-8").replace("status: approved", "status: draft"),
                             encoding="utf-8")
        code, _, err = self.run_loop("start", "again", "--check", PASS_CMD, "--plan", str(self.plan), "--force")
        self.assertNotEqual(code, 0)
        self.assertIn("not approved", err)

    def test_plan_attached_after_start_needs_the_verification(self):
        code, _, err = self.run_loop("start", "again", "--check", PASS_CMD, "--force")
        self.assertEqual(code, 0, err)
        self.run_loop("check", "--run")
        self.review()
        code, out, _ = self.run_loop("set-plan", str(self.plan))
        self.assertEqual(code, 0)
        self.assertEqual(set(out["criteria"]), {"AC-1", "AC-2"})
        code, out, _ = self.run_loop("finish")
        self.assertEqual(code, 1)
        self.assertTrue(any(m.startswith("verification") for m in out["missing"]))

    def test_finish_needs_the_verification(self):
        code, out, _ = self.run_loop("finish")
        self.assertEqual(code, 1)
        self.assertTrue(any(m.startswith("verification") for m in out["missing"]))

    def test_verifier_who_wrote_the_code_is_refused(self):
        code, _, err = self.verify("AC-1=pass:test ran", "AC-2=manual", verifier=AUTHOR)
        self.assertNotEqual(code, 0)
        self.assertIn("must not be an author", err)

    def test_every_criterion_needs_a_result(self):
        code, _, err = self.verify("AC-1=pass:test ran")
        self.assertNotEqual(code, 0)
        self.assertIn("AC-2", err)

    def test_manual_criterion_cannot_pass(self):
        code, _, err = self.verify("AC-1=pass:test ran", "AC-2=pass:read it")
        self.assertNotEqual(code, 0)

    def test_pass_needs_evidence(self):
        code, _, err = self.verify("AC-1=pass", "AC-2=manual")
        self.assertNotEqual(code, 0)

    def test_failed_criterion_holds_finish(self):
        self.verify("AC-1=fail:printed nothing", "AC-2=manual")
        code, out, _ = self.run_loop("finish")
        self.assertEqual(code, 1)
        self.assertTrue(any("AC-1" in m for m in out["missing"]))

    def test_failed_manual_criterion_holds_finish(self):
        code, _, err = self.verify("AC-1=pass:test ran", "AC-2=fail:the help text is garbled")
        self.assertEqual(code, 0, err)
        code, out, _ = self.run_loop("finish")
        self.assertEqual(code, 1)
        self.assertTrue(any("AC-2" in m for m in out["missing"]))

    def test_author_recorded_on_the_review_cannot_verify(self):
        args = ["verify", "--verifier", AUTHOR, "--author", "antigravity/gemini-4-neon", "--revision", self.rev(),
                "--result", "AC-1=pass:test ran", "--result", "AC-2=manual"]
        code, _, err = self.run_loop(*args)
        self.assertNotEqual(code, 0)
        self.assertIn("must not be an author", err)

    def test_all_passed_finishes_and_lists_manual(self):
        code, out, err = self.verify("AC-1=pass:test ran green", "AC-2=manual")
        self.assertEqual(code, 0, err)
        self.assertEqual(out["for_the_person"], ["AC-2"])
        code, out, _ = self.run_loop("finish")
        self.assertEqual((code, out["status"]), (0, "complete"))
        self.assertEqual(out["verification"]["manual_for_the_person"], ["AC-2"])

    def test_code_change_makes_the_verification_stale(self):
        self.verify("AC-1=pass:test ran", "AC-2=manual")
        self.edit("x = 3\n")
        self.run_loop("check", "--run")
        self.review()
        code, out, _ = self.run_loop("finish")
        self.assertEqual(code, 1)
        self.assertTrue(any("older revision" in m for m in out["missing"] if m.startswith("verification")))

    def test_ticking_the_roadmap_keeps_the_revision(self):
        before = self.rev()
        tasks = self.project / "backlog" / "tasks"
        tasks.mkdir(parents=True)
        (tasks / "task-1 - Flag.md").write_text("- [x] #1 prints the version\n", encoding="utf-8")
        self.assertEqual(self.rev(), before)

    def test_committed_roadmap_tick_with_accents_keeps_the_revision(self):
        tasks = self.project / "backlog" / "tasks"
        tasks.mkdir(parents=True)
        task = tasks / "task-1 - Versão do relatório.md"
        task.write_text("- [ ] #1 imprime a versão\n", encoding="utf-8")
        git(self.project, "add", "-A")
        git(self.project, "commit", "-q", "-m", "roadmap")
        before = loop.revision(self.project)["id"]
        task.write_text("- [x] #1 imprime a versão\n", encoding="utf-8")
        git(self.project, "commit", "-q", "-am", "tick")
        self.assertEqual(loop.revision(self.project)["id"], before)



class LessonForms(Base):
    def setUp(self):
        super().setUp()
        self.git_project()
        self.run_loop("start", "add a flag", "--check", PASS_CMD)

    def test_memory_in_engram(self):
        code, out, err = self.run_loop("lesson", "--captured", "engram:12", "--form", "memory")
        self.assertEqual((code, out["lesson"]["form"]), (0, "memory"), err)

    def test_note_points_to_engram(self):
        code, _, err = self.run_loop("lesson", "--captured", "docs/learnings/x.md", "--form", "note")
        self.assertNotEqual(code, 0)
        self.assertIn("Engram", err)

    def test_check_and_standard_as_before(self):
        for form in ("check", "standard"):
            code, _, err = self.run_loop("lesson", "--captured", "tests/test_x.py", "--form", form)
            self.assertEqual(code, 0, err)


if __name__ == "__main__":
    unittest.main()
