# Copyright 2026 Quartile (https://www.quartile.co)
# License LGPL-3.0 or later (https://www.gnu.org/licenses/lgpl).

from odoo import fields, models


class ResCompany(models.Model):
    _inherit = "res.company"

    lot_asset_journal_id = fields.Many2one(
        comodel_name="account.journal",
        string="Serial Capitalisation Journal",
        domain="[('type', '=', 'general')]",
        check_company=True,
        help="Journal of the entry that moves a serial number's value from "
        "stock to the fixed asset account.",
    )
