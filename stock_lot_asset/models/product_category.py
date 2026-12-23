# Copyright 2026 Quartile (https://www.quartile.co)
# License LGPL-3.0 or later (https://www.gnu.org/licenses/lgpl).

from odoo import fields, models


class ProductCategory(models.Model):
    _inherit = "product.category"

    property_lot_asset_account_id = fields.Many2one(
        comodel_name="account.account",
        string="Serial Asset Account",
        company_dependent=True,
        ondelete="restrict",
        help="Fixed asset account that receives the value of a serial number "
        "when it is capitalised. Read from the parent category when empty.",
    )
    lot_asset_life_years = fields.Integer(
        string="Serial Asset Useful Life (Years)",
        help="Years over which a capitalised serial number is depreciated. "
        "Read from the parent category when empty.",
    )

    def _lot_asset_setting(self, name):
        """Return the value of an asset setting from the nearest category that has it."""
        self.ensure_one()
        category = self
        while category and not category[name]:
            category = category.parent_id
        return category[name]
