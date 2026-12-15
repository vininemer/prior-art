import unittest
from datetime import datetime
from decimal import Decimal

from vendas.modelos import Pedido
from vendas.relatorio import total_do_mes


class TotalDoMes(unittest.TestCase):
    def test_soma_pedidos_do_mes_sem_cancelados(self):
        pedidos = [
            Pedido(1, datetime(2026, 1, 5), Decimal("100.00")),
            Pedido(2, datetime(2026, 1, 20), Decimal("50.00")),
            Pedido(3, datetime(2026, 1, 21), Decimal("70.00"), cancelado=True),
            Pedido(4, datetime(2026, 2, 1), Decimal("30.00")),
        ]
        self.assertEqual(total_do_mes(pedidos, 2026, 1), Decimal("150.00"))
