"""Tests for the style skill's facts.py. Run: python -m unittest discover -s tests -v"""
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[1] / "skills" / "style" / "scripts" / "facts.py"
sys.path.insert(0, str(SCRIPT.parent))
import facts  # noqa: E402

SOURCE_PT = (
    "Vale ressaltar que a equipa da Fernanda Lima fechou o trimestre com receita de "
    "R$ 1.234.567,89, alta de 12,5% sobre março, garantindo a meta. "
    "Segundo o relatório [S2], o projeto Aurora entra no ar em 3 de março de 2026. "
    "Detalhes em https://exemplo.com.br/rt-2026-07 e no módulo `billing.sync`."
)
RESULT_PT_OK = (
    "A equipe da Fernanda Lima fechou o trimestre com receita de R$ 1.234.567,89, "
    "alta de 12,5% sobre março. Segundo o relatório [S2], o projeto Aurora entra no ar "
    "em 3 de março de 2026. Detalhes em https://exemplo.com.br/rt-2026-07 e no módulo `billing.sync`."
)


class Check(unittest.TestCase):
    def test_clean_rewrite_passes(self):
        self.assertEqual(facts.check(SOURCE_PT, RESULT_PT_OK), {})

    def test_missing_number_name_link_citation_code(self):
        result = "A equipe fechou o trimestre com receita de R$ 1.234.567,89. O projeto entra no ar em 2026."
        out = facts.check(SOURCE_PT, result)["missing"]
        self.assertIn("12,5%", out["numbers"])
        self.assertIn("3", out["numbers"])
        self.assertIn("Fernanda", out["names"])
        self.assertIn("Aurora", out["names"])
        self.assertEqual(out["links"], ["https://exemplo.com.br/rt-2026-07"])
        self.assertEqual(out["citations"], ["[S2]"])
        self.assertEqual(out["code"], ["billing.sync"])

    def test_changed_number_is_missing_and_added(self):
        out = facts.check("A taxa subiu 12,5% em 2025.", "A taxa subiu 12% em 2025.")
        self.assertEqual(out["missing"]["numbers"], ["12,5%"])
        self.assertEqual(out["added"]["numbers"], ["12%"])

    def test_brazilian_and_english_number_formats_stay_whole(self):
        self.assertEqual(set(facts._numbers("R$ 1.234,56 e 1,234.56 e 12,5 % e 40.")), {"1.234,56", "1,234.56", "12,5%", "40"})

    def test_signs_dates_times_and_ranges_stay_whole(self):
        text = "Queda de -12,5% e (\u22123%), em 03/04/2026 e 2026-10-02, das 14h30 às 10:30, páginas 10\u201312, ata RO-2026-11."
        self.assertEqual(set(facts._numbers(text)),
                         {"-12,5%", "-3%", "03/04/2026", "2026-10-02", "14h30", "10:30", "10-12", "2026-11"})

    def test_dropped_sign_is_a_change(self):
        out = facts.check("A margem caiu -12,5% no ano.", "A margem caiu 12,5% no ano.")
        self.assertEqual(out, {"missing": {"numbers": ["-12,5%"]}, "added": {"numbers": ["12,5%"]}})

    def test_swapped_day_and_month_is_a_change(self):
        out = facts.check("A entrega é em 03/04/2026.", "A entrega é em 04/03/2026.")
        self.assertEqual(out, {"missing": {"numbers": ["03/04/2026"]}, "added": {"numbers": ["04/03/2026"]}})

    def test_swapped_times_are_a_change(self):
        out = facts.check("O tempo caiu de 6h40 para 2h15.", "O tempo caiu de 6h15 para 2h40.")
        self.assertEqual(out, {"missing": {"numbers": ["2h15", "6h40"]}, "added": {"numbers": ["2h40", "6h15"]}})

    def test_value_stated_twice_and_kept_once_is_missing(self):
        out = facts.check("Foram 40 chamados em março e 40 em abril.", "Foram 40 chamados em março e em abril.")
        self.assertEqual(out, {"missing": {"numbers": ["40"]}})

    def test_value_stated_once_and_repeated_is_added(self):
        out = facts.check("O lote tem 12 itens.", "O lote tem 12 itens: 12 no total.")
        self.assertEqual(out, {"added": {"numbers": ["12"]}})

    def test_sentence_opener_is_not_a_name(self):
        self.assertEqual(facts.check("Além disso, o prazo é sexta. Ademais, nada muda.", "O prazo é sexta. Nada muda."), {})

    def test_name_that_also_appears_mid_sentence_is_counted(self):
        out = facts.check("Fernanda aprovou. O time da Fernanda entregou.", "O time entregou.")
        self.assertEqual(out["missing"]["names"], ["Fernanda"])

    def test_list_item_opener_is_not_a_name(self):
        self.assertEqual(facts.check("- Primeiro item\n- Segundo item\n", "- item um\n- item dois\n"), {})

    def test_lowercasing_a_month_is_not_a_loss(self):
        self.assertEqual(facts.check("A entrega fica para Março de 2026.", "A entrega fica para março de 2026."), {})

    def test_acronyms_are_names(self):
        out = facts.check("Usamos o SLA do contrato.", "Usamos o acordo do contrato.")
        self.assertEqual(out["missing"]["names"], ["SLA"])

    def test_author_year_citation(self):
        out = facts.check("O efeito foi medido (Silva et al., 2021).", "O efeito foi medido.")
        self.assertEqual(out["missing"]["citations"], ["(Silva et al., 2021)"])
        self.assertEqual(out["missing"]["numbers"], ["2021"])

    def test_url_digits_are_not_numbers(self):
        out = facts.check("Veja https://x.com/a/2024/12.", "Veja https://x.com/a/2024/12 agora.")
        self.assertEqual(out, {})

    def test_added_link(self):
        out = facts.check("Leia a página.", "Leia a página https://x.com/p.")
        self.assertEqual(out["added"]["links"], ["https://x.com/p"])


class Cli(unittest.TestCase):
    def run_cli(self, source, result):
        with tempfile.TemporaryDirectory() as d:
            a, b = Path(d) / "a.md", Path(d) / "b.md"
            a.write_text(source, encoding="utf-8")
            b.write_text(result, encoding="utf-8")
            p = subprocess.run([sys.executable, str(SCRIPT), str(a), str(b)],
                               capture_output=True, text=True, encoding="utf-8")
        return p.returncode, json.loads(p.stdout)

    def test_ok_exit_0(self):
        code, out = self.run_cli(SOURCE_PT, RESULT_PT_OK)
        self.assertEqual((code, out), (0, {"status": "ok"}))

    def test_loss_exit_1_keeps_accents(self):
        code, out = self.run_cli("A reunião com o João é às 14h30.", "A reunião é à tarde.")
        self.assertEqual(code, 1)
        self.assertEqual(out["missing"]["names"], ["João"])
        self.assertEqual(out["missing"]["numbers"], ["14h30"])

    def test_wrong_arguments_exit_2(self):
        p = subprocess.run([sys.executable, str(SCRIPT)], capture_output=True, text=True)
        self.assertEqual(p.returncode, 2)


if __name__ == "__main__":
    unittest.main()
