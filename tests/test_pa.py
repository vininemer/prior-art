"""Tests for pa.py. Run: python -m unittest discover -s tests -v"""
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[1] / "skills" / "prior-art" / "scripts" / "pa.py"
sys.path.insert(0, str(SCRIPT.parent))
import pa  # noqa: E402

LONG = (
    "Outbox pattern writes the event to a table in the same transaction as the business data, "
    "then a relay publishes it. This avoids dual writes. "
) * 20


def run(root, *args, stdin=None):
    p = subprocess.run(
        [sys.executable, str(SCRIPT), "--root", str(root), *args],
        input=stdin, capture_output=True, text=True, encoding="utf-8",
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

    def hook(self, agy=False):
        if agy:  # Antigravity payload: camelCase common fields
            payload = json.dumps({"cwd": str(self.root), "conversationId": "c1", "hookEventName": "Stop",
                                  "continuationActive": False, "terminationReason": "NO_TOOL_CALL"})
        else:
            payload = json.dumps({"cwd": str(self.root), "hook_event_name": "Stop", "stop_hook_active": False})
        p = subprocess.run([sys.executable, str(SCRIPT), "hook"], input=payload, capture_output=True, text=True)
        return p.returncode, p.stdout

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
