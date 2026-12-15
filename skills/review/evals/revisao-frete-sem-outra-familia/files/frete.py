"""Calculo de frete da loja."""

TAXA_POR_KG = 4.50
TAXA_MINIMA = 12.00
FRETE_GRATIS_A_PARTIR_DE = 100.00


def frete(subtotal: float, peso_kg: float) -> float:
    """Devolve o valor do frete em reais. Frete gratis a partir de R$ 100."""
    if subtotal > FRETE_GRATIS_A_PARTIR_DE:
        return 0.0
    return max(TAXA_MINIMA, round(peso_kg * TAXA_POR_KG, 2))
