# Copyright 2026 Quartile (https://www.quartile.co)
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

from odoo import Command
from odoo.exceptions import ValidationError
from odoo.tests import Form, tagged

from odoo.addons.commission_oca.tests.test_commission import TestCommissionBase


@tagged("post_install", "-at_install")
class TestAccountCommissionManualAmount(TestCommissionBase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.commission = cls.commission_model.create({"name": "70%", "fix_qty": 70.0})
        cls.agent = cls.res_partner_model.create(
            {
                "name": "Agent",
                "agent": True,
                "settlement": "monthly",
                "commission_id": cls.commission.id,
            }
        )
        cls.partner.commission_agent_ids = cls.agent
        cls.product = cls.env["product.product"].create({"name": "Sold product"})
        cls.invoice = cls.env["account.move"].create(
            {
                "move_type": "out_invoice",
                "partner_id": cls.partner.id,
                "invoice_line_ids": [
                    Command.create({"product_id": cls.product.id, "price_unit": 1000})
                ],
            }
        )
        cls.agent_line = cls.invoice.invoice_line_ids.agent_ids

    def _adjust(self, amount):
        view = "commission_oca.view_commission_mixin_agent_only"
        with Form(self.invoice.invoice_line_ids, view=view) as form:
            with form.agent_ids.edit(0) as agent:
                agent.amount_manual = True
                agent.amount = amount

    def test_amount_is_adjustable_until_settled(self):
        # The quantity would compute the amount again
        self.assertEqual(self.agent_line.amount, 700)
        self._adjust(555)
        self.invoice.invoice_line_ids.quantity = 2
        self.invoice.action_post()
        self.assertEqual(self.agent_line.amount, 555)
        self._adjust(444)
        self.assertEqual(self.invoice.commission_total, 444)
        wizard = self.make_settle_model.create(
            self._get_make_settle_vals(self.agent, period=1)
            | {"settlement_type": "sale_invoice"}
        )
        wizard.action_settle()
        self.assertEqual(self.agent_line.settlement_line_ids.settled_amount, 444)
        for vals in ({"amount": 1}, {"amount_manual": False}):
            with self.assertRaises(ValidationError), self.cr.savepoint():
                self.agent_line.write(vals)
                self.agent_line.flush_recordset()

    def test_untick_manual_computes_the_amount_again(self):
        self._adjust(555)
        self.agent_line.amount_manual = False
        self.assertEqual(self.agent_line.amount, 700)

    def test_only_a_credit_note_takes_the_adjusted_amount(self):
        self._adjust(555)
        copied = self.invoice.copy()
        self.assertEqual(copied.invoice_line_ids.agent_ids.amount, 700)
        self.invoice.action_post()
        refund = self.invoice._reverse_moves()
        refund.action_post()
        self.assertEqual(refund.invoice_line_ids.agent_ids.amount, -555)
