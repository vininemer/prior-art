"""Shipping cost rules."""

FREE_SHIPPING_FROM = 200.0


def shipping_cost(order_total: float) -> float:
    return 0.0 if order_total >= FREE_SHIPPING_FROM else 15.0
