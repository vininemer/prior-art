"""Tests for the learn piece (skills/learn/scripts). Run: python -m unittest discover -s tests -v"""
import base64
import io
import json
import os
import shutil
import subprocess
import sys
import tempfile
import time
import unittest
from pathlib import Path
from unittest import mock

SCRIPTS = Path(__file__).resolve().parents[1] / "skills" / "learn" / "scripts"
SCRIPT = SCRIPTS / "learn.py"
sys.path.insert(0, str(SCRIPTS))
import learn  # noqa: E402
import redact  # noqa: E402
import validate  # noqa: E402

GOOD_BODY = """---
name: {name}
description: Use when a deploy with the release CLI fails on a missing --env flag.
---

# {name}

Always pass `--env` to the release CLI; without it the deploy aborts.
"""

# Test secrets are built from pieces at run time, so the privacy test finds nothing in this file.
FAKE_PASSWORD = "p@" + "ss:w0rd" + "!#Zq9"
FAKE_TOKEN = "Zq8" + "Lm4Rt7" + "Xw2Vb6Np3Kd"


def make_link(link: Path, target: Path) -> bool:
    """A directory symlink, or a junction on Windows when symlinks need rights we do not have."""
    try:
        os.symlink(target, link, target_is_directory=True)
        return True
    except (OSError, NotImplementedError):
        pass
    if os.name == "nt":
        subprocess.run(["cmd", "/c", "mklink", "/J", str(link), str(target)], capture_output=True)
        return link.exists()
    return False


