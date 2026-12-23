# Copyright 2026 Quartile (https://www.quartile.co)
# License LGPL-3.0 or later (https://www.gnu.org/licenses/lgpl).

from odoo import fields, models


class StockMove(models.Model):
    _inherit = "stock.move"

    def _action_done(self, cancel_backorder=False):
        moves = super()._action_done(cancel_backorder=cancel_backorder)
        for line in moves.move_line_ids:
            lot = line.lot_id.sudo()
            if not lot.asset_date:
                continue
            leaves = line.location_dest_id.usage == "inventory"
            returns = line.location_id.usage == "inventory"
            if leaves and not lot.asset_closed_date:
                lot.asset_closed_date = fields.Date.context_today(line, line.date)
            elif returns and not leaves:
                lot.asset_closed_date = False
            # A serial coming back into valued stock takes the product's cost.
            if lot.with_company(line.company_id).standard_price:
                lot.with_company(line.company_id).standard_price = 0
        return moves
