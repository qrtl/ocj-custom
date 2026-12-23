# Copyright 2026 Quartile (https://www.quartile.co)
# License LGPL-3.0 or later (https://www.gnu.org/licenses/lgpl).

from odoo import fields, models


class StockQuant(models.Model):
    _inherit = "stock.quant"

    lot_asset_book_value = fields.Monetary(
        string="Book Value",
        related="lot_id.asset_book_value",
        currency_field="lot_asset_currency_id",
    )
    lot_asset_currency_id = fields.Many2one(related="lot_id.asset_currency_id")
    lot_asset_date = fields.Date(related="lot_id.asset_date")
