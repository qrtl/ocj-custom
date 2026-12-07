# Copyright 2026 Quartile (https://www.quartile.co)
# License LGPL-3.0 or later (https://www.gnu.org/licenses/lgpl).

from odoo import fields, models


class StockMove(models.Model):
    _inherit = "stock.move"

    quality_status_id = fields.Many2one(
        comodel_name="stock.lot.quality.status",
        string="Quality Status",
        ondelete="restrict",
        help="Quality status the units of this move are requested or expected in.",
    )

    def _prepare_merge_moves_distinct_fields(self):
        return super()._prepare_merge_moves_distinct_fields() + ["quality_status_id"]

    def _prepare_merge_negative_moves_excluded_distinct_fields(self):
        # A quantity decrease carries no status and must still reduce its move.
        return super()._prepare_merge_negative_moves_excluded_distinct_fields() + [
            "quality_status_id"
        ]
