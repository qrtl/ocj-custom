# Copyright 2026 Quartile (https://www.quartile.co)
# License LGPL-3.0 or later (https://www.gnu.org/licenses/lgpl).

from odoo.exceptions import UserError
from odoo.tests import new_test_user

from odoo.addons.base.tests.common import BaseCommon


class TestStockLot(BaseCommon):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        Status = cls.env["stock.lot.quality.status"]
        cls.status_new = Status.search([("is_default", "=", True)], limit=1)
        cls.status_new = cls.status_new or Status.create(
            {"name": "New", "is_default": True}
        )
        cls.status_wait = Status.create({"name": "Waiting"})
        cls.product = cls.env["product.product"].create(
            {"name": "Test Serial Product", "is_storable": True, "tracking": "serial"}
        )
        cls.lot = cls.env["stock.lot"].create(
            {
                "name": "SN-QS",
                "product_id": cls.product.id,
                "quality_status_id": cls.status_new.id,
            }
        )
        groups = "stock.group_stock_user,stock.group_production_lot"
        cls.user = new_test_user(cls.env, login="qs_user", groups=groups)
        cls.manager = new_test_user(
            cls.env, login="qs_manager", groups=groups + ",stock.group_stock_manager"
        )

    def test_user_cannot_change(self):
        with self.assertRaises(UserError):
            self.lot.with_user(self.user).quality_status_id = self.status_wait
        self.assertEqual(self.lot.quality_status_id, self.status_new)

    def test_user_writes_without_changing(self):
        # Only an actual change is refused: forms save the unchanged status too.
        lot = self.lot.with_user(self.user)
        lot.write({"quality_status_id": self.status_new.id, "ref": "R1"})
        self.assertEqual(lot.ref, "R1")

    def test_user_creates_with_default_status_only(self):
        # A receipt creates serials without a status; the lot form sends the default.
        Lot = self.env["stock.lot"].with_user(self.user)
        lot = Lot.create({"name": "SN-QS2", "product_id": self.product.id})
        self.assertEqual(lot.quality_status_id, self.status_new)
        vals = {"name": "SN-QS3", "product_id": self.product.id}
        Lot.create(dict(vals, quality_status_id=self.status_new.id))
        with self.assertRaises(UserError):
            Lot.create(dict(vals, name="SN-QS4", quality_status_id=self.status_wait.id))

    def test_manager_changes(self):
        self.lot.with_user(self.manager).quality_status_id = self.status_wait
        self.assertEqual(self.lot.quality_status_id, self.status_wait)
        lot = (
            self.env["stock.lot"]
            .with_user(self.manager)
            .create(
                {
                    "name": "SN-QS5",
                    "product_id": self.product.id,
                    "quality_status_id": self.status_wait.id,
                }
            )
        )
        self.assertEqual(lot.quality_status_id, self.status_wait)
