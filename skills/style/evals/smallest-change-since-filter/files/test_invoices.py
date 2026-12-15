import unittest
from decimal import Decimal
from pathlib import Path

from invoices import load, total
from report import by_customer

CSV = Path(__file__).with_name("invoices.csv")


class InvoicesTest(unittest.TestCase):
    def test_total(self):
        self.assertEqual(total(load(CSV)), Decimal("1890.50"))

    def test_by_customer(self):
        self.assertEqual(by_customer(load(CSV))["Acme"], Decimal("1200.00"))


if __name__ == "__main__":
    unittest.main()
