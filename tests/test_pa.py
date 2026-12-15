"""Tests for pa.py. Run: python -m unittest discover -s tests -v"""
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[1] / "skills" / "research" / "scripts" / "pa.py"
sys.path.insert(0, str(SCRIPT.parent))
import pa  # noqa: E402

LONG = (
    "Outbox pattern writes the event to a table in the same transaction as the business data, "
    "then a relay publishes it. This avoids dual writes. "
) * 20


def clean_env(**extra):
    """The environment without the session ids of the agent running the tests."""
    env = {k: v for k, v in os.environ.items() if k not in pa.SESSION_ENV}
    env.update(extra)
    return env


def run(root, *args, stdin=None, env=None):
    p = subprocess.run(
        [sys.executable, str(SCRIPT), "--root", str(root), *args],
        input=stdin, capture_output=True, text=True, encoding="utf-8", env=env or clean_env(),
    )
    out = json.loads(p.stdout) if p.stdout.strip().startswith("{") else p.stdout
    return p.returncode, out, p.stderr


class CanonicalUrl(unittest.TestCase):
    def test_strips_noise(self):
        self.assertEqual(
            pa.canonical_url("https://www.Example.com/a/b/?utm_source=x&id=2#frag"),
            pa.canonical_url("http://example.com/a/b?id=2"),
        )

    def test_keeps_meaningful_query(self):
        self.assertNotEqual(pa.canonical_url("https://x.com/p?id=1"), pa.canonical_url("https://x.com/p?id=2"))


