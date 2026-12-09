# Copyright 2026 Quartile (https://www.quartile.co)
# License LGPL-3.0 or later (https://www.gnu.org/licenses/lgpl).

from odoo.tests import Form, TransactionCase


class TestPartnerBillingPolicy(TransactionCase):
    def test_a_contact_carries_its_company_policy(self):
        company = self.env["res.partner"].create(
            {
                "name": "病院A",
                "is_company": True,
                "billing_scope": "full",
                "prorated_billing": True,
            }
        )
        contact = self.env["res.partner"].create(
            {"name": "請求先担当", "parent_id": company.id, "type": "invoice"}
        )
        self.assertEqual(contact.billing_scope, "full")
        self.assertTrue(contact.prorated_billing)
        # A later change on the company reaches the contact as well.
        company.prorated_billing = False
        self.assertFalse(contact.prorated_billing)

    def test_a_contact_cannot_set_a_policy_of_its_own(self):
        # The sync runs downward only, so an edit on the contact would stick
        # there and silently differ from the company's policy.
        company = self.env["res.partner"].create(
            {"name": "病院B", "is_company": True, "prorated_billing": False}
        )
        contact = self.env["res.partner"].create(
            {"name": "請求先担当", "parent_id": company.id, "type": "invoice"}
        )
        with Form(contact) as form:
            self.assertTrue(form._get_modifier("prorated_billing", "readonly"))
            self.assertTrue(form._get_modifier("billing_scope", "readonly"))

    def test_proration_is_on_by_default(self):
        partner = self.env["res.partner"].create({"name": "病院C"})
        self.assertTrue(partner.prorated_billing)
        self.assertTrue(partner.prorate_installation_month)
        self.assertTrue(partner.prorate_collection_month)

    def test_billing_scope_is_partial_by_default(self):
        partner = self.env["res.partner"].create({"name": "仕入先A"})
        self.assertEqual(partner.billing_scope, "partial")

    def test_a_new_contact_takes_a_company_without_a_billing_scope(self):
        # The company's empty scope must not be replaced by the default.
        company = self.env["res.partner"].create(
            {"name": "仕入先B", "is_company": True, "billing_scope": False}
        )
        contact = self.env["res.partner"].create(
            {"name": "担当", "parent_id": company.id}
        )
        self.assertFalse(contact.billing_scope)

    def test_a_contact_carries_its_company_month_settings(self):
        company = self.env["res.partner"].create(
            {
                "name": "病院D",
                "is_company": True,
                "prorate_installation_month": False,
            }
        )
        contact = self.env["res.partner"].create(
            {"name": "請求先担当", "parent_id": company.id, "type": "invoice"}
        )
        self.assertFalse(contact.prorate_installation_month)
        self.assertTrue(contact.prorate_collection_month)

    def test_a_new_contact_takes_a_company_billed_in_full(self):
        # The company's "off" must reach a contact created later, not be
        # replaced by the field's default.
        company = self.env["res.partner"].create(
            {"name": "病院E", "is_company": True, "prorated_billing": False}
        )
        contact = self.env["res.partner"].create(
            {"name": "請求先担当", "parent_id": company.id, "type": "invoice"}
        )
        self.assertFalse(contact.prorated_billing)
