# Copyright 2026 Quartile (https://www.quartile.co)
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

from odoo import api, fields, models


class AccountInvoiceLineAgent(models.Model):
    _inherit = "account.invoice.line.agent"

    amount = fields.Monetary(readonly=False, copy=False)
    amount_manual = fields.Boolean(
        string="Manual",
        copy=False,
        help="Enter the commission amount by hand. Untick to compute it again.",
    )

    @api.depends("amount_manual")
    def _compute_amount(self):
        return super()._compute_amount()

    def _compute_field_value(self, field):
        # Skipped here, as an override of _compute_amount may not call super
        if field.compute == "_compute_amount":
            self = self.filtered(lambda line: not line.amount_manual)
        return super()._compute_field_value(field)

    def copy_data(self, default=None):
        vals_list = super().copy_data(default)
        # Set by core only while it reverses an invoice into a credit note
        if "move_reverse_cancel" not in self.env.context:
            return vals_list
        for line, vals in zip(self, vals_list, strict=True):
            if line.amount_manual:
                vals.update(amount_manual=True, amount=-line.amount)
        return vals_list
