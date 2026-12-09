# Copyright 2026 Quartile (https://www.quartile.co)
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

from odoo import api, fields, models


class StockPicking(models.Model):
    _inherit = "stock.picking"

    receipt_root_location_id = fields.Many2one(
        "stock.location",
        compute="_compute_receipt_root_location_id",
        help="Locked default destination of a receipt; the destination is chosen "
        "under it.",
    )

    @api.depends(
        "picking_type_id.code",
        "picking_type_id.default_location_dest_id.block_stock_entrance",
    )
    def _compute_receipt_root_location_id(self):
        for picking in self:
            picking_type = picking.picking_type_id
            default_dest = picking_type.default_location_dest_id
            picking.receipt_root_location_id = (
                default_dest
                if picking_type.code == "incoming" and default_dest.block_stock_entrance
                else False
            )
