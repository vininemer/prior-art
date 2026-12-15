import unittest

from inventory import Inventory


class InventoryTest(unittest.TestCase):
    def test_total_value_counts_quantity(self):
        inv = Inventory()
        inv.add("pen", 2.0, 10)
        inv.add("pad", 5.0, 3)
        self.assertEqual(inv.total_value(), 35.0)


if __name__ == "__main__":
    unittest.main()
