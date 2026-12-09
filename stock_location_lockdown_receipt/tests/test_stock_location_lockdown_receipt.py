# Copyright 2026 Quartile (https://www.quartile.co)
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

from types import SimpleNamespace

from odoo.tests import TransactionCase
from odoo.tools.safe_eval import safe_eval


class TestStockLocationLockdownReceipt(TransactionCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.warehouse = cls.env["stock.warehouse"].create(
            {"name": "Locked Office", "code": "LKO"}
        )
        cls.root = cls.warehouse.lot_stock_id
        Location = cls.env["stock.location"]
        cls.person = Location.create({"name": "Person", "location_id": cls.root.id})
        cls.shelf = Location.create({"name": "Shelf", "location_id": cls.person.id})
        cls.locked_child = Location.create(
            {"name": "Locked Child", "location_id": cls.root.id}
        )
        (cls.root | cls.locked_child).block_stock_entrance = True
        cls.open_root = cls.env.ref("stock.warehouse0").lot_stock_id

    def _picking(self, picking_type):
        return self.env["stock.picking"].create({"picking_type_id": picking_type.id})

    def _field(self, xmlid):
        arch = self.env.ref(xmlid)._get_combined_arch()
        return arch.xpath(
            "//field[@name='location_dest_id']"
            "[@groups='stock.group_stock_multi_locations']"
        )[0]

    def _search(self, xmlid, values):
        domain = safe_eval(self._field(xmlid).get("domain"), values)
        return self.env["stock.location"].search(domain)

    def test_receipt_root_location(self):
        warehouse = self.warehouse
        self.assertEqual(
            self._picking(warehouse.in_type_id).receipt_root_location_id, self.root
        )
        for picking_type in (
            warehouse.int_type_id,
            warehouse.out_type_id,
            self.env.ref("stock.warehouse0").in_type_id,
        ):
            self.assertFalse(self._picking(picking_type).receipt_root_location_id)

    def test_destination_domains(self):
        # Fails if an inheritance stops reaching the visible destination field.
        header = "stock.view_picking_form"
        self.assertEqual(
            self._search(header, {"receipt_root_location_id": self.root.id}),
            self.root | self.person | self.shelf | self.locked_child,
        )
        self.assertIn(
            self.open_root, self._search(header, {"receipt_root_location_id": False})
        )
        company = {"company_id": self.root.company_id.id}
        detailed = "stock.view_stock_move_line_detailed_operation_tree"
        values = dict(company, picking_location_dest_id=self.root.id)
        self.assertEqual(
            self._search(detailed, dict(values, picking_code="incoming")),
            self.person | self.shelf,
        )
        self.assertIn(
            self.root, self._search(detailed, dict(values, picking_code="internal"))
        )
        per_move = "stock.view_stock_move_line_operation_tree"
        for code, expected in (
            ("incoming", self.person | self.shelf),
            ("internal", self.root | self.person | self.shelf | self.locked_child),
        ):
            parent = SimpleNamespace(location_dest_id=self.root.id, picking_code=code)
            self.assertEqual(
                self._search(per_move, dict(company, parent=parent)), expected
            )
