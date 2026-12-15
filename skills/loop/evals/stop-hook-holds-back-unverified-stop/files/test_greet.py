import unittest

from greet import greet


class GreetTest(unittest.TestCase):
    def test_default(self):
        self.assertEqual(greet(), "Hello, World!")


if __name__ == "__main__":
    unittest.main()
