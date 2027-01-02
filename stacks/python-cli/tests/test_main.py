import unittest

from main import greet


class MainTests(unittest.TestCase):
    def test_greet(self):
        self.assertEqual(greet("reader"), "Hello, reader!")
