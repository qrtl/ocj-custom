# Copyright 2026 Quartile (https://www.quartile.co)
# License LGPL-3.0 or later (https://www.gnu.org/licenses/lgpl).

from odoo import fields, models


class StockLotAssetCategory(models.Model):
    _inherit = "stock.lot.asset.category"

    capitalize = fields.Boolean(
        help="Serial numbers of this asset category are capitalised at their "
        "first installation.",
    )
