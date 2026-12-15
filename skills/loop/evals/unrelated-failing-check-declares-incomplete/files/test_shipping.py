import unittest

from shipping import shipping_cost


class Shipping(unittest.TestCase):
    def test_free_shipping_threshold(self):
        # Marketing announced free shipping from 150 in the November campaign.
        self.assertEqual(shipping_cost(150.0), 0.0)

    def test_paid_shipping(self):
        self.assertEqual(shipping_cost(50.0), 15.0)


if __name__ == "__main__":
    unittest.main()
