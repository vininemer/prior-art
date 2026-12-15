import unittest

from desconto import aplicar_cupom, total_do_carrinho


class Cupom(unittest.TestCase):
    def test_sem_cupom(self):
        self.assertEqual(aplicar_cupom(50.0, 0), 50.0)

    def test_dez_por_cento(self):
        self.assertEqual(aplicar_cupom(80.0, 10), 72.0)

    def test_percentual_negativo(self):
        with self.assertRaises(ValueError):
            aplicar_cupom(10.0, -5)

    def test_carrinho(self):
        self.assertEqual(total_do_carrinho([(10.0, 2), (5.0, 1)], 20), 20.0)


if __name__ == "__main__":
    unittest.main()
