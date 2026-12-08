"""Non-regression du port de account_menu_dropdown_fix.py.

Echoue si le correctif est retire des 3 fichiers cibles :
navbar web v2 (avatar + dropdown Mon compte), desk_access cote serveur,
logout honore ?redirect-to=.
"""

import unittest
from pathlib import Path

APP_ROOT = Path(__file__).resolve().parents[2]
NAVBAR = APP_ROOT / "frappe" / "templates" / "includes" / "navbar" / "navbar_login.html"
SETTINGS = APP_ROOT / "frappe" / "website" / "doctype" / "website_settings" / "website_settings.py"
LOGOUT = APP_ROOT / "frappe" / "www" / "logout.html"


class TestAccountMenuDropdownFix(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.navbar = NAVBAR.read_text(encoding="utf-8")
        cls.settings = SETTINGS.read_text(encoding="utf-8")
        cls.logout = LOGOUT.read_text(encoding="utf-8")

    def test_gate_markers_present(self):
        self.assertIn("GATE-ACCOUNT-MENU-V2", self.navbar)
        self.assertIn("GATE-ACCOUNT-MENU", self.settings)
        self.assertIn("GATE-ACCOUNT-MENU", self.logout)

    def test_navbar_dropdown_v2(self):
        self.assertIn("btn-account-menu", self.navbar)
        self.assertIn("avatar(frappe.session.user", self.navbar)
        self.assertIn('href="/me"', self.navbar)
        self.assertIn('href="/logout?redirect-to=/"', self.navbar)
        self.assertIn("{% if desk_access %}", self.navbar)
        self.assertIn("frappe.session.user == 'Guest'", self.navbar)

    def test_desk_access_computed_server_side(self):
        self.assertIn('context["desk_access"]', self.settings)
        self.assertIn("is_system_user()", self.settings)

    def test_logout_honors_redirect_to(self):
        self.assertIn('get("redirect-to")', self.logout)
        self.assertIn('window.location.href = redirect_to || "/login"', self.logout)


if __name__ == "__main__":
    unittest.main()
