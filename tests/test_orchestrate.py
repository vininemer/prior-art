"""Tests for the orchestrate skill's roles.py. Run: python -m unittest discover -s tests -v"""
import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[1] / "skills" / "orchestrate" / "scripts" / "roles.py"
sys.path.insert(0, str(SCRIPT.parent))
import roles  # noqa: E402

# A trimmed orchestrator_capabilities result: one Claude instance disabled, one live,
# Codex and Antigravity live.
CATALOG = {
    "providers": [
        {"providerInstanceId": "claudeAgent", "canRunChildTask": False, "canRunCrossProviderChildTask": False,
         "constraints": ["Provider instance is disabled."], "models": []},
        {"providerInstanceId": "claudeAgent_2", "canRunChildTask": True, "canRunCrossProviderChildTask": True,
         "models": [{"id": "claude-opus-5-5", "options": [
             {"id": "effort", "values": ["low", "medium", "high", "xhigh", "max"]},
             {"id": "fastMode", "values": [False, True]}]}]},
        {"providerInstanceId": "codex", "canRunChildTask": True, "canRunCrossProviderChildTask": True,
         "models": [{"id": "gpt-6.3-astra", "options": [
             {"id": "reasoningEffort", "values": ["low", "medium", "high", "xhigh"]}]}]},
        {"providerInstanceId": "antigravity", "canRunChildTask": True, "canRunCrossProviderChildTask": True,
         "models": [{"id": "gemini-4-neon", "options": [
             {"id": "thought_level", "values": ["low", "medium", "high", "xhigh"]}]}]},
    ]
}

GOOD = """# comment
feature: claudeAgent_2/claude-opus-5-5 effort=xhigh
refactoring: claudeAgent_2/claude-opus-5-5 effort=xhigh
bug-fix: claudeAgent_2/claude-opus-5-5 effort=xhigh
perf-issue: claudeAgent_2/claude-opus-5-5 effort=xhigh
judgment and prose: claudeAgent_2/claude-opus-5-5 effort=xhigh
workers: claudeAgent_2/claude-opus-5-5 effort=high fastMode=false
reviewers: codex/gpt-6.3-astra reasoningEffort=xhigh, antigravity/gemini-4-neon thought_level=xhigh
"""


class Grammar(unittest.TestCase):
    def test_entry(self):
        t = roles.parse_entry("codex/gpt-6.3-astra reasoningEffort=xhigh")
        self.assertEqual(t, {"providerInstanceId": "codex", "model": "gpt-6.3-astra",
                             "options": {"reasoningEffort": "xhigh"}})

    def test_model_with_slash_is_kept_whole(self):
        t = roles.parse_entry("opencode/openrouter/some-model")
        self.assertEqual(t["model"], "openrouter/some-model")

    def test_bad_entries(self):
        for bad in ("gpt-6.3-astra", "codex/gpt effort", "codex/gpt a=1 a=2"):
            with self.assertRaises(ValueError):
                roles.parse_entry(bad)

    def test_good_sheet_has_no_problems(self):
        parsed, problems = roles.parse_sheet(GOOD)
        self.assertEqual(problems, [])
        self.assertEqual(len(parsed["reviewers"]), 2)

    def test_unknown_role_duplicate_and_list_on_single_role(self):
        _, problems = roles.parse_sheet(
            "hardest tasks: codex/gpt-6.3-astra\n"
            "feature: codex/gpt-6.3-astra\n"
            "feature: codex/gpt-6.3-astra\n"
            "bug-fix: codex/gpt-6.3-astra, antigravity/gemini-4-neon\n"
            "  workers: codex/gpt-6.3-astra\n")
        text = "\n".join(problems)
        self.assertIn('"hardest tasks" is not a role', text)
        self.assertIn('"feature" appears twice', text)
        self.assertIn("bug-fix takes one target", text)
        self.assertIn("line 5: not a", text)

    def test_family(self):
        self.assertEqual(roles.family("claude-opus-5-5"), "anthropic")
        self.assertEqual(roles.family("claude-fable-5-2"), "anthropic")
        self.assertEqual(roles.family("gpt-6.3-astra"), "openai")
        self.assertEqual(roles.family("gemini-4-neon"), "google")
        self.assertEqual(roles.family("nous:anthropic/claude-opus-5.5"), "anthropic")
        self.assertEqual(roles.family("mystery-model"), "unknown")
        self.assertEqual(roles.family("mystery-model", {"family": "Acme"}), "acme")

    def test_family_table_matches_review(self):
        import importlib.util
        path = Path(__file__).resolve().parent.parent / "skills" / "review" / "scripts" / "review.py"
        spec = importlib.util.spec_from_file_location("review_for_family", path)
        review = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(review)
        self.assertEqual(roles.FAMILIES, review.FAMILIES)
        for model in ("claude-opus-5-5", "claude-fable-5-2", "gpt-6.3-astra", "o3", "gemini-4-neon", "qwen3", "x"):
            self.assertEqual(roles.family(model), review.family_of(model), model)


