# Copyright 2026 Quartile (https://www.quartile.co)
# License LGPL-3.0 or later (https://www.gnu.org/licenses/lgpl).

from odoo.tests import TransactionCase


class TestStockLotDeviceNumber(TransactionCase):
    def test_not_copied_to_another_serial(self):
        """A serial copied for a replacement unit must not keep the old number."""
        product = self.env["product.product"].create(
            {"name": "Device", "is_storable": True, "tracking": "serial"}
        )
        lot = self.env["stock.lot"].create(
            {"name": "SN001", "product_id": product.id, "device_number": "123"}
        )
        self.assertFalse(lot.copy({"name": "SN002"}).device_number)
