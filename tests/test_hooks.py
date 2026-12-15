"""The single Stop hook, hooks/stop.py: research first, then loop, silent when neither runs."""
import importlib.util
import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
HOOK = ROOT / "hooks" / "stop.py"
PA = ROOT / "skills" / "research" / "scripts" / "pa.py"
LOOP = ROOT / "skills" / "loop" / "scripts" / "loop.py"


def load_hook():
    spec = importlib.util.spec_from_file_location("sota_stop_hook", HOOK)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


class Runs(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        base = Path(self.tmp.name)
        self.project = base / "project"
        self.project.mkdir()
        (self.project / "app.py").write_text("x = 1\n", encoding="utf-8")
        self.env = dict(os.environ, STATE_OF_THE_ART_HOME=str(base / "home"), STATE_OF_THE_ART_LEARN="off")
        self.env.pop("PRIOR_ART_HOME", None)
        self.env.pop("CLAUDE_PROJECT_DIR", None)

    def tearDown(self):
        self.tmp.cleanup()

    def script(self, path, *args):
        p = subprocess.run([sys.executable, str(path), *args], cwd=self.project, env=self.env,
                           capture_output=True, text=True, encoding="utf-8")
        self.assertEqual(p.returncode, 0, p.stderr + p.stdout)

    def hook(self, payload):
        p = subprocess.run([sys.executable, str(HOOK)], input=json.dumps(payload), cwd=self.project,
                           env=self.env, capture_output=True, text=True, encoding="utf-8")
        self.assertEqual(p.returncode, 0, p.stderr)
        return p.stdout.strip()

    def test_silent_when_nothing_runs(self):
        self.assertEqual(self.hook({"cwd": str(self.project)}), "")

    def test_antigravity_gets_an_empty_object_when_silent(self):
        self.assertEqual(json.loads(self.hook({"conversationId": "c1", "cwd": str(self.project)})), {})

    def test_antigravity_cancel_or_busy_never_continues(self):
        self.script(PA, "start", "queues with retries")
        for extra in ({"terminationReason": "USER_CANCELED", "fullyIdle": True}, {"fullyIdle": False}):
            payload = dict({"conversationId": "c1", "cwd": str(self.project)}, **extra)
            self.assertEqual(json.loads(self.hook(payload)), {}, extra)

    def test_an_unfinished_research_run_blocks(self):
        self.script(PA, "start", "queues with retries")
        out = json.loads(self.hook({"cwd": str(self.project)}))
        self.assertEqual(out.get("decision"), "block")
        self.assertIn("research", out["reason"].lower())

    def test_an_unverified_loop_blocks(self):
        self.script(LOOP, "start", "fix the total", "--no-check", "no tests in this toy project")
        (self.project / "app.py").write_text("x = 2\n", encoding="utf-8")
        out = json.loads(self.hook({"cwd": str(self.project)}))
        self.assertEqual(out.get("decision"), "block")

    def test_accented_project_path_reaches_the_pieces(self):
        accented = self.project.parent / "projeção"
        accented.mkdir()
        (accented / "app.py").write_text("x = 1\n", encoding="utf-8")
        p = subprocess.run([sys.executable, str(LOOP), "start", "fix", "--no-check", "toy"], cwd=accented,
                           env=self.env, capture_output=True, text=True, encoding="utf-8")
        self.assertEqual(p.returncode, 0, p.stderr)
        (accented / "app.py").write_text("x = 2\n", encoding="utf-8")
        env = dict(self.env, PYTHONUTF8="0")
        env.pop("PYTHONIOENCODING", None)
        p = subprocess.run([sys.executable, str(HOOK)], input=json.dumps({"cwd": str(accented)}, ensure_ascii=False).encode("utf-8"),
                           cwd=self.project, env=env, capture_output=True)
        self.assertEqual(json.loads(p.stdout.decode("utf-8")).get("decision"), "block", p.stderr)

    def test_a_loop_with_nothing_built_stays_silent(self):
        self.script(LOOP, "start", "fix the total", "--no-check", "no tests in this toy project")
        self.assertEqual(self.hook({"cwd": str(self.project)}), "")


class Pieces(unittest.TestCase):
    def setUp(self):
        self.hook = load_hook()

    def with_deciders(self, deciders):
        self.hook.deciders = lambda: deciders

    def test_both_holds_are_combined(self):
        self.with_deciders([("research", lambda p, a: {"decision": "block", "reason": "research open"}),
                            ("loop", lambda p, a: {"decision": "block", "reason": "loop open"})])
        out = self.hook.decide_all({}, False)
        self.assertEqual(out["decision"], "block")
        self.assertIn("research open", out["reason"])
        self.assertIn("loop open", out["reason"])

    def test_a_released_piece_does_not_let_the_other_go(self):
        # research used up its attempts and lets go with a note; loop still holds.
        self.with_deciders([("research", lambda p, a: {"systemMessage": "research INCOMPLETE"}),
                            ("loop", lambda p, a: {"decision": "block", "reason": "loop open"})])
        out = self.hook.decide_all({}, False)
        self.assertEqual(out["decision"], "block")
        self.assertIn("research INCOMPLETE", out["reason"])

    def test_a_broken_piece_does_not_hide_the_other(self):
        def broken(p, a):
            raise RuntimeError("boom")
        self.with_deciders([("research", broken),
                            ("loop", lambda p, a: {"decision": "block", "reason": "loop"})])
        out = self.hook.decide_all({}, False)
        self.assertEqual(out["decision"], "block")
        self.assertTrue(out["reason"].startswith("loop"))
        self.assertIn("research: boom", out["reason"])

    def test_errors_never_trap_the_agent(self):
        self.with_deciders([("research", ImportError("no pa")), ("loop", lambda p, a: None)])
        self.assertIn("research: no pa", self.hook.decide_all({}, False)["systemMessage"])
        self.assertEqual(self.hook.decide_all({}, True), {})


if __name__ == "__main__":
    unittest.main()