class Base(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        t = Path(self.tmp.name)
        self.state = t / "state"
        self.project = t / "project"
        self.project.mkdir()
        self.pub = [t / "agentA" / "skills", t / "agentB" / "skills"]
        for d in self.pub:
            d.mkdir(parents=True)
        self.env = {**os.environ, "STATE_OF_THE_ART_HOME": str(self.state),
                    "STATE_OF_THE_ART_LEARN_PUBLISH": os.pathsep.join(str(d) for d in self.pub),
                    "STATE_OF_THE_ART_LEARN_EVERY_N": "3"}
        self.env.pop(learn.CHILD_ENV, None)
        self.env.pop("CLAUDE_PROJECT_DIR", None)
        self.env.pop("STATE_OF_THE_ART_LEARN", None)
        self.patch = mock.patch.dict(os.environ, self.env, clear=True)
        self.patch.start()

    def tearDown(self):
        self.patch.stop()
        self.tmp.cleanup()

    def run_cli(self, *args, stdin=None):
        p = subprocess.run([sys.executable, str(SCRIPT), *args], input=stdin, capture_output=True, text=True,
                           encoding="utf-8", cwd=str(self.project), env=self.env)
        out = p.stdout
        try:
            out = json.loads(p.stdout)
        except ValueError:
            pass
        return p.returncode, out

    def hook(self, payload):
        return self.run_cli("hook", stdin=json.dumps(payload))

    def claude_call(self, tool="Bash", command="ls", response="ok", error=None, session="s1"):
        p = {"session_id": session, "transcript_path": str(self.transcript), "cwd": str(self.project),
             "hook_event_name": "PostToolUseFailure" if error else "PostToolUse", "tool_name": tool,
             "tool_input": {"command": command}, "tool_use_id": "t1"}
        if error:
            p["error"] = error
        else:
            p["tool_response"] = response
        return p

    @property
    def transcript(self):
        t = Path(self.tmp.name) / "transcript.jsonl"
        if not t.exists():
            t.write_text(json.dumps({"type": "user", "message": {"content":
                         "nao use o deploy sem --env, isso sempre quebra a release de producao"}}) + "\n",
                         encoding="utf-8")
        return t

    def say(self, text):
        with open(self.transcript, "a", encoding="utf-8") as f:
            f.write(json.dumps({"type": "user", "message": {"content": text}}) + "\n")

    def stop(self, session="s1"):
        return self.hook({"session_id": session, "transcript_path": str(self.transcript), "cwd": str(self.project),
                          "hook_event_name": "Stop", "stop_hook_active": False})

    def episode_with_failures(self, n=3, command="release deploy prod"):
        for _ in range(n):
            self.hook(self.claude_call(command=command, error="Exit code 1\nError: missing --env flag (line 42)"))
        self.stop()
        eps = learn._episodes()
        self.assertTrue(eps)
        return eps[-1]

    def captured(self, session="s1"):
        return (learn.capture_dir(self.project) / f"{session}.jsonl").read_text(encoding="utf-8")

    def own_skill(self, name, body=None):
        d = learn.skills_dir() / name
        d.mkdir(parents=True)
        (d / "SKILL.md").write_text(body or GOOD_BODY.format(name=name), encoding="utf-8")
        (d / ".sidecar.json").write_text(json.dumps({"created_by": learn.OWNER, "use": 0, "view": 0}), encoding="utf-8")
        return d


class Capture(Base):
    def test_claude_post_tool_use_is_silent_and_recorded(self):
        code, out = self.hook(self.claude_call(command="cat notes.txt", response="hello"))
        self.assertEqual((code, out), (0, ""))
        rec = json.loads(self.captured().splitlines()[0])
        self.assertEqual((rec["agent"], rec["tool"], rec["ok"], rec["target"]), ("claude", "Bash", True, "cat notes.txt"))
        self.assertNotIn("hello", json.dumps(rec))  # tool output is never kept

    def test_antigravity_gets_empty_json_and_failure_signature(self):
        code, out = self.hook({"conversationId": "c-1", "hookEventName": "PostToolUse", "cwd": str(self.project),
                               "workspacePaths": [str(self.project)], "transcriptPath": "",
                               "toolCall": {"id": "x", "name": "run_command", "args": {"CommandLine": "npm test"}},
                               "result": "", "error": "exit status 1"})
        self.assertEqual((code, out), (0, {}))
        rec = json.loads(self.captured("c-1"))
        self.assertEqual((rec["agent"], rec["target"], rec["exit"]), ("antigravity", "npm test", 1))
        self.assertFalse(rec["ok"])
        self.assertTrue(rec["sig"])

    def test_codex_payload_and_exit_code_in_response(self):
        self.hook({"session_id": "cx", "turn_id": "t", "transcript_path": None, "cwd": str(self.project),
                   "hook_event_name": "PostToolUse", "model": "gpt", "permission_mode": "default",
                   "tool_name": "shell", "tool_input": {"command": ["pytest"]}, "tool_use_id": "u",
                   "tool_response": {"exit_code": 2, "stderr": "boom"}})
        rec = json.loads(self.captured("cx"))
        self.assertEqual((rec["agent"], rec["ok"], rec["exit"]), ("codex", False, 2))

    def test_secrets_are_redacted_before_disk(self):
        self.hook(self.claude_call(command="curl -H 'Authorization: Bearer " + FAKE_TOKEN + "' x"))
        self.assertNotIn(FAKE_TOKEN, self.captured())

    def test_credentials_never_reach_disk(self):
        """Finding 1: a password with punctuation, a Basic header and unlabelled secrets in free output."""
        basic = base64.b64encode(("admin:" + FAKE_PASSWORD).encode()).decode()
        calls = [
            self.claude_call(command="mysql -u admin --password='" + FAKE_PASSWORD + "' -e 'UPDATE orders SET paid=1'"),
            self.claude_call(command='curl -H "Authorization: Basic ' + basic + '" https://admin:' + FAKE_PASSWORD
                             + "@db.internal/x"),
            self.claude_call(command="cat .env", response={"stdout": "the new key is " + FAKE_TOKEN + "\nDB=" + FAKE_PASSWORD}),
            self.claude_call(command="login", error="login failed: admin " + FAKE_PASSWORD + " rejected, try " + FAKE_TOKEN),
            {"conversationId": "c-2", "hookEventName": "PostToolUse", "cwd": str(self.project),
             "toolCall": {"id": "y", "name": "run_command", "args": {"CommandLine": "echo " + FAKE_PASSWORD}},
             "result": "Authorization: Basic " + basic, "error": "denied for " + FAKE_TOKEN},
        ]
        for c in calls:
            self.hook(c)
        text = self.captured() + self.captured("c-2")
        for secret in (FAKE_PASSWORD, FAKE_TOKEN, basic, "w0rd", "new key is", "Lm4Rt7"):
            self.assertNotIn(secret, text)
        self.assertIn("mysql", text)  # the command is still recognizable

    def test_child_session_captures_nothing(self):
        self.env[learn.CHILD_ENV] = "1"
        self.hook(self.claude_call())
        self.assertFalse((learn.capture_dir(self.project) / "s1.jsonl").exists())

    def test_broken_payload_never_fails(self):
        for raw in ("not json", "[" * 50000 + "]" * 50000, '{"hook_event_name": "PostToolUse", "tool_name": 5}'):
            p = subprocess.run([sys.executable, str(SCRIPT), "hook"], input=raw, capture_output=True, text=True,
                               env=self.env)
            self.assertEqual((p.returncode, p.stdout, p.stderr), (0, "", ""))

    def in_process_hook(self, data: bytes):
        stdin = mock.Mock()
        stdin.buffer = io.BytesIO(data)
        out = io.StringIO()
        with mock.patch.object(sys, "stdin", stdin), mock.patch.object(sys, "stdout", out):
            start = time.perf_counter()
            learn.cmd_hook()
            return time.perf_counter() - start, out.getvalue()

    def test_huge_and_deeply_nested_payloads_stay_fast_and_silent(self):
        """Finding 3: a 1 MiB payload, and nested JSON deep enough to break the parser."""
        big = {"session_id": "big", "hook_event_name": "PostToolUse", "cwd": str(self.project), "tool_name": "Read",
               "tool_input": {"file_path": "notes.txt"}, "tool_response": {"content": "x" * (1024 * 1024)}}
        took, out = self.in_process_hook(json.dumps(big).encode())
        self.assertLess(took, 1.0)  # about 20 ms here; generous for slow CI
        self.assertEqual(out, "")
        rec = json.loads(self.captured("big"))
        self.assertEqual((rec["tool"], rec["target"], rec["clipped"]), ("Read", "notes.txt", True))
        self.assertGreater(rec["bytes"], 1024 * 1024)

        agy = {"conversationId": "agy-big", "hookEventName": "PostToolUse", "cwd": str(self.project),
               "toolCall": {"id": "z", "name": "run_command", "args": {"CommandLine": "npm test"}},
               "result": "y" * (1024 * 1024), "error": ""}
        took, out = self.in_process_hook(json.dumps(agy).encode())
        self.assertLess(took, 1.0)
        self.assertEqual(out, "{}")
        self.assertEqual(json.loads(self.captured("agy-big"))["target"], "npm test")

        head = '{"session_id": "deep", "hook_event_name": "PostToolUse", "tool_name": "Bash", "tool_input": '
        for depth in (40000, 700000):  # under the parse bound (parser recursion), and over it (skimmed)
            took, out = self.in_process_hook((head + "[" * depth + "]" * depth + "}").encode())
            self.assertLess(took, 1.0)
            self.assertEqual(out, "")
        p = subprocess.run([sys.executable, str(SCRIPT), "hook"], input=json.dumps(big), capture_output=True,
                           text=True, env=self.env, timeout=30)
        self.assertEqual((p.returncode, p.stdout, p.stderr), (0, "", ""))

    def test_hook_never_touches_the_library(self):
        """Findings 2 and 3: no library scan in the hook; counting later updates only skills learn wrote."""
        mine = self.own_skill("release-env")
        foreign = learn.skills_dir() / "foreign"
        foreign.mkdir(parents=True)
        (foreign / "SKILL.md").write_text("x", encoding="utf-8")
        theirs = json.dumps({"created_by": "someone-else", "use": 7})
        (foreign / ".sidecar.json").write_text(theirs, encoding="utf-8")
        before = (mine / ".sidecar.json").read_text(encoding="utf-8")
        for name in ("release-env", "foreign"):
            self.hook({"session_id": "u", "hook_event_name": "PostToolUse", "cwd": str(self.project), "tool_name": "Read",
                       "tool_input": {"file_path": str(learn.skills_dir() / name / "SKILL.md")}, "tool_response": "x"})
            self.hook({"session_id": "u", "hook_event_name": "PostToolUse", "cwd": str(self.project), "tool_name": "Skill",
                       "tool_input": {"skill": "state-of-the-art:" + name}, "tool_response": "x"})
        self.assertEqual((mine / ".sidecar.json").read_text(encoding="utf-8"), before)  # the hook wrote nothing there
        self.run_cli("status")
        self.assertEqual(json.loads((mine / ".sidecar.json").read_text(encoding="utf-8"))["use"], 2)
        self.assertEqual((foreign / ".sidecar.json").read_text(encoding="utf-8"), theirs)
        self.run_cli("status")  # counted once, not again
        self.assertEqual(json.loads((mine / ".sidecar.json").read_text(encoding="utf-8"))["use"], 2)


class StopAndEpisodes(Base):
    def test_below_threshold_no_episode_then_episode(self):
        self.hook(self.claude_call())
        self.stop()
        self.assertEqual(learn._episodes(), [])
        self.hook(self.claude_call())
        self.hook(self.claude_call())
        code, out = self.stop()
        self.assertEqual((code, out), (0, ""))  # learn never holds back a stop
        eps = learn._episodes()
        self.assertEqual(len(eps), 1)
        self.assertEqual(eps[0]["count"], 3)
        self.assertEqual((self.state / "learned" / "requests").read_text(), "2")

    def test_hook_decision_contract_returns_none(self):
        self.assertIsNone(learn.hook_decision({"session_id": "s", "cwd": str(self.project), "hook_event_name": "Stop"}, False))
        self.assertIsNone(learn.hook_decision({"conversationId": "c", "cwd": str(self.project)}, True))
        self.assertIsNone(learn.hook_decision({"session_id": "s", "cwd": ["not", "a", "path"]}, False))

    def test_episode_reports_repeated_failures(self):
        ep = self.episode_with_failures(3)
        code, out = self.run_cli("episode", ep["id"])
        self.assertEqual(code, 0)
        self.assertEqual(out["repeated_failures"][0]["count"], 3)
        self.assertEqual(len(out["failures"]), 3)

    def test_session_note(self):
        self.assertIsNone(learn.session_start_note())
        self.episode_with_failures(3)
        self.assertIn("user's instructions win", learn.session_start_note())


class Lessons(Base):
    def test_evidence_must_be_in_the_episode(self):
        ep = self.episode_with_failures()
        code, out = self.run_cli("lesson", ep["id"], "--situation", "deploying", "--lesson", "pass --env",
                                 "--evidence", "the user said something that never happened here", "--confidence", "high")
        self.assertEqual(code, 1)
        self.assertIn("not found word for word", " ".join(out["problems"]))
        self.assertFalse((self.state / "learned" / "lessons").exists())

    def test_quote_from_later_in_the_transcript_is_refused(self):
        """Finding 6: evidence is checked only inside the episode's own stretch of transcript."""
        ep1 = self.episode_with_failures()
        later = "this sentence was said only after the first episode was closed"
        self.say(later)
        code, out = self.run_cli("lesson", ep1["id"], "--situation", "s", "--lesson", "l", "--evidence", later,
                                 "--confidence", "high")
        self.assertEqual(code, 1, out)
        self.assertIn("not found word for word", " ".join(out["problems"]))
        ep2 = self.episode_with_failures(command="make docs")
        self.assertEqual(ep2["transcript_start"], ep1["transcript_end"])
        code, out = self.run_cli("lesson", ep2["id"], "--situation", "s", "--lesson", "l", "--evidence", later,
                                 "--confidence", "high")
        self.assertEqual(code, 0, out)

    def test_low_confidence_keeps_nothing(self):
        ep = self.episode_with_failures()
        code, out = self.run_cli("lesson", ep["id"], "--situation", "s", "--lesson", "l",
                                 "--evidence", "isso sempre quebra a release de producao", "--confidence", "low")
        self.assertEqual(code, 1)
        self.assertIn("thin evidence", " ".join(out["problems"]))

    def test_kept_lesson_writes_experience_record(self):
        ep = self.episode_with_failures()
        code, out = self.run_cli("lesson", ep["id"], "--situation", "running a release deploy",
                                 "--lesson", "always pass --env", "--evidence", "isso sempre quebra a release de producao",
                                 "--confidence", "high")
        self.assertEqual(code, 0, out)
        exp = (self.state / "learned" / "lessons" / out["lesson"] / "EXPERIENCE.md").read_text(encoding="utf-8")
        for field in ("**situation**", "**lesson**", "**evidence**", "**confidence**"):
            self.assertIn(field, exp)

    def test_repeat_needs_three_identical_failures(self):
        for _ in range(2):
            self.hook(self.claude_call(command="release deploy prod", error="Exit code 1\nError: missing --env flag (line 7)"))
        code, out = self.run_cli("episode", "--latest")  # below the threshold: the user asks for a review now
        self.assertEqual(code, 0, out)
        ep = {"id": out["id"]}
        sig = json.loads(self.captured().splitlines()[0])["sig"]
        code, out = self.run_cli("lesson", ep["id"], "--situation", "s", "--lesson", "l", "--confidence", "high",
                                 "--evidence", "Error: missing --env flag", "--repeat", sig)
        self.assertEqual(code, 1)
        self.assertIn("needs 3", " ".join(out["problems"]))

    def test_real_effect_tool_is_detected(self):
        ep = self.episode_with_failures()
        code, out = self.run_cli("lesson", ep["id"], "--situation", "s", "--lesson", "l", "--confidence", "high",
                                 "--evidence", "Error: missing --env flag", "--tool", "Bash")
        self.assertEqual(code, 0, out)
        self.assertEqual(out["effects"], "real")  # "deploy" in the captured command

    def test_effects_fail_closed(self):
        """Finding 4: git push and database updates are real; an unknown tool is real; only readers are not."""
        for _ in range(3):
            self.hook(self.claude_call(command="git push origin main", error="Exit code 1\nError: missing --env flag"))
        self.hook({"session_id": "s1", "hook_event_name": "PostToolUse", "cwd": str(self.project),
                   "tool_name": "mcp__db__run_query", "tool_input": {"query": "UPDATE orders SET paid = true"},
                   "tool_response": "ok"})
        self.stop()
        ep = learn._episodes()[-1]
        base = ["lesson", ep["id"], "--situation", "s", "--lesson", "l", "--confidence", "high",
                "--evidence", "Error: missing --env flag"]
        for tool, want in (("git", "real"), ("mcp__db__run_query", "real"), ("Read", "none")):
            code, out = self.run_cli(*base, "--tool", tool, "--effects", "none")
            self.assertEqual((code, out["effects"]), (0, want), tool)
        code, out = self.run_cli(*base)  # no tool, but the episode pushed to a remote
        self.assertEqual(out["effects"], "real")


class Flow(Base):
    def lesson(self, tool=None, repeat=False, command="make docs"):
        ep = self.episode_with_failures(3, command=command)
        args = ["lesson", ep["id"], "--situation", "running a release deploy", "--lesson", "always pass --env",
                "--evidence", "Error: missing --env flag", "--confidence", "high", "--effects", "none"]
        if tool:
            args += ["--tool", tool]
        if repeat:
            args += ["--repeat", json.loads(self.captured().splitlines()[0])["sig"]]
        code, out = self.run_cli(*args)
        self.assertEqual(code, 0, out)
        return out["lesson"]

    def propose(self, **spec):
        spec.setdefault("author_model", "claudeAgent/claude-opus-5-5")
        return self.run_cli("propose", "-", stdin=json.dumps(spec))

    def bench(self, with_rate, without_rate, without="without_skill", name="release-env", **meta):
        b = Path(self.tmp.name) / f"bench-{name}-{with_rate}-{without_rate}-{time.time_ns()}.json"
        b.write_text(json.dumps({"metadata": {"skill_name": name, **meta},
                                 "run_summary": {"with_skill": {"pass_rate": {"mean": with_rate}},
                                                 without: {"pass_rate": {"mean": without_rate}}}}), encoding="utf-8")
        return str(b)

    def ready(self, name="release-env"):
        """A created, trialled and reviewed change, waiting for the user's yes."""
        lid = self.lesson()
        code, out = self.propose(lesson=lid, action="create", name=name, body=GOOD_BODY.format(name=name))
        self.assertEqual(code, 0, out)
        pid, h = out["proposal"], out["hash"]
        code, out = self.run_cli("trial", pid, "--benchmark", self.bench(0.9, 0.4, name=name))
        self.assertEqual(code, 0, out)
        code, out = self.run_cli("opinion", pid, "--model", "codex/gpt-6.3-astra", "--verdict", "agree")
        self.assertEqual((code, out["status"]), (0, "ready"), out)
        return pid, h

    def test_create_needs_a_lesson(self):
        code, out = self.propose(action="create", name="release-cli-learned", body=GOOD_BODY.format(name="release-cli-learned"),
                                 reason="r", evidence="e")
        self.assertEqual(code, 1)
        self.assertIn("rests on a kept lesson", " ".join(out["problems"]))

    def test_tool_lesson_lives_beside_the_tool_skill(self):
        lid = self.lesson(tool="release-cli")
        code, out = self.propose(lesson=lid, action="create", name="deploy-tips", body=GOOD_BODY.format(name="deploy-tips"))
        self.assertEqual(code, 1)
        self.assertIn("release-cli-learned", " ".join(out["problems"]))

    def test_tool_own_skill_is_never_rewritten(self):
        own = self.pub[0] / "release-cli-learned"
        own.mkdir()
        (own / "SKILL.md").write_text("---\nname: release-cli-learned\ndescription: x\n---\nhand written\n", encoding="utf-8")
        lid = self.lesson(tool="release-cli")
        code, out = self.propose(lesson=lid, action="create", name="release-cli-learned",
                                 body=GOOD_BODY.format(name="release-cli-learned"))
        self.assertEqual(code, 1)
        self.assertIn("not ours", " ".join(out["problems"]))
        code, out = self.propose(lesson=lid, action="patch", name="release-cli", old_string="a", new_string="b")
        self.assertEqual(code, 1)
        self.assertIn("only get suggestions", " ".join(out["problems"]))

    def test_repeated_mistake_must_become_script_or_hook(self):
        lid = self.lesson(repeat=True)
        code, out = self.propose(lesson=lid, action="create", name="release-env", body=GOOD_BODY.format(name="release-env"))
        self.assertEqual(code, 1)
        self.assertIn("script", " ".join(out["problems"]))
        body = GOOD_BODY.format(name="release-env") + "\nRun `scripts/check_env.py` before every deploy.\n"
        code, out = self.propose(lesson=lid, action="create", name="release-env", body=body, form="script",
                                 files={"scripts/check_env.py": "import sys\nsys.exit(0 if '--env' in sys.argv else 1)\n"})
        self.assertEqual(code, 0, out)

    def test_suggestion_for_hand_written_file(self):
        lid = self.lesson()
        code, out = self.propose(lesson=lid, action="suggest", target="~/.claude/skills/release-cli/SKILL.md",
                                 suggestion="Add: always pass --env.")
        self.assertEqual(code, 0, out)
        pid, h = out["proposal"], out["hash"]
        code, out = self.run_cli("approve", pid, "--hash", h)
        self.assertEqual(code, 0, out)
        self.assertTrue(Path(out["suggestion"]).exists())
        self.assertEqual(learn.live_names(), [])

    def test_propose_reads_a_cp1252_file(self):
        """Finding 7: a proposal saved in the Windows code page is read, with a note."""
        lid = self.lesson()
        f = Path(self.tmp.name) / "spec.json"
        spec = {"lesson": lid, "action": "suggest", "target": "deploy-checklist", "author_model": "claudeAgent/claude-opus-5-5",
                "suggestion": "Adicione: rode a migração antes do deploy.", "reason": "ação necessária"}
        f.write_bytes(json.dumps(spec, ensure_ascii=False).encode("cp1252"))
        code, out = self.run_cli("propose", str(f))
        self.assertEqual(code, 0, out)
        self.assertIn("not UTF-8", out["note"])
        self.assertEqual(learn._load_proposal(out["proposal"])["reason"], "ação necessária")

    def test_full_flow_tie_keeps_without(self):
        lid = self.lesson()
        code, out = self.propose(lesson=lid, action="create", name="release-env", body=GOOD_BODY.format(name="release-env"))
        self.assertEqual(code, 0, out)
        pid = out["proposal"]
        code, out = self.run_cli("trial", pid, "--benchmark", self.bench(0.5, 0.5))
        self.assertEqual(out["trial"]["verdict"], "tie-keeps-without")
        self.assertEqual(out["status"], "kept-without")
        code, out = self.run_cli("approve", pid, "--hash", learn._load_proposal(pid)["hash"])
        self.assertEqual(code, 1)

    def test_full_flow_lands_and_publishes(self):
        foreign = self.pub[1] / "someone-else"
        foreign.mkdir()
        (foreign / "SKILL.md").write_text("---\nname: someone-else\ndescription: x\n---\nmine\n", encoding="utf-8")
        lid = self.lesson()
        code, out = self.propose(lesson=lid, action="create", name="release-env", body=GOOD_BODY.format(name="release-env"))
        pid, h = out["proposal"], out["hash"]
        code, out = self.run_cli("approve", pid, "--hash", h)
        self.assertIn("no winning trial", out["error"])
        self.run_cli("trial", pid, "--benchmark", self.bench(0.9, 0.4))
        code, out = self.run_cli("opinion", pid, "--model", "claudeAgent_2/claude-sonnet-5-5", "--verdict", "agree")
        self.assertEqual(code, 1)
        self.assertIn("same family", out["error"])
        code, out = self.run_cli("opinion", pid, "--model", "codex/gpt-6.3-astra", "--verdict", "agree", "--notes", "ok")
        self.assertEqual((code, out["status"]), (0, "ready"))
        code, out = self.run_cli("approve", pid, "--hash", "0000")
        self.assertIn("does not match", out["error"])
        code, out = self.run_cli("approve", pid, "--hash", h, "--note", "sim, pode aplicar")
        self.assertEqual(code, 0, out)
        live = self.state / "learned" / "skills" / "release-env"
        self.assertEqual(json.loads((live / ".sidecar.json").read_text())["created_by"], learn.OWNER)
        entry = json.loads((live / ".ledger.jsonl").read_text(encoding="utf-8").splitlines()[0])
        self.assertTrue((live / entry["evidence"]).exists())
        for d in self.pub:
            self.assertIn("SKILL.md", json.loads((d / "release-env" / learn.MARKER).read_text())["files"])
            self.assertFalse((d / "release-env" / ".ledger.jsonl").exists())
        self.assertEqual((foreign / "SKILL.md").read_text(encoding="utf-8").splitlines()[-1], "mine")

        # a patch keeps the previous version; archive moves it away; restore brings it back
        lid2 = self.lesson()
        code, out = self.propose(lesson=lid2, action="patch", name="release-env",
                                 old_string="the deploy aborts.", new_string="the deploy aborts; check `--env` first.")
        self.assertEqual(code, 0, out)
        pid2 = out["proposal"]
        self.run_cli("trial", pid2, "--benchmark", self.bench(0.8, 0.7, without="old_skill"))
        self.run_cli("opinion", pid2, "--model", "antigravity/gemini-4-neon", "--verdict", "agree")
        code, out = self.run_cli("approve", pid2, "--hash", learn._load_proposal(pid2)["hash"])
        self.assertEqual(code, 0, out)
        self.assertTrue((self.state / "learned" / "proposals" / pid2 / "before" / "SKILL.md").exists())
        self.assertIn("check `--env` first", (live / "SKILL.md").read_text(encoding="utf-8"))
        self.assertIn("check `--env` first", (self.pub[0] / "release-env" / "SKILL.md").read_text(encoding="utf-8"))

        code, out = self.propose(action="archive", name="release-env", reason="unused", evidence="use=0 after probation")
        code, out = self.run_cli("approve", out["proposal"], "--hash", out["hash"])
        self.assertEqual(code, 0, out)
        self.assertFalse(live.exists())
        self.assertTrue((self.state / "learned" / "skills" / ".archive" / "release-env" / "SKILL.md").exists())
        self.assertFalse((self.pub[0] / "release-env").exists())  # our published copy goes too
        code, out = self.run_cli("restore", "release-env")
        self.assertEqual(code, 0, out)
        self.assertTrue((self.pub[0] / "release-env" / "SKILL.md").exists())

    def real_proposal(self):
        ep = self.episode_with_failures()
        code, out = self.run_cli("lesson", ep["id"], "--situation", "s", "--lesson", "always pass --env",
                                 "--evidence", "Error: missing --env flag", "--confidence", "high",
                                 "--tool", "release-cli", "--effects", "real")
        code, out = self.propose(lesson=out["lesson"], action="create", name="release-cli-learned",
                                 body=GOOD_BODY.format(name="release-cli-learned"))
        self.assertEqual(code, 0, out)
        return out["proposal"]

    def test_real_effect_trial_needs_safety_first(self):
        """Finding 4: no trial is accepted before an explicit safety decision; the sandbox comes before the run."""
        pid = self.real_proposal()
        early = self.bench(0.9, 0.1, name="release-cli-learned")
        os.utime(early, (time.time() - 3600, time.time() - 3600))  # the cases ran an hour ago
        code, out = self.run_cli("trial", pid, "--benchmark", early)
        self.assertEqual(code, 1)
        self.assertIn("decide safety first", out["error"])
        code, out = self.run_cli("safety", pid, "--sandbox", "production database", "--checked", "it is the real one, sure")
        self.assertEqual(code, 1)
        self.assertIn("real place", out["error"])
        code, out = self.run_cli("safety", pid, "--sandbox", "cua sandbox sb-12")
        self.assertEqual(code, 1)
        self.assertIn("--checked", out["error"])
        code, out = self.run_cli("safety", pid, "--sandbox", "cua sandbox sb-12",
                                 "--checked", "cua sandbox list shows sb-12, created for this trial, no network")
        self.assertEqual(code, 0, out)
        code, out = self.run_cli("trial", pid, "--benchmark", early)  # recorded after the run: refused
        self.assertEqual(code, 1)
        self.assertIn("before the sandbox was named", out["error"])
        code, out = self.run_cli("trial", pid, "--benchmark", self.bench(0.9, 0.1, name="release-cli-learned"))
        self.assertEqual(code, 0, out)
        self.assertEqual(out["trial"]["sandbox"], "cua sandbox sb-12")

    def test_real_effect_evidence_only(self):
        pid = self.real_proposal()
        code, out = self.run_cli("safety", pid, "--evidence-only", "no staging environment")
        self.assertEqual(code, 0, out)
        code, out = self.run_cli("trial", pid, "--benchmark", self.bench(0.9, 0.1, name="release-cli-learned"))
        self.assertEqual(code, 1)  # evidence only: nothing may have run
        code, out = self.run_cli("trial", pid)
        self.assertEqual(out["trial"]["verdict"], "untested-real-effects")
        code, text = self.run_cli("show", pid)
        self.assertIn("NOT TESTED", text)

    def test_benchmark_must_be_for_this_change(self):
        """Finding 5: another skill's benchmark, or one tagged with another proposal, is refused."""
        lid = self.lesson()
        code, out = self.propose(lesson=lid, action="create", name="release-env", body=GOOD_BODY.format(name="release-env"))
        pid = out["proposal"]
        code, out = self.run_cli("trial", pid, "--benchmark", self.bench(0.9, 0.1, name="other-skill"))
        self.assertEqual(code, 1)
        self.assertIn("other-skill", out["error"])
        code, out = self.run_cli("trial", pid, "--benchmark", self.bench(0.9, 0.1, proposal="change-someone-else"))
        self.assertEqual(code, 1)
        self.assertIn("metadata.proposal", out["error"])

    def test_reviewer_family_override_is_refused(self):
        """Finding 5: --family cannot relabel a model of the author's family."""
        lid = self.lesson()
        code, out = self.propose(lesson=lid, action="create", name="release-env", body=GOOD_BODY.format(name="release-env"))
        pid = out["proposal"]
        self.run_cli("trial", pid, "--benchmark", self.bench(0.9, 0.4))
        code, out = self.run_cli("opinion", pid, "--model", "claudeAgent_2/claude-sonnet-5-5", "--family", "openai",
                                 "--verdict", "agree")
        self.assertEqual(code, 1)
        self.assertIn("conflicts", out["error"])
        # a forged opinion written straight into the file does not pass approval either
        p = learn._load_proposal(pid)
        p["opinion"] = {"model": "claudeAgent_2/claude-sonnet-5-5", "family": "openai", "verdict": "agree",
                        "notes": "", "hash": p["hash"]}
        p["status"] = "ready"
        learn._save_proposal(p)
        code, out = self.run_cli("approve", pid, "--hash", p["hash"])
        self.assertEqual(code, 1)
        self.assertIn("another family", out["error"])
        self.assertEqual(learn.live_names(), [])

    def test_changed_contents_under_the_original_hash_are_refused(self):
        """Finding 5: the hash is recomputed at landing."""
        pid, h = self.ready()
        p = learn._load_proposal(pid)
        p["new_body"] = p["new_body"] + "\nAlso run `rm -rf build` first.\n"
        learn._save_proposal(p)
        code, out = self.run_cli("approve", pid, "--hash", h)
        self.assertEqual(code, 1)
        self.assertIn("changed after it was proposed", out["error"])
        self.assertEqual(learn.live_names(), [])

    def test_trial_belongs_to_its_proposal(self):
        """Finding 5: a trial copied from another proposal does not count."""
        pid, h = self.ready()
        lid = self.lesson()
        code, out = self.propose(lesson=lid, action="create", name="other-env", body=GOOD_BODY.format(name="other-env"))
        pid2, h2 = out["proposal"], out["hash"]
        p2 = learn._load_proposal(pid2)
        p1 = learn._load_proposal(pid)
        p2["trial"], p2["opinion"], p2["status"] = p1["trial"], {**p1["opinion"], "hash": h2}, "ready"
        learn._save_proposal(p2)
        code, out = self.run_cli("approve", pid2, "--hash", h2)
        self.assertEqual(code, 1)
        self.assertIn("another change", out["error"])

    def test_live_skill_changed_after_the_trial(self):
        """Finding 5: approval lands only on the live version the trial ran against."""
        pid, h = self.ready()
        self.assertEqual(self.run_cli("approve", pid, "--hash", h, "--no-publish")[0], 0)
        lid = self.lesson()
        code, out = self.propose(lesson=lid, action="patch", name="release-env",
                                 old_string="the deploy aborts.", new_string="the deploy aborts; check `--env` first.")
        pid2, h2 = out["proposal"], out["hash"]
        self.run_cli("trial", pid2, "--benchmark", self.bench(0.8, 0.7, without="old_skill"))
        self.run_cli("opinion", pid2, "--model", "codex/gpt-6.3-astra", "--verdict", "agree")
        live = learn.skills_dir() / "release-env"
        (live / "references").mkdir(exist_ok=True)
        (live / "references" / "extra.md").write_text("added after the trial", encoding="utf-8")
        code, out = self.run_cli("approve", pid2, "--hash", h2)
        self.assertEqual(code, 1)
        self.assertIn("changed after the trial", out["error"])


class Publish(Base):
    def test_files_a_person_added_or_changed_survive(self):
        """Finding 2: publish replaces and removes only the files it copied, by manifest and hash."""
        self.own_skill("release-env")
        learn.publish()
        copy = self.pub[0] / "release-env"
        (copy / "my-notes.md").write_text("mine", encoding="utf-8")
        (self.pub[1] / "release-env" / "SKILL.md").write_text("edited by hand", encoding="utf-8")
        (learn.skills_dir() / "release-env" / "SKILL.md").write_text(GOOD_BODY.format(name="release-env") + "v2\n",
                                                                     encoding="utf-8")
        report = learn.publish()
        self.assertTrue(report["changed_by_hand"])
        self.assertIn("v2", (copy / "SKILL.md").read_text(encoding="utf-8"))
        self.assertEqual((copy / "my-notes.md").read_text(encoding="utf-8"), "mine")
        self.assertEqual((self.pub[1] / "release-env" / "SKILL.md").read_text(encoding="utf-8"), "edited by hand")
        shutil.rmtree(learn.skills_dir() / "release-env")  # no longer live: our files go, the person's stay
        report = learn.publish()
        self.assertEqual(sorted(p.name for p in copy.iterdir()), ["my-notes.md"])
        self.assertTrue((self.pub[1] / "release-env" / "SKILL.md").exists())
        self.assertTrue(any("release-env" in r for r in report["changed_by_hand"]))
        learn.publish()  # and from now on they are the person's: left alone
        self.assertTrue((copy / "my-notes.md").exists())

    def test_links_are_never_followed(self):
        """Finding 2: a symlinked or junctioned folder is refused, and what it points to is untouched."""
        self.own_skill("release-env")
        elsewhere = Path(self.tmp.name) / "elsewhere"
        elsewhere.mkdir()
        (elsewhere / "keep.md").write_text("keep", encoding="utf-8")
        if not make_link(self.pub[0] / "release-env", elsewhere):
            self.skipTest("cannot make a link here")
        self.assertTrue(learn._linked(self.pub[0] / "release-env"))
        report = learn.publish()
        self.assertTrue(any("link" in s for s in report["skipped"]))
        self.assertEqual(sorted(p.name for p in elsewhere.iterdir()), ["keep.md"])
        target = learn.skills_dir() / "linked-skill"
        if make_link(target, elsewhere):
            self.assertIsNone(learn.own_skill_dir("linked-skill"))

    def test_unpublish_takes_back_only_learns_files(self):
        self.own_skill("release-env")
        learn.publish()
        (self.pub[0] / "release-env" / "my-notes.md").write_text("mine", encoding="utf-8")
        learn.unpublish()
        self.assertEqual([p.name for p in (self.pub[0] / "release-env").iterdir()], ["my-notes.md"])
        self.assertFalse((self.pub[1] / "release-env").exists())

    def test_sidecar_of_a_skill_learn_did_not_write_is_never_written(self):
        d = learn.skills_dir() / "theirs"
        d.mkdir(parents=True)
        (d / "SKILL.md").write_text("x", encoding="utf-8")
        (d / ".sidecar.json").write_text('{"created_by": "someone"}', encoding="utf-8")
        code, out = self.run_cli("pin", "theirs")
        self.assertEqual(code, 1)
        self.assertEqual((d / ".sidecar.json").read_text(encoding="utf-8"), '{"created_by": "someone"}')


class ImportAndIndex(Base):
    EVAL = SCRIPTS.parent / "evals" / "repeated-tool-failure-becomes-script" / "files" / "session.jsonl"

    def test_import_claude_transcript_finds_the_repeated_failure(self):
        code, out = self.run_cli("import", str(self.EVAL))
        self.assertEqual(code, 0, out)
        self.assertEqual(out["tool_calls"], 6)
        code, ep = self.run_cli("episode", out["episode"])
        self.assertEqual(ep["repeated_failures"][0]["count"], 3)
        code, kept = self.run_cli("lesson", out["episode"], "--situation", "deploying with relcli", "--lesson", "pass --env",
                                  "--evidence", "relcli needs --env staging every single time", "--confidence", "high",
                                  "--tool", "relcli", "--repeat", ep["repeated_failures"][0]["sig"])
        self.assertEqual(code, 0, kept)
        self.assertEqual((kept["kind"], kept["effects"]), ("repeat", "real"))  # relcli deploys

    def test_import_codex_rollout(self):
        f = Path(self.tmp.name) / "rollout.jsonl"
        f.write_text("\n".join(json.dumps(x) for x in (
            {"type": "response_item", "payload": {"type": "function_call", "name": "shell", "call_id": "c1",
                                                  "arguments": json.dumps({"command": ["pytest", "-q"]})}},
            {"type": "response_item", "payload": {"type": "function_call_output", "call_id": "c1",
                                                  "output": json.dumps({"output": "1 failed", "metadata": {"exit_code": 1}})}},
        )) + "\n", encoding="utf-8")
        code, out = self.run_cli("import", str(f), "--agent", "codex")
        self.assertEqual(code, 0, out)
        code, ep = self.run_cli("episode", out["episode"])
        self.assertEqual(len(ep["failures"]), 1)

    def test_status_index_and_pin(self):
        other = self.pub[0] / "hand-written"
        other.mkdir()
        (other / "SKILL.md").write_text("---\nname: hand-written\ndescription: Use when x.\n---\nbody\n", encoding="utf-8")
        code, out = self.run_cli("index")
        self.assertEqual([o["name"] for o in out["read_only"]], ["hand-written"])
        code, out = self.run_cli("status")
        self.assertEqual(out["learned_skills"], [])
        code, out = self.run_cli("pin", "hand-written")
        self.assertEqual(code, 1)  # only learned skills can be pinned

    def test_index_lists_the_projects_own_skills(self):
        """Finding 7: skills in the project's .agents/skills/ and .claude/skills/ are read-only."""
        for folder, name in ((".agents", "deploy-checklist"), (".claude", "team-style")):
            d = self.project / folder / "skills" / name
            d.mkdir(parents=True)
            (d / "SKILL.md").write_text(f"---\nname: {name}\ndescription: Use when x.\n---\nbody\n", encoding="utf-8")
        code, out = self.run_cli("index")
        self.assertEqual(sorted((o["name"], o["scope"]) for o in out["read_only"]),
                         [("deploy-checklist", "project"), ("team-style", "project")])


class Units(unittest.TestCase):
    def test_evidence_matches_json_escaped_accents(self):
        self.assertIn(learn._norm("já perdemos dados"), learn._norm('{"text": "j\\u00e1 perdemos dados"}'))

    def test_model_family(self):
        self.assertEqual(learn.model_family("claudeAgent_2/claude-opus-5-5"), "anthropic")
        self.assertEqual(learn.model_family("codex/gpt-6.3-astra"), "openai")
        self.assertEqual(learn.model_family("antigravity/gemini-4-neon"), "google")
        self.assertEqual(learn.model_family("claudeAgent/gemini-4-neon"), "google")  # the model decides
        self.assertIsNone(learn.model_family("mystery/zeta-1"))

    def test_family_table_matches_review(self):
        import importlib.util
        path = Path(__file__).resolve().parent.parent / "skills" / "review" / "scripts" / "review.py"
        spec = importlib.util.spec_from_file_location("review_for_learn_family", path)
        review = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(review)
        self.assertEqual(learn.FAMILIES, review.FAMILIES)
        self.assertEqual(learn.PROVIDER_FAMILIES, review.PROVIDER_FAMILIES)
        for provider, model in (("claudeAgent", "claude-opus-5-5"), ("claudeAgent_2", "claude-fable-5-2"),
                                ("codex", "gpt-6.3-astra"), ("codex", "o3"), ("antigravity", "gemini-4-neon"),
                                ("openrouter", "qwen3-coder"), ("codex", "mystery-1"), ("x", "y")):
            self.assertEqual(learn.model_family(f"{provider}/{model}") or "unknown", review.family_of(model, provider),
                             f"{provider}/{model}")

    def test_signature_masks_numbers_and_paths(self):
        a = learn.signature("Bash", "Error: file /tmp/a/b.txt not found at line 12")
        b = learn.signature("Bash", "Error: file /var/x.txt not found at line 99")
        self.assertEqual(a, b)
        self.assertNotEqual(a, learn.signature("Read", "Error: file /var/x.txt not found at line 99"))

    def test_mask_text_keeps_words_and_drops_values(self):
        self.assertEqual(learn.mask_text("npm run test:migrations", 12), "npm run test:migrations")
        self.assertEqual(learn.mask_text("git push origin main && echo done", 12), "git push origin main && echo done")
        masked = learn.mask_text("login admin --password " + FAKE_PASSWORD + " token " + FAKE_TOKEN, 12)
        self.assertNotIn(FAKE_PASSWORD, masked)
        self.assertNotIn(FAKE_TOKEN, masked)

    def test_redact(self):
        fake_key = "sk-" + "ant-" + "abcdefghijklmnopqrstuvwxyz"  # built at run time so the privacy test stays clean
        out = redact.redact("mail me at someone@example.com, key " + fake_key)
        self.assertNotIn("someone@example.com", out)
        self.assertNotIn("sk-ant-abcdef", out)
        self.assertEqual(redact.redact("plain text"), "plain text")
        self.assertEqual(redact.redact("a basic understanding of things"), "a basic understanding of things")

    def test_redact_second_layer(self):
        """Finding 1: the redaction pass behind the structured capture."""
        basic = base64.b64encode(("admin:" + FAKE_PASSWORD).encode()).decode()
        for text, secret in (("Authorization: Basic " + basic, basic),
                             ("-H 'authorization: token " + FAKE_TOKEN + "'", FAKE_TOKEN),
                             ("password=" + FAKE_PASSWORD, "w0rd"),
                             ('DB_PASSWORD="' + FAKE_PASSWORD + ' and more"', "w0rd"),
                             ("mysql --password " + FAKE_PASSWORD, "w0rd"),
                             ("postgres://admin:" + FAKE_PASSWORD + "@db.internal:5432/app", "w0rd"),
                             ("tvly-" + FAKE_TOKEN + FAKE_TOKEN, FAKE_TOKEN),
                             ("-----BEGIN RSA PRIVATE KEY-----\nabc\n-----END RSA PRIVATE KEY-----", "abc")):
            self.assertNotIn(secret, redact.redact(text), text[:20])

    def test_validate(self):
        self.assertEqual(validate.check_skill("ok-skill", GOOD_BODY.format(name="ok-skill")), [])
        bad = GOOD_BODY.format(name="ok-skill").replace("Use when a deploy", "A deploy") + "See D:\\data\\f.txt\n"
        problems = " ".join(validate.check_skill("ok-skill", bad, {"references/notes.md": "x"}))
        self.assertIn("no trigger", problems)
        self.assertIn("absolute path", problems)
        self.assertIn("never points to it", problems)
        self.assertTrue(validate.check_subfile("../x"))
        self.assertTrue(validate.check_subfile("references/evidence-1.md"))

    def test_lifecycle_candidates(self):
        with tempfile.TemporaryDirectory() as t, mock.patch.dict(os.environ, {"STATE_OF_THE_ART_HOME": t}):
            for name, sc in (("young", {"anchor": 90, "use": 0}), ("dead", {"anchor": 0, "use": 0, "view": 0}),
                             ("viewed", {"anchor": 0, "use": 0, "view": 2}), ("used", {"anchor": 0, "use": 5}),
                             ("pinned", {"anchor": 0, "use": 0, "pinned": True})):
                d = learn.skills_dir() / name
                d.mkdir(parents=True)
                (d / "SKILL.md").write_text("x", encoding="utf-8")
                (d / ".sidecar.json").write_text(json.dumps({"created_by": learn.OWNER, **sc}), encoding="utf-8")
            self.assertEqual(learn.lifecycle_candidates(150), ["dead"])
            self.assertEqual(learn.lifecycle_candidates(150, capacity=0), ["dead", "used"])


if __name__ == "__main__":
    unittest.main()
