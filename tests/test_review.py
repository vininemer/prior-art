"""Tests for the review piece's scripts. Run: python -m unittest discover -s tests -v"""
import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SCRIPTS = Path(__file__).resolve().parents[1] / "skills" / "review" / "scripts"
SCRIPT = SCRIPTS / "review.py"
sys.path.insert(0, str(SCRIPTS))
import findings_mechanics as fm  # noqa: E402
import review  # noqa: E402

ROLES = """# roles
feature: claudeAgent_2/claude-opus-5-5
reviewers: codex/gpt-6.3-astra effort=high, antigravity/gemini-4-neon
workers: claudeAgent_2/claude-sonnet-5-5
"""


def finding(**kw):
    base = {
        "title": "Total skips the last item",
        "severity": "P1",
        "file": "calc.py",
        "line": 3,
        "why_it_matters": "The last order is never billed.",
        "failure_case": "With three orders the total counts only two.",
        "autofix_class": "gated_auto",
        "owner": "downstream-resolver",
        "requires_verification": True,
        "suggested_fix": "Use range(len(items)).",
        "confidence": 75,
        "evidence": ["calc.py:3 -- for i in range(len(items) - 1):"],
        "first_evidence": "calc.py:3 -- for i in range(len(items) - 1):",
        "pre_existing": False,
    }
    base.update(kw)
    return base


def ret(name, *findings, model="m"):
    return {"reviewer": name, "model": model, "findings": list(findings),
            "residual_risks": [], "testing_gaps": []}


class Families(unittest.TestCase):
    def test_model_names(self):
        self.assertEqual(review.family_of("claude-opus-5-5"), "anthropic")
        self.assertEqual(review.family_of("gpt-6.3-astra"), "openai")
        self.assertEqual(review.family_of("o3"), "openai")
        self.assertEqual(review.family_of("gemini-4-neon"), "google")
        self.assertEqual(review.family_of("qwen3-coder"), "alibaba")
        self.assertEqual(review.family_of("mystery-1"), "unknown")

    def test_model_wins_over_provider(self):
        # an antigravity instance can serve a Claude model
        self.assertEqual(review.family_of("claude-sonnet-5-5", "antigravity"), "anthropic")
        self.assertEqual(review.family_of("mystery-1", "codex"), "openai")

    def test_family_option(self):
        t = review.parse_target("local/my-finetune family=Meta")
        self.assertEqual(t["family"], "meta")


