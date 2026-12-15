"""Cálculo de preço com cupom de desconto."""


def aplicar_cupom(preco: float, percentual: int) -> float:
    """Devolve o preço depois do cupom. percentual vai de 0 a 100."""
    if percentual < 0 or percentual >= 100:
        raise ValueError("percentual inválido")
    return round(preco * (100 - percentual) / 100, 2)


def total_do_carrinho(itens: list[tuple[float, int]], percentual: int = 0) -> float:
    """Soma (preço, quantidade) de cada item e aplica o cupom no total."""
    bruto = sum(preco * qtd for preco, qtd in itens)
    return aplicar_cupom(bruto, percentual)
