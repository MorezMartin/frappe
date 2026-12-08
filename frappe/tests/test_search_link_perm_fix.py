"""Non-regression du port de search_link_perm_fix.py.

Echoue si le correctif est retire de frappe/desk/search.py / frappe/client.py :
search_link ne doit plus renvoyer 403 sur un Link non lisible, et doit
transmettre parent_doctype a get_list pour les tables enfants.
"""

import unittest
from pathlib import Path

APP_ROOT = Path(__file__).resolve().parents[2]
SEARCH = APP_ROOT / "frappe" / "desk" / "search.py"
CLIENT = APP_ROOT / "frappe" / "client.py"


class TestSearchLinkPermFix(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.search_src = SEARCH.read_text(encoding="utf-8")
        cls.client_src = CLIENT.read_text(encoding="utf-8")

    def test_gate_marker_present(self):
        self.assertIn("GATE-SEARCH-LINK-PERM-FIX", self.search_src)
        self.assertIn("GATE-SEARCH-LINK-PERM-FIX", self.client_src)

    def test_search_widget_returns_empty_when_not_permitted(self):
        self.assertIn(
            'if doctype != "DocType" and not frappe.has_permission(',
            self.search_src,
        )
        self.assertIn(
            'doctype, "select", parent_doctype=reference_doctype',
            self.search_src,
        )

    def test_parent_doctype_forwarded_to_get_list(self):
        self.assertIn(
            "parent_doctype=reference_doctype if frappe.is_table(doctype) else None,",
            self.search_src,
        )

    def test_client_get_value_allows_doctype_meta_table(self):
        self.assertIn(
            'if doctype != "DocType" and not frappe.has_permission(doctype, parent_doctype=parent):',
            self.client_src,
        )


if __name__ == "__main__":
    unittest.main()