class Preflight(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.roles = Path(self.tmp.name) / "roles.md"
        self.roles.write_text(ROLES, encoding="utf-8")

    def tearDown(self):
        self.tmp.cleanup()

    def test_ok_with_other_family(self):
        res = review.preflight(["claude-opus-5-5"], roles=self.roles)
        self.assertEqual(res["status"], "ok")
        self.assertEqual([t["cross_family"] for t in res["reviewers"]], [True, True])
        self.assertEqual(res["reviewers"][0]["options"], {"effort": "high"})

    def test_blocked_when_same_family(self):
        res = review.preflight(["gpt-6.1-terra"], reviewers_text="codex/gpt-6.3-astra")
        self.assertEqual(res["status"], "blocked")
        self.assertIn("another model family", res["reason"])

    def test_same_family_as_host_counts_when_another_family_wrote_it(self):
        # a GPT-written change reviewed by Claude reviewers is reviewed by another family
        res = review.preflight(["gpt-6.3-astra"], reviewers_text="claudeAgent/claude-opus-5-5")
        self.assertEqual(res["status"], "ok")

    def test_every_author_family_counts(self):
        res = review.preflight(["claude-opus-5-5", "gemini-4-neon"],
                               reviewers_text="antigravity/gemini-4-neon")
        self.assertEqual(res["status"], "blocked")

    def test_blocked_without_role(self):
        self.roles.write_text("workers: codex/gpt-6.3-astra\n", encoding="utf-8")
        res = review.preflight(["claude-opus-5-5"], roles=self.roles)
        self.assertEqual(res["status"], "blocked")
        self.assertIn("reviewers", res["reason"])

    def test_blocked_without_file(self):
        res = review.preflight(["claude-opus-5-5"], roles=Path(self.tmp.name) / "none.md")
        self.assertEqual(res["status"], "blocked")

    def test_no_roles_file_uses_orchestrates_sample(self):
        # Same rule as orchestrate: a role with no line uses the shipped sample's line.
        from unittest import mock
        with mock.patch.dict(os.environ, {"XDG_CONFIG_HOME": self.tmp.name}):
            res = review.preflight(["claude-opus-5-5"])
        self.assertTrue(res["source"].startswith("sample"), res["source"])
        self.assertEqual(res["status"], "ok")

    def test_unknown_reviewer_family_does_not_count(self):
        res = review.preflight(["claude-opus-5-5"], reviewers_text="local/mystery-1")
        self.assertEqual(res["status"], "blocked")

    def test_utf16_roles_file(self):
        # PowerShell 5.1 writes UTF-16 with a BOM
        self.roles.write_bytes(ROLES.encode("utf-16"))
        res = review.preflight(["claude-opus-5-5"], roles=self.roles)
        self.assertEqual(res["status"], "ok")

    def test_markdown_list_line(self):
        self.roles.write_text("- `reviewers`: codex/gpt-6.3-astra\n", encoding="utf-8")
        res = review.preflight(["claude-opus-5-5"], roles=self.roles)
        self.assertEqual(res["status"], "ok")


class Merge(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.repo = Path(self.tmp.name)
        (self.repo / "calc.py").write_text(
            "def total(items):\n    s = 0\n    for i in range(len(items) - 1):\n        s += items[i]\n    return s\n",
            encoding="utf-8")

    def tearDown(self):
        self.tmp.cleanup()

    def test_no_failure_case_no_finding(self):
        res = fm.merge([ret("correctness", finding(failure_case=""))], lambda n: True, self.repo)
        self.assertEqual(res["findings"], [])
        self.assertEqual(res["no_failure_case"], 1)
        self.assertEqual(res["dropped_findings"][0]["reason"], "no concrete failure case")

    def test_quote_found(self):
        res = fm.merge([ret("correctness", finding())], lambda n: True, self.repo)
        self.assertEqual(len(res["findings"]), 1)
        self.assertEqual(res["quotes_not_found"], 0)

    def test_quote_not_found_demotes(self):
        f = finding(first_evidence="calc.py:3 -- for i in range(len(items) + 1):",
                    evidence=["calc.py:3 -- for i in range(len(items) + 1):"])
        res = fm.merge([ret("correctness", f)], lambda n: True, self.repo)
        self.assertEqual(res["findings"], [])
        self.assertEqual(res["quotes_not_found"], 1)
        self.assertEqual(res["suppressed_findings"][0]["confidence"], 50)

    def test_same_family_agreement_does_not_promote(self):
        res = fm.merge([ret("correctness", finding()), ret("adversarial", finding())],
                       lambda n: False, self.repo)
        self.assertEqual(res["findings"][0]["confidence"], 75)
        self.assertEqual(res["findings"][0]["reviewers"], ["correctness", "adversarial"])

    def test_cross_family_agreement_promotes(self):
        res = fm.merge([ret("correctness", finding()), ret("adversarial", finding())],
                       lambda n: n == "adversarial", self.repo)
        self.assertEqual(res["findings"][0]["confidence"], 100)

    def test_host_read_capped_and_not_independent(self):
        res = fm.merge([ret("host", finding(confidence=100))], lambda n: True, self.repo)
        self.assertEqual(res["findings"], [])
        self.assertEqual(res["suppressed_findings"][0]["independent_reviewers"], [])

    def test_p0_at_50_survives(self):
        res = fm.merge([ret("security", finding(severity="P0", confidence=50))], lambda n: True)
        self.assertEqual(len(res["findings"]), 1)

    def test_malformed(self):
        res = fm.merge([{"reviewer": "x"}, ret("y", {"title": "bad"})], lambda n: True)
        self.assertEqual(res["malformed_returns"], 1)
        self.assertEqual(res["malformed_findings"], 1)

    def test_advisory_duplicate_keeps_blocker_actionable(self):
        # finding 3: an advisory P3 duplicate must not turn an actionable P1 advisory
        res = fm.merge([ret("correctness", finding()),
                        ret("adversarial", finding(severity="P3", autofix_class="advisory",
                                                   owner="human"))],
                       lambda n: True, self.repo)
        merged = res["findings"][0]
        self.assertEqual(merged["severity"], "P1")
        self.assertNotEqual(merged["autofix_class"], "advisory")
        self.assertEqual(merged["owner"], "downstream-resolver")

    def test_all_advisory_duplicates_stay_advisory(self):
        res = fm.merge([ret("correctness", finding(autofix_class="advisory")),
                        ret("adversarial", finding(severity="P3", autofix_class="advisory"))],
                       lambda n: True, self.repo)
        self.assertEqual(res["findings"][0]["autofix_class"], "advisory")

    def test_return_problems_names_bad_confidence(self):
        problems = fm.return_problems(ret("correctness", finding(confidence=80)))
        self.assertEqual(len(problems), 1)
        self.assertIn("confidence", problems[0])
        self.assertEqual(fm.return_problems(ret("correctness", finding())), [])
        self.assertTrue(fm.return_problems(None))

    def test_ellipsis_quote(self):
        self.assertTrue(fm.quote_found("calc.py:3 -- for i in range(...) - 1):", self.repo))
        self.assertIsNone(fm.quote_found("no location here", self.repo))
        self.assertIsNone(fm.quote_found("../outside.py:1 -- x", self.repo))


class Runs(unittest.TestCase):
    """End-to-end through the CLI, in a throwaway project and state home."""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        base = Path(self.tmp.name)
        self.project = base / "project"
        self.project.mkdir()
        (self.project / "plan.md").write_text("# Plan\n\nStep one: do it.\n", encoding="utf-8")
        self.env = dict(os.environ, STATE_OF_THE_ART_HOME=str(base / "home"),
                        XDG_CONFIG_HOME=str(base / "config"))
        self.env.pop("PRIOR_ART_HOME", None)
        cfg = base / "config" / "state-of-the-art"
        cfg.mkdir(parents=True)
        (cfg / "roles.md").write_text(ROLES, encoding="utf-8")

    def tearDown(self):
        self.tmp.cleanup()

    def cli(self, *args, stdin=None):
        p = subprocess.run([sys.executable, str(SCRIPT), *args], cwd=self.project, env=self.env,
                           input=stdin, capture_output=True, text=True, encoding="utf-8")
        out = json.loads(p.stdout) if p.stdout.strip().startswith("{") else p.stdout + p.stderr
        return p.returncode, out

    def record(self, name, target, *findings, model=None):
        data = ret(name, *findings, model=model or target.split("/", 1)[1])
        return self.cli("record", "--reviewer", name, "--target", target, "--stdin",
                        stdin="```json\n" + json.dumps(data) + "\n```")

    def state(self, run):
        return json.loads((Path(run) / "state.json").read_text(encoding="utf-8"))

    def doc_finding(self, sev="P1"):
        return finding(file="plan.md", line=3, severity=sev, title="Step one is not actionable",
                       first_evidence="plan.md:3 -- Step one: do it.",
                       evidence=["plan.md:3 -- Step one: do it."])

    def test_blocked_start_still_reviews_but_verdict_is_blocked(self):
        code, out = self.cli("start", "--kind", "code", "--target", "HEAD~1",
                             "--author", "gpt-6.3-astra", "--reviewers", "codex/gpt-6.1-terra")
        # the run still opens, so same-family reviewers can report findings
        self.assertEqual(code, 0)
        self.assertEqual(out["status"], "blocked")
        self.assertEqual(out["verdict_will_be"], "BLOCKED")
        self.record("correctness", "codex/gpt-6.1-terra", finding())
        self.cli("merge")
        code, out = self.cli("verdict")
        self.assertEqual(out["verdict"], "BLOCKED")

    def test_runs_live_outside_project(self):
        code, out = self.cli("start", "--kind", "code", "--target", "main",
                             "--author", "claude-opus-5-5")
        self.assertEqual(code, 0, out)
        self.assertTrue(out["run"].startswith(self.env["STATE_OF_THE_ART_HOME"]))
        self.assertEqual(list(self.project.iterdir()), [self.project / "plan.md"])
        self.assertIn(review.project_key(self.project), out["run"])

    def test_code_review_blocked_when_cross_family_fails(self):
        self.cli("start", "--kind", "code", "--target", "main", "--author", "claude-opus-5-5",
                 "--host-model", "claude-opus-5-5")
        self.record("correctness", "native/claude-opus-5-5")
        self.cli("record", "--reviewer", "adversarial", "--target", "codex/gpt-6.3-astra",
                 "--not-run", "model unavailable")
        self.cli("merge")
        code, out = self.cli("verdict")
        self.assertEqual(out["verdict"], "BLOCKED")

    def test_code_review_verdict(self):
        self.cli("start", "--kind", "code", "--target", "main", "--author", "claude-opus-5-5")
        self.record("correctness", "codex/gpt-6.3-astra", finding())
        code, out = self.cli("merge", "--repo", ".")
        self.assertTrue(out["coverage"]["cross_family_completed"])
        self.assertEqual(out["findings"][0]["key"], "r1-1")
        code, out = self.cli("verdict")
        self.assertEqual(out["verdict"], "Not ready")
        self.assertEqual(out["reviewers"][0]["family"], "openai")

    def test_record_warns_on_model_mismatch(self):
        self.cli("start", "--kind", "code", "--target", "main", "--author", "claude-opus-5-5")
        data = ret("correctness", model="claude-sonnet-5-5")
        code, out = self.cli("record", "--reviewer", "correctness", "--target", "codex/gpt-6.3-astra",
                             "--stdin", stdin=json.dumps(data))
        self.assertIn("warning", out)

    def test_bad_json_is_a_failed_reviewer(self):
        self.cli("start", "--kind", "code", "--target", "main", "--author", "claude-opus-5-5")
        code, out = self.cli("record", "--reviewer", "correctness", "--target", "codex/gpt-6.3-astra",
                             "--stdin", stdin="I could not finish.")
        self.assertEqual(out["status"], "failed")
        self.assertIn("retry once", out["next"])

    def test_document_converges_after_two_clean_rounds(self):
        self.cli("start", "--kind", "document", "--target", "plan.md", "--author", "claude-opus-5-5")
        # round 1: a blocker, fixed
        self.record("implementation-readiness", "codex/gpt-6.3-astra", self.doc_finding())
        self.cli("merge", "--repo", ".")
        code, st = self.cli("next")
        self.assertEqual(st["decision"], "resolve")
        self.cli("resolve", "--finding", "r1-1", "--as", "fix")
        code, st = self.cli("next")
        self.assertEqual(st["decision"], "continue")
        self.assertEqual(st["opened_round"], 2)
        # round 2: clean (only a nit)
        self.record("comprehension", "antigravity/gemini-4-neon", self.doc_finding("P3"))
        self.cli("merge")
        code, st = self.cli("next")
        self.assertEqual((st["clean"], st["consecutive_clean"], st["decision"]), (True, 1, "continue"))
        # round 3: clean
        self.record("comprehension", "antigravity/gemini-4-neon")
        self.cli("merge")
        code, st = self.cli("next")
        self.assertEqual(st["decision"], "converged")
        code, out = self.cli("verdict")
        self.assertEqual(out["verdict"], "Ready")

    def test_settled_finding_does_not_reopen_but_fixed_one_does(self):
        self.cli("start", "--kind", "document", "--target", "plan.md", "--author", "claude-opus-5-5")
        self.record("design-critic", "codex/gpt-6.3-astra", self.doc_finding(),
                    finding(file="plan.md", line=1, title="No alternatives", first_evidence="plan.md:1 -- # Plan"))
        code, merged = self.cli("merge", "--repo", ".")
        first = {f["title"]: f["key"] for f in merged["findings"]}
        self.cli("resolve", "--finding", first["Step one is not actionable"], "--as", "contest",
                 "--note", "decided in section 2")
        self.cli("resolve", "--finding", first["No alternatives"], "--as", "fix")
        self.cli("next")
        self.record("design-critic", "codex/gpt-6.3-astra", self.doc_finding())
        self.cli("merge")
        # r2-1 repeats the contested finding: marked as the same, it stays settled
        self.cli("resolve", "--finding", "r2-1", "--as", "contest",
                 "--same-as", first["Step one is not actionable"])
        code, st = self.cli("next")
        self.assertTrue(st["clean"], st)
        # round 3 repeats the fixed one: it reopens
        self.record("design-critic", "codex/gpt-6.3-astra",
                    finding(file="plan.md", line=1, title="No alternatives", first_evidence="plan.md:1 -- # Plan"))
        self.cli("merge")
        self.cli("resolve", "--finding", "r3-1", "--as", "fix", "--same-as", first["No alternatives"])
        code, st = self.cli("next")
        self.assertFalse(st["clean"])

    def test_report_only_stops_at_first_unclean_round(self):
        self.cli("start", "--kind", "document", "--target", "plan.md", "--author", "claude-opus-5-5",
                 "--report-only")
        self.record("comprehension", "codex/gpt-6.3-astra", self.doc_finding())
        self.cli("merge")
        code, st = self.cli("next")
        self.assertEqual(st["decision"], "stop")
        code, out = self.cli("verdict")
        self.assertEqual(out["verdict"], "Not ready")

    def test_cap_after_five_rounds(self):
        self.cli("start", "--kind", "document", "--target", "plan.md", "--author", "claude-opus-5-5")
        for n in range(1, 6):
            self.record("design-critic", "codex/gpt-6.3-astra", self.doc_finding())
            self.cli("merge")
            self.cli("resolve", "--finding", f"r{n}-1", "--as", "fix")
            code, st = self.cli("next")
        self.assertEqual(st["decision"], "cap")
        code, out = self.cli("verdict")
        self.assertEqual(out["verdict"], "Not ready")
        self.assertIn("cap", out["why"])

    def test_churn(self):
        self.cli("start", "--kind", "document", "--target", "plan.md", "--author", "claude-opus-5-5")
        self.record("design-critic", "codex/gpt-6.3-astra", self.doc_finding())
        self.cli("merge")
        self.cli("resolve", "--finding", "r1-1", "--as", "fix", "--churn")
        code, st = self.cli("next")
        self.assertEqual(st["decision"], "churn")

    # --- finding 1: identity and configured targets --------------------------

    def test_reported_model_of_author_family_does_not_count(self):
        self.cli("start", "--kind", "code", "--target", "main", "--author", "claude-opus-5-5")
        code, out = self.record("correctness", "codex/gpt-6.3-astra", model="claude-sonnet-5-5")
        self.assertIn("warning", out)
        self.assertFalse(out["cross_family"])
        self.cli("merge")
        code, out = self.cli("verdict")
        self.assertEqual(out["verdict"], "BLOCKED")

    def test_reported_model_that_matches_counts(self):
        self.cli("start", "--kind", "code", "--target", "main", "--author", "claude-opus-5-5")
        code, out = self.record("correctness", "codex/gpt-6.3-astra", model="GPT-6.3 Astra")
        self.assertTrue(out["cross_family"])

    def test_blocked_preflight_stays_blocked_with_unlisted_target(self):
        code, out = self.cli("start", "--kind", "code", "--target", "main",
                             "--author", "gpt-6.3-astra", "--reviewers", "codex/gpt-6.1-terra")
        self.assertEqual(out["status"], "blocked")
        code, out = self.record("correctness", "claudeAgent/claude-opus-5-5")
        self.assertNotEqual(code, 0)
        self.assertEqual(out["status"], "rejected")
        self.cli("merge")
        code, out = self.cli("verdict")
        self.assertEqual(out["verdict"], "BLOCKED")

    def test_unlisted_target_is_rejected_and_shown(self):
        self.cli("start", "--kind", "code", "--target", "main", "--author", "claude-opus-5-5")
        self.record("correctness", "codex/gpt-6.3-astra")
        code, out = self.record("adversarial", "antigravity/gemini-9-pro")
        self.assertEqual(out["status"], "rejected")
        code, out = self.cli("merge")
        self.assertIn("adversarial", out["coverage"]["not_run"])

    def test_host_model_is_a_configured_target(self):
        # a GPT-written change, no reviewers role: the session's own Claude model counts
        cfg = Path(self.env["XDG_CONFIG_HOME"]) / "state-of-the-art" / "roles.md"
        cfg.write_text("workers: claudeAgent_2/claude-sonnet-5-5\n", encoding="utf-8")
        code, out = self.cli("start", "--kind", "code", "--target", "HEAD~1",
                             "--author", "gpt-6.3-astra", "--host-model", "claude-opus-5-5")
        self.assertEqual(out["status"], "ok", out)
        self.record("correctness", "native/claude-opus-5-5")
        self.cli("merge")
        code, out = self.cli("verdict")
        self.assertEqual(out["verdict"], "Ready")

    # --- finding 2: invalid returns are failures, never clean ------------------

    def test_out_of_range_confidence_is_a_failed_reviewer(self):
        self.cli("start", "--kind", "document", "--target", "plan.md", "--author", "claude-opus-5-5")
        for n in (1, 2):
            code, out = self.record("implementation-readiness", "codex/gpt-6.3-astra",
                                    self.doc_finding() | {"confidence": 80})
            self.assertEqual(out["status"], "failed")
            self.assertIn("confidence", out["reason"])
            self.record("comprehension", "antigravity/gemini-4-neon")
            self.cli("merge")
            code, st = self.cli("next")
            self.assertFalse(st["clean"], st)
            self.assertEqual((st["decision"], st["consecutive_clean"]), ("continue", 0))

    def test_null_return_is_a_failed_reviewer(self):
        self.cli("start", "--kind", "code", "--target", "main", "--author", "claude-opus-5-5")
        code, out = self.cli("record", "--reviewer", "correctness", "--target", "codex/gpt-6.3-astra",
                             "--stdin", stdin="null")
        self.assertIsInstance(out, dict, out)
        self.assertEqual(out["status"], "failed")

    # --- finding 3: end to end -------------------------------------------------

    def test_advisory_duplicate_does_not_make_ready(self):
        self.cli("start", "--kind", "code", "--target", "main", "--author", "claude-opus-5-5")
        self.record("correctness", "codex/gpt-6.3-astra", finding())
        self.record("adversarial", "antigravity/gemini-4-neon",
                    finding(severity="P3", autofix_class="advisory"))
        self.cli("merge", "--repo", ".")
        code, out = self.cli("verdict")
        self.assertEqual(out["verdict"], "Not ready")

    # --- finding 5: merge is idempotent -----------------------------------------

    def test_second_merge_keeps_resolutions(self):
        self.cli("start", "--kind", "document", "--target", "plan.md", "--author", "claude-opus-5-5")
        self.record("design-critic", "codex/gpt-6.3-astra", self.doc_finding())
        self.cli("merge", "--repo", ".")
        self.cli("resolve", "--finding", "r1-1", "--as", "escalate")
        code, again = self.cli("merge", "--repo", ".")
        self.assertEqual(again["findings"][0]["resolution"], "escalate")
        self.cli("next")
        self.record("design-critic", "codex/gpt-6.3-astra")
        self.cli("merge")
        self.cli("next")
        self.record("design-critic", "codex/gpt-6.3-astra")
        self.cli("merge")
        self.cli("merge")
        code, st = self.cli("next")
        self.assertEqual(st["decision"], "converged")
        code, out = self.cli("verdict")
        self.assertEqual(out["verdict"], "Ready with fixes")
        self.assertIn("r1-1", out["why"])

    # --- finding 7: short record paths, failed saves are visible ---------------

    def test_record_file_name_is_short(self):
        code, out = self.cli("start", "--kind", "document", "--target", "plan.md",
                             "--author", "claude-opus-5-5")
        long_name = "implementation-readiness-" * 4
        self.record(long_name, "codex/gpt-6.3-astra")
        rec = self.state(out["run"])["rounds"][0]["records"][0]
        self.assertEqual(rec["status"], "completed")
        self.assertLessEqual(len(Path(rec["file"]).name), 32)
        self.assertLessEqual(len(Path(rec["file"]).relative_to(out["run"]).as_posix()), 40)

    def test_failed_save_shows_as_failed(self):
        code, out = self.cli("start", "--kind", "document", "--target", "plan.md",
                             "--author", "claude-opus-5-5")
        (Path(out["run"]) / "round-1").write_text("not a folder", encoding="utf-8")
        code, rec = self.record("implementation-readiness", "codex/gpt-6.3-astra")
        self.assertEqual(rec["status"], "failed", rec)
        self.record("comprehension", "antigravity/gemini-4-neon")
        code, merged = self.cli("merge")
        self.assertIn("implementation-readiness", merged["coverage"]["not_run"])
        code, st = self.cli("next")
        self.assertFalse(st["clean"])

    def test_missing_return_file_shows_as_failed_at_merge(self):
        code, out = self.cli("start", "--kind", "code", "--target", "main", "--author", "claude-opus-5-5")
        self.record("correctness", "codex/gpt-6.3-astra", finding())
        rec = self.state(out["run"])["rounds"][0]["records"][0]
        Path(rec["file"]).unlink()
        code, merged = self.cli("merge")
        self.assertIn("correctness", merged["coverage"]["not_run"])
        code, out = self.cli("verdict")
        self.assertEqual(out["verdict"], "BLOCKED")

    def test_not_run_reviewer_makes_round_unclean(self):
        self.cli("start", "--kind", "document", "--target", "plan.md", "--author", "claude-opus-5-5")
        self.record("comprehension", "codex/gpt-6.3-astra")
        self.cli("record", "--reviewer", "design-critic", "--target", "antigravity/gemini-4-neon",
                 "--not-run", "timed out twice")
        self.cli("merge")
        code, st = self.cli("next")
        self.assertFalse(st["clean"])
        self.assertIn("not run, failed or rejected: design-critic", st["why_not_clean"])


if __name__ == "__main__":
    unittest.main()
