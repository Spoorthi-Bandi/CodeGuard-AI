import unittest
from src.sample_app import add_numbers, divide_numbers


class TestSampleApp(unittest.TestCase):

    def test_add_numbers(self):
        self.assertEqual(add_numbers(5, 3), 8)

    def test_divide_numbers(self):
        self.assertEqual(divide_numbers(10, 2), 5)

    def test_divide_by_zero(self):
        with self.assertRaises(ZeroDivisionError):
            divide_numbers(10, 0)


if __name__ == "__main__":
    unittest.main()