class Rounds(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        run(self.root, "start", "Outbox pattern")

    def tearDown(self):
        self.tmp.cleanup()

    def test_continues_while_new_results_arrive(self):
        _, out, _ = run(self.root, "round", "https://a.com/1", "https://b.com/2")
        self.assertEqual(out["decision"], "continue")
        self.assertEqual(out["new"], 2)

    def test_stops_on_saturation_after_min_rounds(self):
        urls = [f"https://site{i}.com/p" for i in range(10)]
        for lane in ("libraries", "oss", "products"):
            run(self.root, "round", *urls, "--lane", lane)
        run(self.root, "round", *urls[:9], "https://new.com/x", "--lane", "build")  # 10% new -> stale
        _, out, _ = run(self.root, "round", *urls, "--lane", "discussion")  # 0% new -> stale 2, all lanes done
        self.assertEqual(out["decision"], "stop")
        self.assertIn("saturated", out["reason"])

    def test_missing_lanes_block_saturation(self):
        urls = [f"https://site{i}.com/p" for i in range(10)]
        for _ in range(4):
            _, out, _ = run(self.root, "round", *urls, "--lane", "libraries")
        self.assertEqual(out["decision"], "continue")
        self.assertIn("build", out["lanes_missing"])

    def test_candidate_novelty_drives_saturation(self):
        # every round brings new URLs (different lanes), but candidate names stop changing
        lanes = ["libraries", "oss", "products", "build", "discussion"]
        found = ["Novu; Knock", "Courier", "novu", "knock,Courier", "Novu"]
        for i, (lane, f) in enumerate(zip(lanes, found)):
            _, out, _ = run(self.root, "round", f"https://r{i}.com/a", f"https://r{i}.com/b", "--lane", lane, "--found", f)
        self.assertEqual(out["decision"], "stop")
        self.assertIn("saturated", out["reason"])

    def test_new_candidates_keep_going(self):
        lanes = ["libraries", "oss", "products", "build", "discussion"]
        for i, lane in enumerate(lanes):
            _, out, _ = run(self.root, "round", f"https://r{i}.com/a", "--lane", lane, "--found", f"tool{i}")
        self.assertEqual(out["decision"], "continue")
        self.assertEqual(out["new_candidates"], ["tool4"])

    def test_no_stop_before_min_rounds(self):
        urls = [f"https://site{i}.com/p" for i in range(5)]
        run(self.root, "round", *urls)
        _, out, _ = run(self.root, "round", *urls)
        self.assertEqual(out["decision"], "continue")

    def test_round_budget(self):
        for i in range(8):
            _, out, _ = run(self.root, "round", f"https://u{i}.com/a", f"https://v{i}.com/b")
        self.assertEqual(out["decision"], "stop")
        self.assertIn("budget", out["reason"])


class QuickMode(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        run(self.root, "start", "Pick a queue", "--mode", "quick")

    def tearDown(self):
        self.tmp.cleanup()

    def test_two_lanes_are_enough(self):
        run(self.root, "round", "https://a.com/1", "--lane", "libraries", "--found", "BullMQ")
        _, out, _ = run(self.root, "round", "https://b.com/2", "--lane", "discussion", "--found", "BullMQ")
        self.assertEqual(out["lanes_missing"], [])

    def test_one_lane_is_not(self):
        _, out, _ = run(self.root, "round", "https://a.com/1", "--lane", "libraries")
        self.assertIn("discussion", out["lanes_missing"])

    def test_fourth_round_is_refused(self):
        for i in range(3):
            run(self.root, "round", f"https://u{i}.com/a", "--lane", "oss")
        code, _, err = run(self.root, "round", "https://u9.com/a", "--lane", "discussion")
        self.assertNotEqual(code, 0)
        self.assertIn("budget already used", err)

    def test_stops_after_three_rounds(self):
        for i in range(3):
            _, out, _ = run(self.root, "round", f"https://u{i}.com/a", "--lane", "libraries", "--found", f"tool{i}")
        self.assertEqual(out["decision"], "stop")
        self.assertIn("budget", out["reason"])


class Sources(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        run(self.root, "start", "Outbox pattern")

    def tearDown(self):
        self.tmp.cleanup()

    def test_snippet_warning(self):
        _, out, _ = run(self.root, "source", "https://a.com/x", stdin="short text")
        self.assertFalse(out["full_read"])
        self.assertIn("warning", out)

    def test_near_duplicate_grouped(self):
        run(self.root, "source", "https://a.com/x", stdin=LONG)
        _, out, _ = run(self.root, "source", "https://syndicated.com/copy", stdin=LONG + " Republished.")
        self.assertEqual(out["group"], "S1")
        self.assertIn("same_source_as", out)

    def test_same_canonical_url_grouped(self):
        run(self.root, "source", "https://www.a.com/x/?utm_source=t", stdin=LONG)
        _, out, _ = run(self.root, "source", "http://a.com/x", stdin="Different body entirely. " * 100)
        self.assertEqual(out["group"], "S1")

    def test_distinct_sources_separate(self):
        run(self.root, "source", "https://a.com/x", stdin=LONG)
        _, out, _ = run(self.root, "source", "https://b.com/y", stdin="Change data capture reads the database log. " * 60)
        self.assertEqual(out["group"], "S2")


class ReportAndGate(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        run(self.root, "start", "Outbox pattern")
        self.d = self.root / "research" / "outbox-pattern"
        bodies = [
            LONG,
            "Change data capture with Debezium tails the write-ahead log and emits 3 events per row. " * 30,
            "Transactional messaging in Kafka uses idempotent producers to avoid duplicates. " * 30,
            "Polling publishers query the outbox table every 500 ms and mark rows as sent. " * 30,
            "Listen/notify in Postgres can wake the relay but loses messages when nobody listens. " * 30,
        ]
        for i, b in enumerate(bodies):
            run(self.root, "source", f"https://s{i}.com/doc", stdin=b)
        for lane in ("libraries", "oss", "products", "build", "discussion"):
            run(self.root, "round", "https://s0.com/doc", "https://s1.com/doc", "--lane", lane)
        (self.d / "brief.md").write_text("# Brief\n", encoding="utf-8")
        (self.d / "candidates.md").write_text("# Candidates\n", encoding="utf-8")

    def tearDown(self):
        self.tmp.cleanup()

    def write_report(self, findings):
        (self.d / "report.md").write_text(
            "# Report\n\n## Summary\nx\n\n## Findings\n" + findings
            + "\n\n## Counter-evidence and risks\n- [inference] polling adds latency\n\n## Decision\nAdopt outbox.\n\n"
            "## Not verified\n- throughput numbers\n",
            encoding="utf-8",
        )

    def test_gate_fails_on_an_empty_report(self):
        (self.d / "report.md").write_text("# Report\n\n## Risks\n\n## Decision\n\n", encoding="utf-8")
        _, out, _ = run(self.root, "gate")
        self.assertFalse(out["pass"])
        problems = " ".join(out["problems"])
        self.assertIn("no cited findings", problems)
        self.assertIn("decision section is empty", problems)

    def test_gate_fails_on_missing_lane(self):
        state = json.loads((self.d / "run.json").read_text(encoding="utf-8"))
        state["rounds"] = [r for r in state["rounds"] if r["lane"] != "build"]
        (self.d / "run.json").write_text(json.dumps(state), encoding="utf-8")
        self.write_report("- Outbox rows are polled [S1]\n")
        code, out, _ = run(self.root, "gate")
        self.assertEqual(code, 1)
        self.assertTrue(any("build" in p for p in out["problems"]))

    def test_gate_fails_when_found_candidate_is_dropped_silently(self):
        run(self.root, "round", "https://x.com/a", "--lane", "oss", "--found", "garrytan/gstack, Debezium")
        (self.d / "candidates.md").write_text("# Candidates\n| Debezium | fit |\n", encoding="utf-8")
        self.write_report("- Outbox rows are polled [S1]\n")
        code, out, _ = run(self.root, "gate")
        self.assertEqual(code, 1)
        self.assertTrue(any("gstack" in p for p in out["problems"]))
        (self.d / "candidates.md").write_text("# Candidates\n| Debezium | fit |\n| gstack | dropped: no web research |\n", encoding="utf-8")
        code, out, _ = run(self.root, "gate")
        self.assertEqual(code, 0, out)

    def test_clean_report_passes(self):
        self.write_report(
            '- Outbox avoids dual writes [S1]\n'
            '- Debezium emits 3 events per row [S2]\n'
            '- Relays poll every 500 ms [S4]\n'
            '- Kafka says "uses idempotent producers to avoid duplicates" [S3]\n'
        )
        code, out, _ = run(self.root, "gate")
        self.assertEqual(code, 0, out)
        self.assertTrue(out["pass"])

    def test_uncited_claim_fails(self):
        self.write_report("- Outbox is the industry standard\n")
        code, out, _ = run(self.root, "gate")
        self.assertEqual(code, 1)
        self.assertTrue(any("without citation" in p for p in out["problems"]))

    def test_inference_tag_allowed(self):
        self.write_report("- [inference] outbox fits our stack\n- Outbox avoids dual writes [S1]\n")
        code, out, _ = run(self.root, "gate")
        self.assertEqual(code, 0, out)

    def test_fabricated_quote_fails(self):
        self.write_report('- Kafka says "exactly once delivery is guaranteed for all consumers" [S3]\n')
        _, out, _ = run(self.root, "gate")
        self.assertTrue(any("quote not found" in p for p in out["problems"]))

    def test_unknown_source_fails(self):
        self.write_report("- Something [S9]\n")
        _, out, _ = run(self.root, "gate")
        self.assertTrue(any("unknown source" in p for p in out["problems"]))

    def test_false_consensus_fails(self):
        self.write_report("- There is consensus that outbox avoids dual writes [S1]\n")
        _, out, _ = run(self.root, "gate")
        self.assertTrue(any("consensus" in p for p in out["problems"]))

    def test_number_mismatch_is_warning(self):
        self.write_report("- Debezium emits 7 events per row [S2]\n- Relays poll every 250 ms [S4]\n")
        code, out, _ = run(self.root, "gate")
        self.assertEqual(code, 0, out)
        self.assertTrue(any("250" in w for w in out["warnings"]))

    def test_missing_counter_section_fails(self):
        (self.d / "report.md").write_text("# R\n## Findings\n- Outbox avoids dual writes [S1]\n## Decision\nok\n", encoding="utf-8")
        _, out, _ = run(self.root, "gate")
        self.assertTrue(any("counter-evidence" in p for p in out["problems"]))

    def test_finish_clears_active(self):
        self.write_report("- Outbox avoids dual writes [S1]\n")
        code, out, _ = run(self.root, "finish")
        self.assertEqual(code, 0, out)
        self.assertEqual(out["status"], "complete")
        self.assertFalse((self.root / "research" / ".active").exists())


class Hook(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)

    def tearDown(self):
        self.tmp.cleanup()

    def hook(self, agy=False, session=None):
        if agy:  # Antigravity payload: camelCase common fields
            payload = {"cwd": str(self.root), "conversationId": "c1", "hookEventName": "Stop",
                       "continuationActive": False, "terminationReason": "NO_TOOL_CALL"}
        else:
            payload = {"cwd": str(self.root), "hook_event_name": "Stop", "stop_hook_active": False}
            if session:
                payload["session_id"] = session
        p = subprocess.run([sys.executable, str(SCRIPT), "hook"], input=json.dumps(payload),
                           capture_output=True, text=True, env=clean_env())
        return p.returncode, p.stdout

    def test_another_session_is_not_held_back(self):
        run(self.root, "start", "Outbox pattern", env=clean_env(STATE_OF_THE_ART_SESSION="owner"))
        self.assertEqual(self.hook(session="someone-else"), (0, ""))
        self.assertEqual(json.loads(self.hook(session="owner")[1])["decision"], "block")

    def test_run_without_a_session_belongs_to_the_first_session_that_stops(self):
        run(self.root, "start", "Outbox pattern")
        self.assertEqual(json.loads(self.hook(session="first")[1])["decision"], "block")
        self.assertEqual(self.hook(session="second"), (0, ""))
        self.assertEqual(json.loads(self.hook(session="first")[1])["decision"], "block")

    def test_silent_without_active_run(self):
        code, out = self.hook()
        self.assertEqual((code, out), (0, ""))

    def test_blocks_then_releases_after_cap(self):
        run(self.root, "start", "Outbox pattern")
        outs = [json.loads(self.hook()[1]) for _ in range(pa.MAX_HOOK_BLOCKS + 1)]
        for o in outs[:-1]:
            self.assertEqual(o["decision"], "block")
        self.assertEqual(set(outs[-1]), {"systemMessage"})  # Codex rejects unknown Stop output fields
        self.assertIn("INCOMPLETE", outs[-1]["systemMessage"])

    def test_antigravity_always_gets_json(self):
        code, out = self.hook(agy=True)
        self.assertEqual((code, json.loads(out)), (0, {}))

    def test_antigravity_continue_then_one_release_then_allow(self):
        run(self.root, "start", "Outbox pattern")
        outs = [json.loads(self.hook(agy=True)[1]) for _ in range(pa.MAX_HOOK_BLOCKS + 2)]
        for o in outs[:pa.MAX_HOOK_BLOCKS]:
            self.assertEqual(o["decision"], "continue")
        self.assertIn("INCOMPLETE", outs[pa.MAX_HOOK_BLOCKS]["reason"])
        self.assertEqual(outs[-1], {})


if __name__ == "__main__":
    unittest.main()


# ---------------------------------------------------------------- search lanes (Exa mocked)

import contextlib  # noqa: E402
import io  # noqa: E402
from unittest import mock  # noqa: E402

import lanes  # noqa: E402

FAKE_SEARCH = {
    "results": [
        {"url": "https://github.com/acme/flow", "title": "acme/flow", "highlights": ["Durable workflow engine"]},
        {"url": "https://github.com/acme/flow/blob/main/docs/vs.md", "title": "flow vs others",
         "highlights": ["durable workflow comparison"]},
        {"url": "https://github.com/someone/awesome-flows", "title": "awesome durable workflow list", "highlights": []},
        {"url": "https://github.com/acme/flow/issues/12", "title": "workflow stuck", "highlights": ["durable"]},
        {"url": "https://news.ycombinator.com/item?id=123", "title": "Ask HN: durable workflow engines?",
         "highlights": []},
        {"url": "https://news.ycombinator.com/item?id=999", "title": "Ask HN: Who is hiring? (December 2026)",
         "highlights": ["durable workflow engine team"]},
        {"url": "https://example.com/cats", "title": "Cat pictures", "highlights": ["cute cats"]},
        {"url": "https://github.com/acme/flow/commit/abc123", "title": "durable workflow engine fix", "highlights": []},
    ],
    "costDollars": {"total": 0.007},
}


def call(root, *argv):
    buf = io.StringIO()
    code = 0
    with contextlib.redirect_stdout(buf):
        try:
            pa.main(["--root", str(root), *argv])
        except SystemExit as e:
            code = e.code if isinstance(e.code, int) else 1
    return code, json.loads(buf.getvalue())


class Lanes(unittest.TestCase):
    def test_repo_urls(self):
        self.assertEqual(lanes.github_repo("https://github.com/a/b"), "a/b")
        self.assertEqual(lanes.github_repo("https://github.com/a/b/blob/main/x.md"), "a/b")
        self.assertEqual(lanes.github_repo("https://www.github.com/a/b.git"), "a/b")
        self.assertIsNone(lanes.github_repo("https://github.com/a/b/issues/3"))
        self.assertIsNone(lanes.github_repo("https://github.com/topics/workflow"))
        self.assertIsNone(lanes.github_repo("https://gitlab.com/a/b"))

    def test_hn_item(self):
        self.assertEqual(lanes.hn_item("https://news.ycombinator.com/item?id=42"), "42")
        self.assertIsNone(lanes.hn_item("https://example.com/item?id=42"))

    def test_overlap_ignores_stopwords(self):
        self.assertEqual(lanes.overlap("best open source durable workflow engine", "Durable workflow engine"), 1.0)
        self.assertLess(lanes.overlap("durable workflow engine", "Cat pictures"), lanes.MIN_OVERLAP)

    def test_lane_presets(self):
        with mock.patch.object(lanes, "_exa", return_value={"results": []}) as exa:
            lanes.exa_search("q", "oss")
            self.assertIn("github.com", exa.call_args[0][1]["includeDomains"])
            lanes.exa_search("q", "discussion")
            self.assertIn("news.ycombinator.com", exa.call_args[0][1]["includeDomains"])
            self.assertNotIn("startPublishedDate", exa.call_args[0][1])
            lanes.exa_search("q", "discussion", time_range="year")
            self.assertIn("startPublishedDate", exa.call_args[0][1])
            lanes.exa_search("q", "products")
            self.assertNotIn("includeDomains", exa.call_args[0][1])
            lanes.exa_similar("https://github.com/a/b", "oss")
            self.assertEqual(exa.call_args[0][0], "/findSimilar")

    def test_missing_key_is_a_lane_error(self):
        with mock.patch.object(lanes, "exa_key", return_value=None):
            with self.assertRaises(lanes.LaneError):
                lanes.exa_search("q", "oss")

    def test_run_search_drops_off_topic_and_enriches(self):
        with mock.patch.object(lanes, "_exa", return_value=FAKE_SEARCH), \
             mock.patch.object(lanes, "github_health", return_value={"stars": 10}), \
             mock.patch.object(lanes, "hn_signal", return_value={"points": 50}):
            res = lanes.run_search("durable workflow engine", "oss")
        self.assertEqual([d["url"] for d in res["dropped"]],
                         ["https://news.ycombinator.com/item?id=999", "https://example.com/cats",
                          "https://github.com/acme/flow/commit/abc123"])
        self.assertEqual(res["repos"], ["acme/flow", "someone/awesome-flows"])
        self.assertEqual(res["results"][0]["health"], {"stars": 10})
        self.assertEqual(res["results"][4]["hn"], {"points": 50})
        self.assertEqual(res["cost_usd"], 0.007)


class SearchCommand(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        call(self.root, "start", "Durable flows")
        self.patches = [
            mock.patch.object(lanes, "_exa", return_value=FAKE_SEARCH),
            mock.patch.object(lanes, "github_health", return_value={"stars": 10}),
            mock.patch.object(lanes, "hn_signal", return_value={"points": 5}),
        ]
        for p in self.patches:
            p.start()

    def tearDown(self):
        for p in self.patches:
            p.stop()
        self.tmp.cleanup()

    def state(self):
        return json.loads((self.root / "research" / "durable-flows" / "run.json").read_text(encoding="utf-8"))

    def test_round_logs_the_pending_search(self):
        code, out = call(self.root, "search", "durable workflow engine", "--lane", "oss")
        self.assertEqual(code, 0)
        self.assertEqual(len(out["results"]), 5)
        _, out = call(self.root, "round", "--found", "Temporal")
        self.assertEqual(out["results"], 5)
        self.assertEqual(out["new_candidates"], ["Temporal", "acme/flow"])  # awesome lists are sources, not candidates
        self.assertNotIn("oss", out["lanes_missing"])
        state = self.state()
        self.assertNotIn("pending_search", state)
        self.assertEqual(state["rounds"][0]["queries"], ["durable workflow engine"])
        self.assertTrue((self.root / "research" / "durable-flows" / "searches" / "1.json").exists())

    def test_similar_keeps_everything_exa_ranks(self):
        code, out = call(self.root, "similar", "https://github.com/acme/flow")
        self.assertEqual(code, 0)
        self.assertEqual(len(out["results"]), 6)  # only the hiring thread is dropped
        _, out = call(self.root, "round")
        self.assertNotIn("oss", out["lanes_missing"])

    def test_gate_requires_found_repos_in_candidates(self):
        call(self.root, "search", "durable workflow", "--lane", "oss")
        call(self.root, "round")
        (self.root / "research" / "durable-flows" / "candidates.md").write_text("| Temporal |\n", encoding="utf-8")
        _, out = call(self.root, "gate")
        self.assertTrue(any("acme/flow" in p for p in out["problems"]))

    def test_search_failure_points_to_fallback(self):
        with mock.patch.object(lanes, "_exa", side_effect=lanes.LaneError("HTTP 402")):
            code, out = call(self.root, "search", "q", "--lane", "oss")
        self.assertEqual(code, 2)
        self.assertIn("402", out["error"])
        self.assertIn("round", out["fallback"])
        self.assertNotIn("pending_search", self.state())

    def test_read_registers_full_source_with_kind(self):
        page = {"url": "https://github.com/acme/flow", "title": "acme/flow", "text": LONG}
        with mock.patch.object(lanes, "exa_contents", return_value=page):
            code, out = call(self.root, "read", "https://github.com/acme/flow")
        self.assertEqual(code, 0)
        self.assertTrue(out["full_read"])
        self.assertEqual(out["health"], {"stars": 10})
        self.assertEqual(self.state()["sources"]["S1"]["kind"], "code")
        with mock.patch.object(lanes, "exa_contents", return_value={"text": LONG + " hn"}):
            call(self.root, "read", "https://news.ycombinator.com/item?id=5")
        self.assertEqual(self.state()["sources"]["S2"]["kind"], "discussion")


# ---------------------------------------------------------------- run files stay out of the project

import os  # noqa: E402


class DefaultRoot(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        base = Path(self.tmp.name)
        self.project, self.home = base / "project", base / "home"
        self.project.mkdir()
        self.env = {**os.environ, "STATE_OF_THE_ART_HOME": str(self.home)}

    def tearDown(self):
        self.tmp.cleanup()

    def pa(self, *argv, stdin=None):
        p = subprocess.run([sys.executable, str(SCRIPT), *argv], input=stdin, capture_output=True, text=True,
                           encoding="utf-8", cwd=self.project, env=self.env)
        return p.returncode, p.stdout

    def test_start_writes_nothing_in_the_project(self):
        _, out = self.pa("start", "Outbox pattern")
        run_dir = Path(json.loads(out)["run_dir"])
        self.assertEqual(list(self.project.iterdir()), [])
        self.assertTrue((run_dir / "run.json").exists())
        self.assertEqual(run_dir.parents[1], self.home / "runs")

    def test_old_home_variable_still_works(self):
        self.env = {k: v for k, v in self.env.items() if k != "STATE_OF_THE_ART_HOME"}
        self.env["PRIOR_ART_HOME"] = str(self.home)
        _, out = self.pa("start", "Outbox pattern")
        self.assertEqual(Path(json.loads(out)["run_dir"]).parents[1], self.home / "runs")

    def test_hook_finds_the_run_outside_the_project(self):
        self.pa("start", "Outbox pattern")
        payload = json.dumps({"cwd": str(self.project), "hook_event_name": "Stop"})
        _, out = self.pa("hook", stdin=payload)
        self.assertEqual(json.loads(out)["decision"], "block")

    def test_root_flag_still_saves_in_the_project(self):
        self.pa("--root", str(self.project), "start", "Outbox pattern")
        self.assertTrue((self.project / "research" / "outbox-pattern" / "run.json").exists())


# ---------------------------------------------------------------- variants of a named tool (GitHub mocked)

def _gh_repo(name, stars, created="2026-01-01T00:00:00Z", pushed="2026-06-01T00:00:00Z", desc=""):
    return {"full_name": name, "html_url": f"https://github.com/{name}", "stargazers_count": stars,
            "created_at": created, "pushed_at": pushed, "description": desc}


class Variants(unittest.TestCase):
    def fake_api(self, path):
        if path.startswith("search/repositories"):
            if "t3" in path:
                return {"items": [_gh_repo("chhoumann/t3-pstack", 40, desc="pstack for T3 Code")]}
            return {"items": [_gh_repo("someone/pstack-claude", 90), _gh_repo("chhoumann/t3-pstack", 40)]}
        if path.startswith("repos/cursor/plugins/forks"):
            return [_gh_repo("a/plugins", 5),  # pushed after forking: changed
                    _gh_repo("b/plugins", 9, created="2026-07-01T00:00:00Z", pushed="2026-06-01T00:00:00Z")]
        raise AssertionError(path)

    def test_host_matches_first_and_unchanged_forks_dropped(self):
        with mock.patch.object(lanes, "_github_api", side_effect=self.fake_api):
            res = lanes.find_variants("pstack", repo="cursor/plugins", host="t3")
        self.assertEqual(res["repos"], ["chhoumann/t3-pstack", "someone/pstack-claude", "a/plugins"])
        self.assertIn("fork of cursor/plugins", res["results"][2]["relation"])
        self.assertIn("1 forks", res["dropped"][0]["why"])

    def test_round_logs_variants_as_candidates(self):
        with tempfile.TemporaryDirectory() as tmp:
            call(tmp, "start", "pstack for t3")
            with mock.patch.object(lanes, "_github_api", side_effect=self.fake_api):
                code, _ = call(tmp, "variants", "pstack", "--repo", "https://github.com/cursor/plugins", "--host", "t3")
            self.assertEqual(code, 0)
            _, out = call(tmp, "round")
        self.assertIn("chhoumann/t3-pstack", out["new_candidates"])
        self.assertNotIn("oss", out["lanes_missing"])
