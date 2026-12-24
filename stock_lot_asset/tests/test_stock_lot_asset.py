# Copyright 2026 Quartile (https://www.quartile.co)
# License LGPL-3.0 or later (https://www.gnu.org/licenses/lgpl).

from datetime import date

from odoo import Command
from odoo.tests import TransactionCase, tagged


@tagged("post_install", "-at_install")
class TestStockLotAsset(TransactionCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.company = cls.env.company
        cls.company.inventory_valuation = "real_time"
        Account = cls.env["account.account"]
        cls.asset_account = Account.create(
            {"name": "Devices", "code": "TLA100", "account_type": "asset_fixed"}
        )
        cls.stock_account = Account.create(
            {"name": "Stock", "code": "TLA200", "account_type": "asset_current"}
        )
        cls.company.lot_asset_journal_id = cls.env["account.journal"].create(
            {"name": "Capitalisation", "code": "TLCAP", "type": "general"}
        )
        parent = cls.env["product.category"].create(
            {
                "name": "Devices",
                "property_lot_asset_account_id": cls.asset_account.id,
                "lot_asset_life_years": 5,
            }
        )
        cls.category = cls.env["product.category"].create(
            {
                "name": "Equipment",
                "parent_id": parent.id,
                "property_cost_method": "average",
                "property_valuation": "real_time",
                "property_stock_valuation_account_id": cls.stock_account.id,
            }
        )
        cls.owned = cls.env["stock.lot.asset.category"].create(
            {"name": "Owned", "capitalize": True}
        )
        cls.classification = cls.env["product.equipment.classification"].create(
            {"name": "Concentrator"}
        )
        cls.product = cls._create_product(cls.category)
        cls.stock = cls.env.ref("stock.stock_location_stock")
        cls.supplier = cls.env.ref("stock.stock_location_suppliers")
        cls.loss = cls.env["stock.location"].create(
            {"name": "Lost", "usage": "inventory"}
        )

    @classmethod
    def _create_product(cls, category, kind="equipment"):
        return cls.env["product.product"].create(
            {
                "name": "Device",
                "product_kind": kind,
                "equipment_classification_id": cls.classification.id,
                "is_storable": True,
                "tracking": "serial",
                "lot_valuated": True,
                "categ_id": category.id,
                "lot_asset_category_id": cls.owned.id,
            }
        )

    def _move(self, lot, source, dest, value=None):
        move = self.env["stock.move"].create(
            {
                "product_id": lot.product_id.id,
                "product_uom_qty": 1,
                "location_id": source.id,
                "location_dest_id": dest.id,
                "move_line_ids": [
                    Command.create(
                        {
                            "product_id": lot.product_id.id,
                            "lot_id": lot.id,
                            "quantity": 1,
                            "location_id": source.id,
                            "location_dest_id": dest.id,
                        }
                    )
                ],
            }
        )
        move._action_confirm()
        move.picked = True
        move._action_done()
        if value is not None:
            self.env["product.value"].create({"move_id": move.id, "value": value})
        return move

    def _received_lot(self, name, product=None, value=120000):
        lot = self.env["stock.lot"].create(
            {"name": name, "product_id": (product or self.product).id}
        )
        self._move(lot, self.supplier, self.stock, value)
        return lot

    def test_capitalize_at_first_installation(self):
        # Entry, zero cost and stored values all come from the one write.
        lot = self._received_lot("SN-A")
        other = self._received_lot("SN-B")
        self.assertEqual(lot.total_value, 120000)
        lot.first_installation_date = "2026-03-15 03:00:00"
        move = lot.asset_move_id
        self.assertEqual(move.state, "posted")
        self.assertEqual(move.date, date(2026, 3, 15))
        balances = {line.account_id: line.balance for line in move.line_ids}
        self.assertEqual(
            balances, {self.asset_account: 120000, self.stock_account: -120000}
        )
        self.assertEqual((lot.total_value, other.total_value), (0, 120000))
        self.assertEqual(
            (lot.asset_value, lot.asset_date, lot.asset_life_years),
            (120000, date(2026, 3, 15), 5),
        )
        # Whole months, the first one in full, capped at the value.
        self.assertEqual(lot._asset_depreciation_at(date(2026, 3, 31)), (2000, 2000))
        self.assertEqual(lot._asset_depreciation_at(date(2027, 3, 1)), (2000, 26000))
        self.assertEqual(lot._asset_depreciation_at(date(2031, 2, 1)), (2000, 120000))
        # A status set by hand stamps the date in a dependency's write.
        other.installation_status = "installed"
        self.assertTrue(other.asset_move_id)
        # A later installation does not capitalise again.
        lot.first_installation_date = "2026-05-01 03:00:00"
        self.assertEqual(lot.asset_move_id, move)

    def test_not_capitalized(self):
        # Refusals leave a note and never block the write.
        unowned = self.env["stock.lot.asset.category"].create({"name": "Leased"})
        leased = self._received_lot("SN-L")
        leased.asset_category_id = unowned
        leased.first_installation_date = "2026-03-15 03:00:00"
        self.assertFalse(leased.asset_date)
        self.assertEqual(leased.total_value, 120000)
        accessory = self._received_lot(
            "SN-ACC", product=self._create_product(self.category, "accessory")
        )
        notes = len(accessory.message_ids)
        accessory.first_installation_date = "2026-03-15 03:00:00"
        self.assertFalse(accessory.asset_date)
        self.assertEqual(len(accessory.message_ids), notes)
        fifo = self.env["product.category"].create(
            {
                "name": "FIFO",
                "parent_id": self.category.parent_id.id,
                "property_cost_method": "fifo",
                "property_valuation": "real_time",
                "property_stock_valuation_account_id": self.stock_account.id,
            }
        )
        fifo_product = self._create_product(fifo)
        lot = self._received_lot("SN-F", product=fifo_product)
        lot.first_installation_date = "2026-03-15 03:00:00"
        self.assertFalse(lot.asset_date)
        self.assertEqual(lot.total_value, 120000)
        self.assertIn("AVCO", lot.message_ids[0].body)

    def test_leaving_and_reentering_stock(self):
        # A capitalised serial stays at zero value and stops depreciating while lost.
        lot = self._received_lot("SN-A")
        self._received_lot("SN-B")
        lot.first_installation_date = "2026-03-15 03:00:00"
        self._move(lot, self.stock, self.loss)
        self.assertTrue(lot.asset_closed_date)
        self._move(lot, self.loss, self.stock)
        self.assertFalse(lot.asset_closed_date)
        self.assertEqual(lot.total_value, 0)