class Decoding(unittest.TestCase):
    def test_utf16_bom_and_crlf(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "r.md"
            p.write_bytes("feature: codex/gpt-6.3-astra\r\n".encode("utf-16"))
            self.assertEqual(roles.read_text(p), "feature: codex/gpt-6.3-astra\n")
            p.write_bytes(b"\xef\xbb\xbffeature: codex/gpt-6.3-astra\r\n")
            self.assertEqual(roles.read_text(p), "feature: codex/gpt-6.3-astra\n")


class AgainstCatalog(unittest.TestCase):
    def setUp(self):
        self.catalog = roles.load_catalog([])  # None: grammar only
        self.assertIsNone(self.catalog)
        self.d = tempfile.TemporaryDirectory()
        self.cat = Path(self.d.name) / "cat.json"
        self.cat.write_text(json.dumps(CATALOG), encoding="utf-8")
        self.catalog = roles.load_catalog([self.cat])

    def tearDown(self):
        self.d.cleanup()

    def test_good_sheet_runs(self):
        self.assertEqual(roles.check(GOOD, self.catalog), [])

    def test_disabled_instance_missing_instance_model_and_option(self):
        cases = {
            "feature: claudeAgent/claude-opus-5-5 effort=xhigh": "cannot run child tasks (Provider instance is disabled.)",
            "feature: grok/grok-4.7": 'no provider instance "grok"',
            "feature: codex/gpt-9": 'does not list model "gpt-9"',
            "feature: codex/gpt-6.3-astra effort=xhigh": 'no option "effort"',
            "feature: codex/gpt-6.3-astra reasoningEffort=ultra": "reasoningEffort=ultra is not one of",
        }
        for line, expected in cases.items():
            self.assertIn(expected, "\n".join(roles.check(line, self.catalog)), line)

    def test_boolean_option_values(self):
        self.assertEqual(roles.check("workers: claudeAgent_2/claude-opus-5-5 fastMode=false", self.catalog, defaults=False), [])

    def test_search_result_merges_models(self):
        extra = Path(self.d.name) / "search.json"
        extra.write_text(json.dumps({"providers": [{"providerInstanceId": "codex", "canRunChildTask": True,
                                                    "models": [{"id": "gpt-9", "options": []}]}]}), encoding="utf-8")
        merged = roles.load_catalog([self.cat, extra])
        self.assertEqual(roles.check("feature: codex/gpt-9", merged, defaults=False), [])

    def test_roles_left_out_are_checked_with_the_samples_line(self):
        # The sample names `claudeAgent`, disabled in this catalog: a sheet without `feature`
        # would run feature on it, so the check must say so.
        out = "\n".join(roles.check("workers: claudeAgent_2/claude-opus-5-5\n", self.catalog))
        self.assertIn("feature (no line here, so the sample's)", out)
        self.assertIn("cannot run child tasks", out)

    def test_family_option_is_ours_and_never_sent_to_t3(self):
        line = "reviewers: codex/gpt-6.3-astra reasoningEffort=xhigh family=openai"
        self.assertEqual(roles.check(line, self.catalog, defaults=False), [])
        t = roles.parse_sheet(line)[0]["reviewers"][0]
        self.assertEqual(roles._as_delegate_target(t)["options"], {"reasoningEffort": "xhigh"})

    def test_reviewers_need_another_family(self):
        sheet = ("feature: claudeAgent_2/claude-opus-5-5\n"
                 "reviewers: claudeAgent_2/claude-opus-5-5\n")
        self.assertIn("no model from another family than feature", "\n".join(roles.check(sheet, None)))


def run(env, *args):
    p = subprocess.run([sys.executable, str(SCRIPT), *args], capture_output=True, text=True,
                       encoding="utf-8", env=env)
    return p.returncode, p.stdout


class Cli(unittest.TestCase):
    def setUp(self):
        self.d = tempfile.TemporaryDirectory()
        self.home = Path(self.d.name)
        self.env = dict(os.environ, XDG_CONFIG_HOME=str(self.home / "cfg"))
        self.cat = self.home / "cat.json"
        self.cat.write_text(json.dumps(CATALOG), encoding="utf-8")
        self.dest = self.home / "cfg" / "state-of-the-art" / "roles.md"

    def tearDown(self):
        self.d.cleanup()

    def test_path_honors_xdg(self):
        code, out = run(self.env, "path")
        self.assertEqual(code, 0)
        self.assertEqual(Path(json.loads(out)["path"]), self.dest)

    def test_sample_parses(self):
        code, out = run(self.env, "check", str(roles.SAMPLE))
        self.assertEqual(code, 0, out)

    def test_target_uses_sample_when_no_user_file_and_never_substitutes(self):
        # The sample names `claudeAgent`, disabled in this catalog: the answer is a problem,
        # not the live `claudeAgent_2`.
        code, out = run(self.env, "target", "feature", "--catalog", str(self.cat))
        data = json.loads(out)
        self.assertEqual(code, 1)
        self.assertTrue(data["source"].startswith("sample"))
        self.assertEqual(data["targets"][0]["providerInstanceId"], "claudeAgent")
        self.assertIn("cannot run child tasks", data["problems"][0])

    def test_target_from_user_file(self):
        self.dest.parent.mkdir(parents=True)
        self.dest.write_text(GOOD, encoding="utf-8")
        code, out = run(self.env, "target", "workers", "--catalog", str(self.cat))
        data = json.loads(out)
        self.assertEqual(code, 0, out)
        self.assertEqual(data["targets"], [{"providerInstanceId": "claudeAgent_2", "model": "claude-opus-5-5",
                                            "options": {"effort": "high", "fastMode": False}}])

    def test_roles_flag_overrides(self):
        f = self.home / "other.md"
        f.write_text("feature: codex/gpt-6.3-astra reasoningEffort=high\n", encoding="utf-8")
        code, out = run(self.env, "target", "feature", "--roles", str(f), "--catalog", str(self.cat))
        self.assertEqual(code, 0, out)
        self.assertEqual(json.loads(out)["families"], ["openai"])

    def test_roles_flag_with_a_missing_file_is_a_problem(self):
        code, out = run(self.env, "target", "feature", "--roles", str(Path(self.d.name) / "nope.md"))
        self.assertEqual(code, 1)
        self.assertIn("no such file", out)
        self.assertEqual(json.loads(out)["targets"], [])

    def test_unknown_role(self):
        code, out = run(self.env, "target", "hardest tasks")
        self.assertEqual(code, 1)

    def test_write_creates_then_refuses_to_overwrite_without_force(self):
        cand = self.home / "cand.md"
        cand.write_text(GOOD, encoding="utf-8")
        self.assertEqual(run(self.env, "write", str(cand))[0], 0)
        self.assertEqual(self.dest.read_text(encoding="utf-8"), GOOD)
        self.assertEqual(run(self.env, "write", str(cand))[0], 0)  # same content: fine
        cand.write_text(GOOD.replace("effort=high", "effort=medium"), encoding="utf-8")
        self.assertEqual(run(self.env, "write", str(cand))[0], 3)
        self.assertEqual(self.dest.read_text(encoding="utf-8"), GOOD)
        self.assertEqual(run(self.env, "write", str(cand), "--force")[0], 0)
        self.assertIn("effort=medium", self.dest.read_text(encoding="utf-8"))

    def test_write_rejects_bad_candidate(self):
        cand = self.home / "cand.md"
        cand.write_text("hardest tasks: codex/gpt-6.3-astra\n", encoding="utf-8")
        self.assertEqual(run(self.env, "write", str(cand))[0], 1)
        self.assertFalse(self.dest.exists())


if __name__ == "__main__":
    unittest.main()
