"""Non-regression du port de cart_delivery_label_fix.py.

Echoue si le correctif est retire de frappe/public/scss/website/index.scss :
le span .tooltip-content du champ delivery_date du panier doit etre masque.
"""

import unittest
from pathlib import Path

APP_ROOT = Path(__file__).resolve().parents[2]
TARGET = APP_ROOT / "frappe" / "public" / "scss" / "website" / "index.scss"


class TestCartDeliveryLabelFix(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.src = TARGET.read_text(encoding="utf-8")

    def test_gate_marker_present(self):
        self.assertIn("GATE-CART-DELIVERY-LABEL", self.src)

    def test_tooltip_content_hidden_on_delivery_date(self):
        self.assertIn("#delivery_date .frappe-control > .tooltip-content", self.src)
        self.assertIn("display: none !important;", self.src)


if __name__ == "__main__":
    unittest.main()
