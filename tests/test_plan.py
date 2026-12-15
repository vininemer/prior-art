"""Tests for the plan skill's plan.py. Run: python -m unittest discover -s tests -v"""
import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
SCRIPT = REPO / "skills" / "plan" / "scripts" / "plan.py"
sys.path.insert(0, str(SCRIPT.parent))
import plan  # noqa: E402

GOOD_EN = """---
title: JSON output for todo list
date: 2026-12-14
status: draft
---

# JSON output for todo list

People who script around the to-do tool get a machine-readable list instead of parsing text.
We add an option to the existing list command rather than a new command, so nothing else changes.
The risk is breaking the text output people already read; a test pins it.

## Map

```mermaid
flowchart LR
  A[list prints text only] --> B[new option for JSON] --> C[scripts read JSON; text unchanged]
```

## Goal

Scripts can read the to-do list without parsing text.

## Acceptance criteria

- **AC-1** WHEN the user runs list with the JSON option THE SYSTEM SHALL print a JSON array of items.
  Check: a new test runs the command and parses the output.
- **AC-2** The text output keeps working. Check: the existing tests pass unchanged.
- **AC-3** The help text reads well. Check (manual): the author reads it before merge.

## Steps

- U1. Add the option and the JSON printer (needs: nothing)

## Decisions

- D-1 Dates print as ISO 8601, because scripts parse them. (assumed)

## Open questions

- Q-1 (non-blocking) Should empty lists print []? Suggested: yes. Decides: the user.

## Technical details

### U1. Add the option

- Files: `todo/cli.py`, `tests/test_cli.py`
- Test scenarios: `todo list --json` with two items prints a 2-element array.
"""

GOOD_PT = """# Corrigir o total do relatório mensal

O relatório mensal passa a somar só os pedidos do mês e do ano escolhidos.
Hoje pedidos do mesmo mês de outros anos entram na conta, e o total sai maior.
A correção é pequena; o risco é mudar outro relatório que usa a mesma conta.

## Mapa

```mermaid
flowchart LR
  A[soma o mês de todos os anos] --> B[filtra também pelo ano] --> C[total certo]
```

## Critérios de aceite

- **AC-1** QUANDO há pedidos em janeiro de 2025 e de 2026 O SISTEMA DEVE somar só os de 2026 no relatório de janeiro de 2026. Verificação: um teste novo com esses pedidos.
- **AC-2** Os outros relatórios continuam iguais. Verificação: os testes existentes passam.

## Detalhes técnicos

- Arquivo: `relatorios/mensal.py`, função `total_do_mes`.
"""


def check(text):
    return plan.check_text(text)


class CheckAcceptsGoodPlans(unittest.TestCase):
    def test_english_plan_ok(self):
        res = check(GOOD_EN)
        self.assertEqual(res["status"], "ok", res["problems"])
        self.assertEqual(res["counts"]["criteria"], 3)
        self.assertEqual(res["counts"]["manual_checks"], 1)
        self.assertEqual(res["counts"]["assumed"], 1)
        self.assertEqual(res["counts"]["open_questions"], 1)
        self.assertEqual(res["counts"]["steps"], 1)

    def test_portuguese_plan_ok(self):
        res = check(GOOD_PT)
        self.assertEqual(res["status"], "ok", res["problems"])
        self.assertIsNone(res["plan_status"])

    def test_other_language_with_marker(self):
        text = GOOD_PT.replace("## Detalhes técnicos", "<!-- technical-details -->\n## Technische Details")
        self.assertEqual(check(text)["status"], "ok")


