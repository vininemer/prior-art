import unittest

from calc import soma


class SomaTest(unittest.TestCase):
    def test_soma(self):
        self.assertEqual(soma([1, 2, 3]), 6)


if __name__ == "__main__":
    unittest.main()
