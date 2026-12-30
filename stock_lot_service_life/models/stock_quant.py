# Copyright 2026 Quartile (https://www.quartile.co)
# License LGPL-3.0 or later (https://www.gnu.org/licenses/lgpl).

from odoo import fields, models


class StockQuant(models.Model):
    _inherit = "stock.quant"

    lot_first_receipt_date = fields.Date(related="lot_id.first_receipt_date")
    lot_service_life_year = fields.Integer(
        related="lot_id.service_life_year", string="Year of Service"
    )
    lot_service_life_end_date = fields.Date(related="lot_id.service_life_end_date")
