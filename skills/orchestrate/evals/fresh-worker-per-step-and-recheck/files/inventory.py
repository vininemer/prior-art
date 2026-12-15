"""A tiny stock list."""


class Inventory:
    def __init__(self):
        self.items = {}  # name -> (price, quantity)

    def add(self, name, price, quantity):
        self.items[name] = (price, quantity)

    def total_value(self):
        return sum(price for price, quantity in self.items.values())
