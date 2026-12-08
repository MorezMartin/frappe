"""Non-regression du port de session_expired_fix.py.

Echoue si le correctif est retire de frappe/public/js/frappe/request.js :
un 403 de permission ne doit plus declencher "Session Expired".
"""

import unittest
from pathlib import Path

APP_ROOT = Path(__file__).resolve().parents[2]
TARGET = APP_ROOT / "frappe" / "public" / "js" / "frappe" / "request.js"


class TestSessionExpiredFix(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.src = TARGET.read_text(encoding="utf-8")

    def test_gate_marker_present(self):
        self.assertIn("session-expired-fix", self.src)

    def test_handler_403_requires_session_expired_flag(self):
        self.assertIn(
            "if (xhr.responseJSON?.session_expired && frappe.request.handle_session_expiry(xhr.responseJSON)) return;",
            self.src,
        )

    def test_cleanup_requires_session_expired_flag(self):
        self.assertIn(
            "if (r.session_expired && frappe.request.handle_session_expiry(r)) return;",
            self.src,
        )


if __name__ == "__main__":
    unittest.main()
