"""Non-regression du port de perm_cond_parens_fix.py.

Echoue si le correctif est retire de frappe/desk/reportview.py :
la condition de match (user permissions) doit etre parenthesee.
"""

import unittest
from pathlib import Path

APP_ROOT = Path(__file__).resolve().parents[2]
TARGET = APP_ROOT / "frappe" / "desk" / "reportview.py"


class TestPermCondParensFix(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.src = TARGET.read_text(encoding="utf-8")

    def test_gate_marker_present(self):
        self.assertIn("GATE-PERM-COND-PARENS-FIX", self.src)

    def test_match_cond_parenthesized(self):
        self.assertIn('conditions.append(f"({match_cond})")', self.src)
        self.assertNotIn("conditions.append(match_cond)", self.src)


if __name__ == "__main__":
    unittest.main()
