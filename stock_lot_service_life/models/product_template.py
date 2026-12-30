# Copyright 2026 Quartile (https://www.quartile.co)
# License LGPL-3.0 or later (https://www.gnu.org/licenses/lgpl).

from odoo import fields, models


class ProductTemplate(models.Model):
    _inherit = "product.template"

    service_life_years = fields.Integer(
        string="Service Life (Years)",
        help="Years a serial/lot number of this product can be used, counted from "
        "its first receipt.",
    )
