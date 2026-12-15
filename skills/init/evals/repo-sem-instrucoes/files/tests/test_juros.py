import unittest

from calc.juros import juros_compostos, juros_simples


class Juros(unittest.TestCase):
    def test_simples(self):
        self.assertEqual(juros_simples(1000, 0.01, 12), 120.0)

    def test_compostos(self):
        self.assertEqual(juros_compostos(1000, 0.01, 12), 126.83)


if __name__ == "__main__":
    unittest.main()
