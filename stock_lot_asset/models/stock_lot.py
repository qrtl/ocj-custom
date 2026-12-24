# Copyright 2026 Quartile (https://www.quartile.co)
# License LGPL-3.0 or later (https://www.gnu.org/licenses/lgpl).

from dateutil.relativedelta import relativedelta

from odoo import api, fields, models
from odoo.exceptions import UserError


class StockLot(models.Model):
    _inherit = "stock.lot"

    asset_value = fields.Monetary(
        string="Acquisition Value",
        currency_field="asset_currency_id",
        tracking=True,
        help="Stock value moved to the fixed asset account at capitalisation.",
    )
    asset_date = fields.Date(
        string="Capitalisation Date",
        tracking=True,
        help="Date of the first installation; depreciation starts in its month.",
    )
    asset_life_years = fields.Integer(string="Useful Life (Years)", tracking=True)
    asset_closed_date = fields.Date(
        string="Asset Closing Date",
        tracking=True,
        help="Date the serial number left stock for good; depreciation stops there.",
    )
    asset_move_id = fields.Many2one(
        comodel_name="account.move",
        string="Capitalisation Entry",
        readonly=True,
        copy=False,
    )
    asset_currency_id = fields.Many2one(
        comodel_name="res.currency", compute="_compute_asset_currency_id"
    )
    asset_monthly_depreciation = fields.Monetary(
        string="Monthly Depreciation",
        currency_field="asset_currency_id",
        compute="_compute_asset_depreciation",
    )
    asset_accumulated_depreciation = fields.Monetary(
        string="Accumulated Depreciation",
        currency_field="asset_currency_id",
        compute="_compute_asset_depreciation",
    )
    asset_book_value = fields.Monetary(
        string="Book Value",
        currency_field="asset_currency_id",
        compute="_compute_asset_depreciation",
    )
    asset_in_scope = fields.Boolean(
        string="To Capitalise", compute="_compute_asset_in_scope"
    )

    @api.depends("asset_category_id.capitalize", "product_id.product_kind")
    def _compute_asset_in_scope(self):
        for lot in self:
            lot.asset_in_scope = (
                lot.asset_category_id.capitalize
                and lot.product_id.product_kind == "equipment"
            )

    @api.depends("company_id")
    def _compute_asset_currency_id(self):
        for lot in self:
            lot.asset_currency_id = (lot.company_id or self.env.company).currency_id

    @api.depends("asset_value", "asset_date", "asset_life_years", "asset_closed_date")
    def _compute_asset_depreciation(self):
        today = fields.Date.context_today(self)
        for lot in self:
            monthly, accumulated = lot._asset_depreciation_at(
                lot.asset_closed_date or today
            )
            lot.asset_monthly_depreciation = monthly
            lot.asset_accumulated_depreciation = accumulated
            lot.asset_book_value = lot.asset_value - accumulated

    def write(self, vals):
        # stock_lot_installation_status stamps the date below this override
        # when the status becomes Installed, so the status counts as well.
        if not (vals.get("first_installation_date") or "installation_status" in vals):
            return super().write(vals)
        first_time = self.filtered(lambda lot: not lot.first_installation_date)
        res = super().write(vals)
        first_time._capitalize()
        return res

    def _asset_depreciation_at(self, date):
        """Return (monthly amount, accumulated depreciation) as of a date.

        Straight-line by whole months; the month of capitalisation counts in full.
        """
        self.ensure_one()
        months = self.asset_life_years * 12
        if not (self.asset_date and months and self.asset_value):
            return 0, 0
        currency = self.asset_currency_id
        monthly = currency.round(self.asset_value / months)
        delta = relativedelta(date.replace(day=1), self.asset_date.replace(day=1))
        elapsed = delta.years * 12 + delta.months + 1
        if elapsed >= months:
            return monthly, self.asset_value
        return monthly, max(0, monthly * elapsed)

    def _asset_refusal(self):
        """Return why the serial number cannot be capitalised, or False."""
        self.ensure_one()
        product = self.product_id
        category = product.categ_id
        if not product.lot_valuated:
            return self.env._("The product is not valuated by lot/serial number.")
        if product.cost_method != "average":
            return self.env._("The costing method of the product category is not AVCO.")
        if not self.env.company.lot_asset_journal_id:
            return self.env._("The company has no serial capitalisation journal.")
        if not category._lot_asset_setting("property_lot_asset_account_id"):
            return self.env._("The product category has no serial asset account.")
        if not category._lot_asset_setting("lot_asset_life_years"):
            return self.env._("The product category has no serial asset useful life.")
        if self.asset_currency_id.is_zero(self.total_value):
            return self.env._("The serial number has no stock value.")
        return False

    def _asset_move_vals(self, value, date):
        self.ensure_one()
        product = self.product_id
        category = product.categ_id
        label = self.env._(
            "Capitalisation of %(lot)s (%(product)s)",
            lot=self.name,
            product=product.display_name,
        )
        line = {"name": label, "product_id": product.id}
        return {
            "journal_id": self.env.company.lot_asset_journal_id.id,
            "date": date,
            "ref": label,
            "line_ids": [
                fields.Command.create(
                    {
                        **line,
                        "account_id": category._lot_asset_setting(
                            "property_lot_asset_account_id"
                        ).id,
                        "debit": value,
                    }
                ),
                fields.Command.create(
                    {
                        **line,
                        "account_id": product._get_product_accounts()[
                            "stock_valuation"
                        ].id,
                        "credit": value,
                    }
                ),
            ],
        }

    def _capitalize(self):
        """Move the stock value of installed serial numbers to the asset account.

        A serial number that cannot be capitalised gets the reason as a note
        and stays as it is, so the stock operation that installed it goes on.
        """
        for lot in self.sudo():
            if (
                lot.asset_date
                or not lot.first_installation_date
                or not lot.asset_in_scope
            ):
                continue
            lot = lot.with_company(lot.company_id or self.env.company)
            reason = lot._asset_refusal()
            if not reason:
                try:
                    with self.env.cr.savepoint():
                        lot._capitalize_one()
                except UserError as error:
                    reason = str(error)
            if reason:
                lot.message_post(
                    body=self.env._("Not capitalised: %(reason)s", reason=reason)
                )

    def _capitalize_one(self):
        self.ensure_one()
        value = self.total_value
        date = fields.Date.context_today(
            self.with_context(tz=self.env.company._get_company_tz()),
            self.first_installation_date,
        )
        move = self.env["account.move"].create(self._asset_move_vals(value, date))
        move.action_post()
        self.write(
            {
                "asset_value": value,
                "asset_date": date,
                "asset_life_years": self.product_id.categ_id._lot_asset_setting(
                    "lot_asset_life_years"
                ),
                "asset_move_id": move.id,
            }
        )
        self.standard_price = 0

    def action_capitalize(self):
        self._capitalize()
