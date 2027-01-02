import unittest
from pathlib import Path


class WebTests(unittest.TestCase):
    def test_home_page(self):
        html = (Path(__file__).resolve().parent.parent / "src" / "index.html").read_text(
            encoding="utf-8")
        self.assertIn("<h1>Web starter</h1>", html)
        self.assertIn("Ready", html)
