"""Non-regression du port de guest_cookie_fix.py.

Echoue si le correctif est retire de frappe/auth.py :
le cookie `sid` ne doit jamais etre ecrit avec la valeur "Guest".
"""

import unittest
from pathlib import Path

APP_ROOT = Path(__file__).resolve().parents[2]
TARGET = APP_ROOT / "frappe" / "auth.py"


class TestGuestCookieFix(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.src = TARGET.read_text(encoding="utf-8")

    def test_gate_markers_present(self):
        self.assertIn("GATE-GUEST-COOKIE-FIX", self.src)
        self.assertIn("GATE-GUEST-COOKIE-CLEANUP", self.src)

    def test_sid_guest_never_written(self):
        self.assertIn('if frappe.session.sid and frappe.session.sid != "Guest":', self.src)

    def test_stale_guest_cookie_cleaned_up(self):
        self.assertIn('elif frappe.session.sid == "Guest"', self.src)
        self.assertIn('frappe.local.cookie_manager.delete_cookie("sid")', self.src)


if __name__ == "__main__":
    unittest.main()
