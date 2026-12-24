# Copyright 2026 Quartile (https://www.quartile.co)
# License LGPL-3.0 or later (https://www.gnu.org/licenses/lgpl).

from odoo import fields, models
from odoo.exceptions import UserError


class StockLot(models.Model):
    _inherit = "stock.lot"

    def _default_quality_status_id(self):
        return self.env["stock.lot.quality.status"].search(
            [("is_default", "=", True)], limit=1
        )

    quality_status_id = fields.Many2one(
        comodel_name="stock.lot.quality.status",
        string="Quality Status",
        ondelete="restrict",
        tracking=True,
        default=lambda self: self._default_quality_status_id(),
        help="Quality status of this serial/lot number.",
    )

    def write(self, vals):
        if "quality_status_id" in vals and not (
            self.env.su or self.env.user.has_group("stock.group_stock_manager")
        ):
            status_id = vals["quality_status_id"] or False
            if self.filtered(lambda lot: lot.quality_status_id.id != status_id):
                raise UserError(
                    self.env._(
                        "Only an inventory administrator can change the quality "
                        "status of a lot/serial number."
                    )
                )
        return super().write(vals)
