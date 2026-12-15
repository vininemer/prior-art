"""Carrega todos os pedidos já feitos (o histórico completo, desde 2023)."""
import csv
from datetime import datetime
from decimal import Decimal
from pathlib import Path

from vendas.modelos import Pedido

ARQUIVO = Path(__file__).with_name("pedidos.csv")


def todos_os_pedidos(arquivo=ARQUIVO):
    with open(arquivo, encoding="utf-8") as f:
        return [
            Pedido(int(l["numero"]), datetime.fromisoformat(l["criado_em"]), Decimal(l["valor"]), l["cancelado"] == "1")
            for l in csv.DictReader(f)
        ]