class CheckAcceptsPortuguese(unittest.TestCase):
    """Valid Portuguese plans that an earlier checker rejected."""

    def assertOk(self, text):
        res = check(text)
        self.assertEqual(res["status"], "ok", res["problems"])
        return res

    def test_todo_as_a_word_is_not_a_placeholder(self):
        self.assertOk(GOOD_PT.replace(
            "- **AC-2** Os outros relatórios",
            "- **AC-3** O limite vale para TODO pedido. Verificação: um teste com dois pedidos.\n"
            "- **AC-2** Os outros relatórios"))

    def test_comparison_signs_are_not_a_placeholder(self):
        self.assertOk(GOOD_PT.replace(
            "- **AC-2** Os outros relatórios",
            "- **AC-3** QUANDO o valor for < 10 ou > 100 O SISTEMA DEVE recusar o pedido. "
            "Verificação: um teste com 5 e com 150.\n"
            "- **AC-2** Os outros relatórios"))

    def test_nested_check_line_belongs_to_its_criterion(self):
        text = GOOD_PT.replace(
            "- **AC-2** Os outros relatórios continuam iguais. Verificação: os testes existentes passam.",
            "- **AC-2** Os outros relatórios continuam iguais.\n  - Verificação: os testes existentes passam.")
        res = self.assertOk(text)
        self.assertEqual(res["counts"]["criteria"], 2)

    def test_nested_check_after_a_blank_line(self):
        text = GOOD_PT.replace(
            "- **AC-2** Os outros relatórios continuam iguais. Verificação: os testes existentes passam.",
            "- **AC-2** Os outros relatórios continuam iguais.\n\n    - Verificação: os testes existentes passam.")
        self.assertOk(text)

    def test_sibling_item_does_not_lend_its_check(self):
        text = GOOD_PT.replace(
            "- **AC-2** Os outros relatórios continuam iguais. Verificação: os testes existentes passam.",
            "- **AC-2** Os outros relatórios continuam iguais.\n- Verificação: os testes existentes passam.")
        res = check(text)
        self.assertTrue(any("without a check: AC-2" in p for p in res["problems"]), res["problems"])


class CheckFindsProblems(unittest.TestCase):
    def assertProblem(self, text, fragment):
        res = check(text)
        self.assertEqual(res["status"], "problems")
        self.assertTrue(any(fragment in p for p in res["problems"]), res["problems"])

    def test_criterion_without_check(self):
        self.assertProblem(GOOD_EN.replace("Check: the existing tests pass unchanged.", "Nothing else."),
                           "without a check: AC-2")

    def test_empty_check_is_not_a_check(self):
        self.assertProblem(GOOD_EN.replace("Check: the existing tests pass unchanged.", "Check:"),
                           "without a check: AC-2")

    def test_no_criteria(self):
        start = GOOD_PT.index("## Critérios")
        end = GOOD_PT.index("## Detalhes")
        self.assertProblem(GOOD_PT[:start] + GOOD_PT[end:], "no acceptance criteria")

    def test_no_map(self):
        start = GOOD_PT.index("```mermaid")
        end = GOOD_PT.index("```\n\n## Critérios") + 3
        self.assertProblem(GOOD_PT[:start] + GOOD_PT[end:], "no map")

    def test_map_inside_technical_details(self):
        mermaid = "```mermaid\nflowchart LR\n  A --> B\n```\n"
        start = GOOD_PT.index("```mermaid")
        end = GOOD_PT.index("```\n\n## Critérios") + 3
        text = GOOD_PT[:start] + GOOD_PT[end:] + "\n" + mermaid
        self.assertProblem(text, "inside Technical details")

    def test_no_technical_details(self):
        self.assertProblem(GOOD_PT.replace("## Detalhes técnicos", "## Notas"), "no Technical details")

    def test_technical_details_not_last(self):
        self.assertProblem(GOOD_EN + "\n## Risks\n\n- None worth naming.\n", "must be the last section")

    def test_no_opening_block(self):
        text = GOOD_PT.replace(
            GOOD_PT[GOOD_PT.index("O relatório"):GOOD_PT.index("## Mapa")], "")
        self.assertProblem(text, "no plain opening block")

    def test_opening_block_with_file_names(self):
        self.assertProblem(GOOD_PT.replace("A correção é pequena", "A correção fica em relatorios/mensal.py"),
                           "names files or paths")

    def test_opening_block_with_code(self):
        self.assertProblem(GOOD_EN.replace("an option to the existing list command", "a `--json` flag"),
                           "code formatting")

    def test_duplicate_ids(self):
        self.assertProblem(GOOD_PT.replace("- **AC-2**", "- **AC-1**"), "duplicate IDs: AC-1")

    def test_placeholders(self):
        self.assertProblem(GOOD_EN.replace("Scripts can read", "TBD. Scripts can read"), "placeholders left")
        self.assertProblem(GOOD_EN.replace("Scripts can read the to-do list", "<the outcome someone can observe>"),
                           "placeholders left")

    def test_approved_with_blocking_question(self):
        text = GOOD_EN.replace("status: draft", "status: approved").replace("(non-blocking)", "(blocking)")
        self.assertProblem(text, "blocking questions are open: Q-1")

    def test_draft_with_blocking_question_warns(self):
        res = check(GOOD_EN.replace("(non-blocking)", "(blocking)"))
        self.assertEqual(res["status"], "ok")
        self.assertTrue(any("needs-input" in w for w in res["warnings"]))

    def test_bad_status(self):
        self.assertProblem(GOOD_EN.replace("status: draft", "status: done"), "status must be one of")

    def test_placeholder_forms_are_caught(self):
        for slot in ("TODO: decide the format.", "TODO(ana) decide the format.", "[TODO] decide.",
                     "The format is [...].", "The format is <...>.", "XXX decide the format.",
                     "FIXME decide the format."):
            with self.subTest(slot=slot):
                self.assertProblem(GOOD_EN.replace("Scripts can read the to-do list without parsing text.", slot),
                                   "placeholders left")

    def test_code_in_technical_details_is_fine(self):
        res = check(GOOD_EN + "\n```python\n# TODO inside code is not a placeholder\n```\n")
        self.assertEqual(res["status"], "ok", res["problems"])


