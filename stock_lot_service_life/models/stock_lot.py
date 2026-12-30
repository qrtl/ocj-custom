# Copyright 2026 Quartile (https://www.quartile.co)
# License LGPL-3.0 or later (https://www.gnu.org/licenses/lgpl).

from datetime import UTC
from zoneinfo import ZoneInfo

from dateutil.relativedelta import relativedelta

from odoo import api, fields, models


class StockLot(models.Model):
    _inherit = "stock.lot"

    first_receipt_date = fields.Date(
        tracking=True,
        help="Date of the first receipt from a supplier; the service life is "
        "counted from it.",
    )
    service_life_years = fields.Integer(related="product_id.service_life_years")
    service_life_end_date = fields.Date(
        string="End of Service Life",
        compute="_compute_service_life_end_date",
        store=True,
    )
    service_life_year = fields.Integer(
        string="Year of Service",
        compute="_compute_service_life_progress",
        help="1 in the first year after the first receipt, 2 in the second.",
    )
    service_life_remaining_months = fields.Integer(
        string="Remaining Life (Months)",
        compute="_compute_service_life_progress",
        help="Whole months left until the end of the service life.",
    )

    @api.depends("first_receipt_date", "product_id.service_life_years")
    def _compute_service_life_end_date(self):
        for lot in self:
            years = lot.product_id.service_life_years
            lot.service_life_end_date = (
                lot.first_receipt_date
                and years > 0
                and lot.first_receipt_date + relativedelta(years=years)
            )

    @api.depends("first_receipt_date", "service_life_end_date")
    def _compute_service_life_progress(self):
        today = self.env.company._get_company_today()
        for lot in self:
            start, end = lot.first_receipt_date, lot.service_life_end_date
            lot.service_life_year = (
                relativedelta(today, start).years + 1 if start and start <= today else 0
            )
            left = relativedelta(end, today) if end and end > today else None
            lot.service_life_remaining_months = (
                left.years * 12 + left.months if left else 0
            )

    def _get_recorded_receipt_dates(self):
        """Return the date of the earliest supplier receipt per lot."""
        groups = (
            self.env["stock.move.line"]
            .sudo()
            ._read_group(
                [
                    ("lot_id", "in", self.ids),
                    ("state", "=", "done"),
                    ("quantity", ">", 0),
                    ("location_id.usage", "=", "supplier"),
                    ("location_dest_id.usage", "in", ("internal", "transit")),
                ],
                ["lot_id"],
                ["date:min"],
            )
        )
        dates = {}
        for lot, date in groups:
            company = lot.sudo().company_id or self.env.company
            tz = ZoneInfo(company._get_company_tz())
            dates[lot] = date.replace(tzinfo=UTC).astimezone(tz).date()
        return dates

    def _update_first_receipt_date(self, previous):
        """Follow the recorded receipt, unless the date was set apart from it."""
        recorded = self._get_recorded_receipt_dates()
        for lot in self.sudo():
            current = lot.first_receipt_date
            date = recorded.get(lot, False)
            if current != date and (not current or current == previous.get(lot)):
                lot.first_receipt_date = date
