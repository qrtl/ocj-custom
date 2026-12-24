# Copyright 2026 Quartile (https://www.quartile.co)
# License LGPL-3.0 or later (https://www.gnu.org/licenses/lgpl).

from odoo import fields, models


class StockLot(models.Model):
    _inherit = "stock.lot"

    device_number = fields.Char(
        string="Device Number / PIN Code",
        copy=False,
        index="trigram",
        tracking=True,
        help="The identifier the manufacturer gives the unit besides its serial "
        "number, such as a device number (DN) or a PIN code.",
    )
