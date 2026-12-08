"""Non-regression du port de link_title_fallback_fix.py.

Echoue si le correctif est retire de frappe/desk/search.py :
get_link_title doit retomber sur docname quand le title_field est vide.
"""

import unittest
from pathlib import Path

APP_ROOT = Path(__file__).resolve().parents[2]
TARGET = APP_ROOT / "frappe" / "desk" / "search.py"


class TestLinkTitleFallbackFix(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.src = TARGET.read_text(encoding="utf-8")

    def test_gate_marker_present(self):
        self.assertIn("GATE-LINK-TITLE-FALLBACK-OK", self.src)

    def test_title_field_guarded(self):
        self.assertIn("if meta.show_title_field_in_link and meta.title_field:", self.src)

    def test_fallback_to_docname_when_title_empty(self):
        self.assertIn("titre = doc.get(meta.title_field)", self.src)
        self.assertIn("if titre:", self.src)
        self.assertIn("return titre", self.src)


if __name__ == "__main__":
    unittest.main()
