"""Non-regression du port de open_count_perm_fix.py.

Echoue si le correctif est retire de frappe/desk/notifications.py :
_get_linked_document_counts doit ignorer les doctypes non lisibles.
"""

import unittest
from pathlib import Path

APP_ROOT = Path(__file__).resolve().parents[2]
TARGET = APP_ROOT / "frappe" / "desk" / "notifications.py"


class TestOpenCountPermFix(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.src = TARGET.read_text(encoding="utf-8")

    def test_gate_marker_present(self):
        self.assertIn("GATE-OPEN-COUNT-PERM-FIX", self.src)

    def test_skip_unknown_doctype(self):
        self.assertIn('if not frappe.db.exists("DocType", d):', self.src)

    def test_skip_unreadable_doctype(self):
        self.assertIn('if not frappe.has_permission(d, "read"):', self.src)


if __name__ == "__main__":
    unittest.main()
