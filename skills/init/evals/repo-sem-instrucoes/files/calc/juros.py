def juros_simples(capital: float, taxa_mensal: float, meses: int) -> float:
    """Juros simples: capital * taxa * meses, com a taxa em fração (0.01 = 1% ao mês)."""
    return round(capital * taxa_mensal * meses, 2)


def juros_compostos(capital: float, taxa_mensal: float, meses: int) -> float:
    """Juros compostos sobre o capital, arredondados em centavos."""
    return round(capital * ((1 + taxa_mensal) ** meses - 1), 2)
