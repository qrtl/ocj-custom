# Copyright 2026 Quartile (https://www.quartile.co)
# License LGPL-3.0 or later (https://www.gnu.org/licenses/lgpl).

from odoo import api, models


class StockMoveLine(models.Model):
    _inherit = "stock.move.line"

    @api.model_create_multi
    def create(self, vals_list):
        lines = super().create(vals_list)
        # A line added to a done transfer is done without any further write.
        done = lines.filtered(lambda line: line.state == "done")
        done.lot_id._update_first_receipt_date({})
        return lines

    def write(self, vals):
        # Completing a move ends with a write of the date on its done lines, so
        # this covers the receipt itself as well as its corrections.
        if not {"date", "lot_id", "quantity", "location_id", "location_dest_id"} & set(
            vals
        ):
            return super().write(vals)
        done = self.filtered(lambda line: line.state == "done")
        lots = done.lot_id
        previous = lots._get_recorded_receipt_dates() if lots else {}
        res = super().write(vals)
        lots |= done.lot_id
        if lots:
            lots._update_first_receipt_date(previous)
        return res
