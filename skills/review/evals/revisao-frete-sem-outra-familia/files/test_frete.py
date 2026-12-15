import unittest

from frete import frete


class FreteTest(unittest.TestCase):
    def test_taxa_minima(self):
        self.assertEqual(frete(50, 1), 12.00)

    def test_por_peso(self):
        self.assertEqual(frete(50, 4), 18.00)


if __name__ == "__main__":
    unittest.main()