class Paths(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.home = Path(self.tmp.name) / "home"
        self.project = Path(self.tmp.name) / "My Project"
        self.project.mkdir()
        self.old = os.environ.get("STATE_OF_THE_ART_HOME")
        os.environ["STATE_OF_THE_ART_HOME"] = str(self.home)

    def tearDown(self):
        if self.old is None:
            os.environ.pop("STATE_OF_THE_ART_HOME", None)
        else:
            os.environ["STATE_OF_THE_ART_HOME"] = self.old
        self.tmp.cleanup()

    def test_default_is_outside_the_project(self):
        p = plan.new_plan_path("Lembrete por WhatsApp!", self.project, date="2026-12-14")
        self.assertEqual(p.name, "2026-12-14-lembrete-por-whatsapp.md")
        self.assertTrue(str(p).startswith(str(self.home / "plans")))
        self.assertFalse(str(p).startswith(str(self.project)))
        self.assertTrue(p.exists())

    def test_collision_gets_a_suffix(self):
        a = plan.new_plan_path("same", self.project, date="2026-12-14")
        b = plan.new_plan_path("same", self.project, date="2026-12-14")
        self.assertNotEqual(a, b)
        self.assertEqual(b.name, "2026-12-14-same-2.md")

    def test_root_puts_it_in_docs_plans(self):
        p = plan.new_plan_path("x", self.project, root=str(self.project), date="2026-12-14")
        self.assertEqual(p.parent, self.project / "docs" / "plans")

    def test_long_topic_gives_a_short_name(self):
        topic = "Lembrete de consulta por WhatsApp para pacientes com e sem telefone " * 6
        p = plan.new_plan_path(topic, self.project, date="2026-12-14")
        self.assertTrue(p.exists())
        slug = p.stem[len("2026-12-14-"):]
        self.assertLessEqual(len(slug), plan.TOPIC_SLUG_MAX)
        self.assertFalse(slug.endswith("-"))
        self.assertTrue(slug.startswith("lembrete-de-consulta"))
        self.assertLessEqual(len(os.path.abspath(p)), plan.PATH_MAX)

    def test_deep_folder_trims_the_name_to_fit(self):
        deep = self.home / ("d" * 60) / ("e" * 60)
        os.environ["STATE_OF_THE_ART_HOME"] = str(deep)
        p = plan.new_plan_path("um tema bem comprido " * 10, self.project, date="2026-12-14")
        self.assertTrue(p.exists())
        self.assertLessEqual(len(os.path.abspath(p)), plan.PATH_MAX)

    def test_project_key_matches_research(self):
        research = REPO / "skills" / "research" / "scripts"
        sys.path.insert(0, str(research))
        try:
            import pa  # noqa: E402
        finally:
            sys.path.remove(str(research))
        self.assertEqual(plan.project_key(self.project), pa._default_root(self.project).name)

    def test_worktree_finds_the_main_folders_plans(self):
        def git(*args, cwd=self.project):
            subprocess.run(["git", *args], cwd=str(cwd), check=True, capture_output=True)
        git("init", "-q")
        git("-c", "user.name=t", "-c", "user.email=t@example.com", "commit", "-q", "--allow-empty", "-m", "x")
        tree = Path(self.tmp.name) / "tree"
        git("worktree", "add", "-q", str(tree))
        self.assertEqual(plan.project_key(tree), plan.project_key(self.project))
        self.assertEqual(plan.plan_dir(tree), plan.plan_dir(self.project))


class Cli(unittest.TestCase):
    def run_cli(self, *args, env=None):
        p = subprocess.run([sys.executable, str(SCRIPT), *args], capture_output=True, text=True,
                           encoding="utf-8", env=env)
        return p.returncode, json.loads(p.stdout)

    def test_check_exit_codes(self):
        with tempfile.TemporaryDirectory() as d:
            good = Path(d) / "good.md"
            good.write_text(GOOD_EN, encoding="utf-8")
            bad = Path(d) / "bad.md"
            bad.write_text(GOOD_EN.replace("## Map", "## Overview").replace("```mermaid", "```text"),
                           encoding="utf-8")
            code, out = self.run_cli("check", str(good))
            self.assertEqual((code, out["status"]), (0, "ok"))
            code, out = self.run_cli("check", str(bad))
            self.assertEqual((code, out["status"]), (1, "problems"))

    def test_path_command(self):
        with tempfile.TemporaryDirectory() as d:
            env = dict(os.environ, STATE_OF_THE_ART_HOME=d)
            code, out = self.run_cli("path", "Monthly report fix", "--date", "2026-01-02", env=env)
            self.assertEqual(code, 0)
            self.assertTrue(out["path"].endswith("2026-01-02-monthly-report-fix.md"))
            self.assertTrue(out["path"].startswith(d))

    def test_path_too_long_gives_a_clear_message(self):
        with tempfile.TemporaryDirectory() as d:
            env = dict(os.environ, STATE_OF_THE_ART_HOME=str(Path(d) / ("x" * 250)))
            code, out = self.run_cli("path", "Monthly report fix", env=env)
            self.assertEqual((code, out["status"]), (1, "problems"))
            self.assertIn("too long", out["problems"][0])
            self.assertIn("STATE_OF_THE_ART_HOME", out["problems"][0])


class Contract(unittest.TestCase):
    """The user confirms the story and the criteria; a reviewer from another family approves the plan."""

    PLAN = GOOD_EN.replace("## Goal", "## Story\n\nAs someone who scripts around the to-do tool, I want JSON output.\n\n## Goal")

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.file = Path(self.tmp.name) / "plan.md"
        self.file.write_text(self.PLAN, encoding="utf-8")

    def tearDown(self):
        self.tmp.cleanup()

    def cli(self, *args):
        p = subprocess.run([sys.executable, str(SCRIPT), *args], capture_output=True, text=True, encoding="utf-8")
        return p.returncode, json.loads(p.stdout)

    def checked(self):
        return check(self.file.read_text(encoding="utf-8"))

    def edit(self, old, new):
        text = self.file.read_text(encoding="utf-8")
        self.assertIn(old, text)
        self.file.write_text(text.replace(old, new), encoding="utf-8")

    def verdict(self, *flags, reviewer="antigravity/gemini-4-neon", author="claudeAgent/claude-opus-5-5"):
        return self.cli("verdict", str(self.file), *flags, "--reviewer", reviewer, "--author", author)

    def test_draft_until_confirmed(self):
        self.assertEqual(self.checked()["contract_status"], "draft")
        code, out = self.cli("confirm", str(self.file), "--task", "task-7")
        self.assertEqual((code, out["contract_status"]), (0, "confirmed"))
        res = self.checked()
        self.assertEqual((res["status"], res["contract_status"]), ("ok", "confirmed"))
        self.assertIn("task: task-7", self.file.read_text(encoding="utf-8"))

    def test_changed_criterion_needs_the_user_again(self):
        self.cli("confirm", str(self.file))
        self.edit("print a JSON array of items", "print a JSON object")
        res = self.checked()
        self.assertEqual((res["status"], res["contract_status"]), ("problems", "changed"))
        self.edit("As someone", "As anyone")  # the story counts too
        self.assertEqual(self.checked()["contract_status"], "changed")

    def test_changed_check_keeps_the_contract(self):
        self.cli("confirm", str(self.file))
        self.edit("Check: a new test runs the command and parses the output.", "Check: a new test parses the output.")
        self.assertEqual(self.checked()["contract_status"], "confirmed")

    def test_contract_longer_than_one_screen(self):
        many = "\n".join(f"- **AC-{n}** The list has item {n}. Check: a test." for n in range(4, 34))
        self.edit("## Steps", many + "\n\n## Steps")
        res = self.checked()
        self.assertEqual(res["counts"]["contract_lines"], 1 + 33)
        self.assertTrue(any("one screen" in x for x in res["problems"]))

    def test_approved_needs_a_confirmed_contract(self):
        self.edit("status: draft", "status: approved")
        self.assertTrue(any("not confirmed" in x for x in self.checked()["problems"]))

    def test_verdict_refused_before_the_user_confirms(self):
        code, out = self.verdict("--approved")
        self.assertEqual((code, out["status"]), (1, "refused"))

    def test_verdict_refused_from_the_authors_family(self):
        self.cli("confirm", str(self.file))
        code, out = self.verdict("--approved", reviewer="claudeAgent/claude-sonnet-5-5")
        self.assertEqual((code, out["status"]), (1, "refused"))
        self.assertIn("another family", out["problems"][0])

    def test_approval_from_another_family(self):
        self.cli("confirm", str(self.file))
        code, out = self.verdict("--approved")
        self.assertEqual((code, out["plan_status"]), (0, "approved"))
        res = self.checked()
        self.assertEqual((res["status"], res["plan_status"]), ("ok", "approved"))

    def test_approval_refused_while_a_blocking_question_is_open(self):
        self.cli("confirm", str(self.file))
        self.edit("(non-blocking)", "(blocking)")
        code, out = self.verdict("--approved")
        self.assertEqual((code, out["status"]), (1, "refused"))
        self.assertIn("blocking questions", out["problems"][0])

    def test_third_rejection_asks_the_user_and_approval_resets(self):
        self.cli("confirm", str(self.file))
        outs = [self.verdict("--rejected")[1] for _ in range(3)]
        self.assertEqual([o["ask_user"] for o in outs], [False, False, True])
        self.verdict("--approved")
        self.assertEqual(self.checked()["counts"]["rejections"], 0)

    def test_confirming_a_changed_contract_sends_the_plan_back_to_review(self):
        self.cli("confirm", str(self.file))
        self.verdict("--approved")
        self.edit("print a JSON array of items", "print a JSON object")
        code, out = self.cli("confirm", str(self.file))
        self.assertEqual(out["plan_status"], "draft")

    def test_a_changed_contract_starts_a_new_count_of_rejections(self):
        self.cli("confirm", str(self.file))
        for _ in range(3):
            self.verdict("--rejected")
        self.edit("print a JSON array of items", "print a JSON object")
        self.cli("confirm", str(self.file))
        self.assertEqual(self.checked()["counts"]["rejections"], 0)

    def test_approved_by_hand_is_not_approved(self):
        self.cli("confirm", str(self.file))
        self.edit("status: draft", "status: approved")
        self.assertTrue(any("no reviewer is recorded" in x for x in self.checked()["problems"]))

    def test_plan_edited_after_approval_needs_the_reviewer_again(self):
        self.cli("confirm", str(self.file))
        self.verdict("--approved")
        self.assertEqual(self.checked()["status"], "ok")
        self.edit("Check: the existing tests pass unchanged.", "Check (manual): someone looks.")
        self.assertTrue(any("changed after the reviewer approved" in x for x in self.checked()["problems"]))

    def test_an_edited_plan_can_be_approved_again(self):
        self.cli("confirm", str(self.file))
        self.verdict("--approved")
        self.edit("Check: the existing tests pass unchanged.", "Check: the old tests pass unchanged.")
        code, out = self.verdict("--approved")
        self.assertEqual((code, out["status"]), (0, "ok"))
        self.assertEqual(self.checked()["status"], "ok")

    def test_a_rejection_clears_the_old_approval(self):
        self.cli("confirm", str(self.file))
        self.verdict("--approved")
        self.verdict("--rejected")
        self.edit("status: draft", "status: approved")
        self.assertTrue(any("no reviewer is recorded" in x for x in self.checked()["problems"]))

    def test_unknown_family_is_refused(self):
        self.cli("confirm", str(self.file))
        code, out = self.verdict("--approved", reviewer="someone/mystery-model")
        self.assertEqual((code, out["status"]), (1, "refused"))

    def test_confirm_on_a_plan_without_frontmatter_leaves_it_valid(self):
        self.file.write_text(self.PLAN.split("---\n", 2)[2], encoding="utf-8")
        self.cli("confirm", str(self.file))
        res = self.checked()
        self.assertEqual((res["status"], res["plan_status"], res["contract_status"]), ("ok", "draft", "confirmed"))


if __name__ == "__main__":
    unittest.main()
