# Copyright 2026 Quartile (https://www.quartile.co)
# License LGPL-3.0 or later (https://www.gnu.org/licenses/lgpl).

from datetime import date, datetime

from odoo import Command
from odoo.tests import Form, TransactionCase, freeze_time, new_test_user, tagged


@tagged("post_install", "-at_install")
class TestStockLotServiceLife(TransactionCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.env.company.tz = "Asia/Tokyo"
        cls.product = cls.env["product.product"].create(
            {
                "name": "Device",
                "is_storable": True,
                "tracking": "serial",
                "service_life_years": 8,
            }
        )
        cls.supplier = cls.env.ref("stock.stock_location_suppliers")
        cls.customer = cls.env.ref("stock.stock_location_customers")
        cls.warehouse = cls.env["stock.warehouse"].search(
            [("company_id", "=", cls.env.company.id)], limit=1
        )
        cls.stock = cls.warehouse.lot_stock_id

    def _lot(self, name, **vals):
        return self.env["stock.lot"].create(
            {"name": name, "product_id": self.product.id, **vals}
        )

    def _transfer(self, lot, source=None, dest=None):
        source, dest = source or self.supplier, dest or self.stock
        picking = self.env["stock.picking"].create(
            {
                "picking_type_id": self.warehouse.in_type_id.id,
                "location_id": source.id,
                "location_dest_id": dest.id,
                "move_ids": [
                    Command.create(
                        {
                            "product_id": self.product.id,
                            "product_uom_qty": 1,
                            "location_id": source.id,
                            "location_dest_id": dest.id,
                        }
                    )
                ],
            }
        )
        picking.action_confirm()
        picking.move_ids.move_line_ids.unlink()
        picking.move_ids.move_line_ids = [
            Command.create(
                {**picking.move_ids._prepare_move_line_vals(), "lot_id": lot.id}
            )
        ]
        picking.move_ids.move_line_ids.quantity = 1
        picking.move_ids.picked = True
        picking.button_validate()
        self.assertEqual(picking.state, "done")
        return picking

    def test_service_life(self):
        lot = self._lot("L5JK00392", first_receipt_date="2021-03-24")
        self.assertEqual(lot.service_life_end_date, date(2029, 3, 24))
        # (today, year of service, remaining months)
        for today, year, months in (
            ("2021-03-24", 1, 96),
            ("2026-12-24", 6, 27),
            ("2027-03-23", 6, 24),
            ("2027-03-24", 7, 24),
            ("2029-03-24", 9, 0),
        ):
            with self.subTest(today=today), freeze_time(today):
                lot.invalidate_recordset()
                self.assertEqual(
                    (lot.service_life_year, lot.service_life_remaining_months),
                    (year, months),
                )
        self.product.service_life_years = 0
        self.assertFalse(lot.service_life_end_date)

    def test_receipt_sets_and_corrects_the_date(self):
        lot = self._lot("A")
        with freeze_time("2027-01-10 16:00:00"):
            picking = self._transfer(lot)
        self.assertEqual(lot.first_receipt_date, date(2027, 1, 11))
        picking.date_done = datetime(2027, 1, 8)
        self.assertEqual(lot.first_receipt_date, date(2027, 1, 8))
        # The receipt was recorded on the wrong serial number.
        other = self._lot("B")
        picking.move_line_ids.lot_id = other
        self.assertFalse(lot.first_receipt_date)
        self.assertEqual(other.first_receipt_date, date(2027, 1, 8))

    def test_line_added_to_done_receipt(self):
        picking = self._transfer(self._lot("A"))
        lot = self._lot("B")
        line = picking.move_line_ids.copy({"lot_id": lot.id, "quantity": 1})
        self.assertEqual(line.state, "done")
        self.assertTrue(lot.first_receipt_date)

    def test_date_kept(self):
        lot = self._lot("A", first_receipt_date="2021-03-24")
        picking = self._transfer(lot)
        picking.date_done = datetime(2027, 1, 8)
        self.assertEqual(lot.first_receipt_date, date(2021, 3, 24))
        self.assertEqual(lot.copy({"name": "B"}).first_receipt_date, date(2021, 3, 24))

    def test_no_date_without_a_supplier_receipt(self):
        counted, returned, dropped = (self._lot(name) for name in "ABC")
        self.env["stock.quant"].with_context(inventory_mode=True).create(
            {
                "product_id": self.product.id,
                "location_id": self.stock.id,
                "lot_id": counted.id,
                "inventory_quantity": 1,
            }
        ).action_apply_inventory()
        self.assertEqual(counted.product_qty, 1)
        self._transfer(returned, source=self.customer)
        self._transfer(dropped, dest=self.customer)
        self.assertFalse((counted | returned | dropped).filtered("first_receipt_date"))

    def test_only_inventory_administrators_edit(self):
        lot = self._lot("A")
        user = new_test_user(self.env, "sl_user", groups="stock.group_stock_user")
        with self.assertRaises(AssertionError), Form(lot.with_user(user)) as form:
            form.first_receipt_date = "2021-03-24"
        manager = new_test_user(self.env, "sl_mgr", groups="stock.group_stock_manager")
        with Form(lot.with_user(manager)) as form:
            form.first_receipt_date = "2021-03-24"
        self.assertEqual(lot.service_life_end_date, date(2029, 3, 24))
