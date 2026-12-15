from dataclasses import dataclass
from datetime import datetime
from decimal import Decimal


@dataclass
class Pedido:
    numero: int
    criado_em: datetime
    valor: Decimal
    cancelado: bool = False
