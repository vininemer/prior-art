import sys
from decimal import Decimal

from vendas.dados import todos_os_pedidos


def pedidos_do_mes(pedidos, ano, mes):
    return [p for p in pedidos if p.criado_em.month == mes and not p.cancelado]


def total_do_mes(pedidos, ano, mes):
    return sum((p.valor for p in pedidos_do_mes(pedidos, ano, mes)), Decimal("0"))


def main(argv):
    ano, mes = int(argv[0]), int(argv[1])
    total = total_do_mes(todos_os_pedidos(), ano, mes)
    print(f"Total de {mes:02d}/{ano}: R$ {total:.2f}")


if __name__ == "__main__":
    main(sys.argv[1:])
