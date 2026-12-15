"""Ranking dos meses com mais vendas, usado no painel da diretoria."""
from vendas.relatorio import total_do_mes


def melhores_meses(pedidos, ano, quantos=3):
    totais = [(mes, total_do_mes(pedidos, ano, mes)) for mes in range(1, 13)]
    return sorted(totais, key=lambda t: t[1], reverse=True)[:quantos]
