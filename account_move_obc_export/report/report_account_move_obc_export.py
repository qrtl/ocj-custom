# Copyright 2023 Quartile (https://www.quartile.co)
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

import csv
from collections import defaultdict

from odoo import api, models
from odoo.exceptions import UserError
from odoo.tools import date_utils, float_repr

DELIMITER = "OBCD001"  # "*" marks the first row of an OBC entry
DATE = "CSJS005"
REMARKS = "CSJS100"
# Debit and credit column codes, in the order of the values of a row key.
SIDE_COLUMNS = {
    "account": {"dr": "CSJS201", "cr": "CSJS301"},
    "subaccount": {"dr": "CSJS202", "cr": "CSJS302"},
    "department": {"dr": "CSJS200", "cr": "CSJS300"},
    "partner": {"dr": "CSJS208", "cr": "CSJS308"},
    "tax_categ": {"dr": "CSJS203", "cr": "CSJS303"},
    "tax_rate_type": {"dr": "CSJS222", "cr": "CSJS322"},
    "tax_rate": {"dr": "CSJS220", "cr": "CSJS320"},
    # 1 (from the amount before tax) books the given tax amount; 0 books none.
    "tax_calc": {"dr": "CSJS206", "cr": "CSJS306"},
}
BASE_AMOUNT = {"dr": "CSJS213", "cr": "CSJS313"}
TAX_AMOUNT = {"dr": "CSJS214", "cr": "CSJS314"}


class AccountMoveObcCsv(models.AbstractModel):
    _name = "report.account_move_obc_export.report_obc_csv"
    _inherit = "report.report_csv.abstract"
    _description = "OBC CSV Report"

    def _get_fields(self):
        return [
            DELIMITER,
            DATE,
            *[
                codes[drcr]
                for drcr in ("dr", "cr")
                for codes in (
                    SIDE_COLUMNS["department"],
                    SIDE_COLUMNS["account"],
                    SIDE_COLUMNS["subaccount"],
                    SIDE_COLUMNS["tax_categ"],
                    SIDE_COLUMNS["tax_rate_type"],
                    SIDE_COLUMNS["tax_rate"],
                    SIDE_COLUMNS["tax_calc"],
                    SIDE_COLUMNS["partner"],
                    BASE_AMOUNT,
                    TAX_AMOUNT,
                )
            ],
            REMARKS,
        ]

    @api.model
    def _get_entry_key(self, line):
        """Return the (date, journal, is cost of sales) of a journal item's entry."""
        is_cogs = line.display_type == "cogs"
        if is_cogs or line.journal_id.obc_aggregation == "month":
            return date_utils.end_of(line.date, "month"), line.journal_id, is_cogs
        return line.date, line.journal_id, is_cogs

    @api.model
    def _get_department_amounts(self, line, amount):
        """Return [(department, amount)] split by the analytic distribution."""
        department = self.env["account.analytic.account"]
        account = line.account_id.with_company(line.company_id)
        if account.internal_group not in ("income", "expense"):
            return [(department, amount)]
        shares = defaultdict(float)
        for key, percent in (line.analytic_distribution or {}).items():
            analytics = department.browse(int(i) for i in key.split(",")).exists()
            dept = analytics.filtered("obc_department_code")[:1]
            if dept:
                shares[dept] += percent
        shares[department] += max(100 - sum(shares.values()), 0)
        currency = line.company_id.currency_id
        res, rest = [], amount
        for dept, percent in shares.items():
            part = currency.round(amount * percent / 100)
            if not currency.is_zero(part):
                res.append([dept, part])
                rest -= part
        if not res:
            return [(department, amount)]
        res[-1][1] += rest
        return res

    @api.model
    def _get_partner_code(self, line):
        """Return the code of the customer or vendor to export with a journal item."""
        is_invoice_item = (
            line.move_id.is_invoice(include_receipts=True)
            and line.display_type != "cogs"
        )
        if not is_invoice_item and line.account_id.account_type not in (
            "asset_receivable",
            "liability_payable",
        ):
            return ""
        return line.partner_id.commercial_partner_id.ref or ""

    @api.model
    def _get_row_key(self, line, department):
        """Return the values journal items must share to be summed into one row."""
        company = line.company_id
        account = line.account_id.with_company(company)
        # "111.2" is account 111, sub-account 2 in OBC.
        account_code, _sep, subaccount_code = (account.code or "").partition(".")
        tax = line.tax_line_id or line.tax_ids[:1]
        return (
            account_code,
            subaccount_code,
            department.obc_department_code or company.obc_default_department_code or "",
            self._get_partner_code(line),
            # tax_categ '0' means non-taxable (対象外)
            tax.obc_tax_category or "0",
            tax.obc_tax_rate_type or "",
            tax.amount or "",
            # A tax journal item exported on its own carries the tax as its amount.
            1 if tax and not line.tax_line_id else 0,
        )

    @api.model
    def _check_taxes(self, move):
        """Raise if a tax of the entry cannot be exported as OBC expects."""
        multi = move.line_ids.filtered(lambda x: len(x.tax_ids) > 1)
        if multi:
            raise UserError(
                self.env._(
                    "A journal item of %(move)s has more than one tax: %(taxes)s.",
                    move=move.display_name,
                    taxes=", ".join(multi[0].tax_ids.mapped("display_name")),
                )
            )
        untagged = (move.line_ids.tax_ids | move.line_ids.tax_line_id).filtered(
            lambda x: not x.obc_tax_category
        )
        if untagged:
            raise UserError(
                self.env._(
                    "Set the OBC tax category of %(taxes)s, used in %(move)s.",
                    taxes=", ".join(untagged.mapped("display_name")),
                    move=move.display_name,
                )
            )

    @api.model
    def _get_tax_amounts(self, move):
        """Return the tax shares of an entry's journal items, and its lone tax items.

        The shares are {taxed journal item: its share of the entry's tax, as a
        balance}. A tax journal item with no taxed journal item to share it with,
        such as import consumption tax entered alone, is exported on its own.
        """
        res = defaultdict(float)
        lone_tax_lines = self.env["account.move.line"]
        currency = move.company_id.currency_id
        for tax_line in move.line_ids.filtered("tax_line_id"):
            base_lines = move.line_ids.filtered(
                lambda x, tax=tax_line.tax_line_id: tax
                in x.tax_ids._flatten_taxes_and_sort_them()[0]
            ).sorted(lambda x: abs(x.balance))
            total = sum(base_lines.mapped("balance"))
            if currency.is_zero(total):
                lone_tax_lines |= tax_line
                continue
            rest = tax_line.balance
            for base_line in base_lines[:-1]:
                share = currency.round(tax_line.balance * base_line.balance / total)
                res[base_line] += share
                rest -= share
            res[base_lines[-1]] += rest
        return res, lone_tax_lines

    @api.model
    def _get_remarks(self, export, journal, is_cogs):
        text = f"{export.name} {journal.name}"
        if is_cogs:
            text += " " + self.env._("Cost of Sales")
        remarks, width = "", 0
        for char in text:
            # The column holds 40 half-width characters; a full-width one counts two.
            width += len(char.encode("cp932", "replace"))
            if width > 40:
                break
            remarks += char
        return remarks

    def _get_entries(self, export):
        """Return {entry key: {"dr": {row key: [base, tax]}, "cr": {...}}}."""
        entries = defaultdict(
            lambda: {
                "dr": defaultdict(lambda: [0.0, 0.0]),
                "cr": defaultdict(lambda: [0.0, 0.0]),
            }
        )
        for move in export.move_ids:
            self._check_taxes(move)
            tax_amounts, lone_tax_lines = self._get_tax_amounts(move)
            lines = move.line_ids.filtered(lambda x: not x.tax_line_id) | lone_tax_lines
            for line in lines:
                tax = tax_amounts.get(line, 0.0)
                if line.company_currency_id.is_zero(line.balance + tax):
                    continue
                drcr = "dr" if line.balance + tax > 0 else "cr"
                sign = 1 if drcr == "dr" else -1
                entry = entries[self._get_entry_key(line)][drcr]
                for index, amount in enumerate((line.balance * sign, tax * sign)):
                    if not amount:
                        continue
                    for department, part in self._get_department_amounts(line, amount):
                        entry[self._get_row_key(line, department)][index] += part
        return entries

    def _get_rows(self, export, entry_key, sides):
        date, journal, is_cogs = entry_key
        currency = export.company_id.currency_id
        if currency.compare_amounts(
            sum(map(sum, sides["dr"].values())), sum(map(sum, sides["cr"].values()))
        ):
            raise UserError(
                self.env._(
                    "The journal items of %(journal)s on %(date)s do not balance.",
                    journal=journal.display_name,
                    date=date,
                )
            )
        rows = []
        for drcr in ("dr", "cr"):
            items = sorted(sides[drcr].items(), key=lambda x: -sum(x[1]))
            for index, (row_key, (base, tax)) in enumerate(items):
                # The first debit row and the first credit row share the first row.
                if index == 0 and rows:
                    vals = rows[0]
                else:
                    vals = {
                        DATE: date.strftime("%Y/%m/%d"),
                        REMARKS: self._get_remarks(export, journal, is_cogs),
                    }
                    rows.append(vals)
                for codes, value in zip(SIDE_COLUMNS.values(), row_key, strict=True):
                    vals[codes[drcr]] = value
                vals[BASE_AMOUNT[drcr]] = float_repr(base, currency.decimal_places)
                if row_key[-1]:
                    vals[TAX_AMOUNT[drcr]] = float_repr(tax, currency.decimal_places)
        rows[0][DELIMITER] = "*"
        return rows

    def _get_export_rows(self, export):
        entries = self._get_entries(export)
        rows = []
        for entry_key in sorted(
            entries, key=lambda x: (x[0], x[1].sequence, x[1].id, x[2])
        ):
            rows += self._get_rows(export, entry_key, entries[entry_key])
        return rows

    def generate_csv_report(self, writer, data, records):
        writer.writeheader()
        for export in records:
            writer.writerows(self._get_export_rows(export))

    def csv_report_options(self):
        res = super().csv_report_options()
        res["fieldnames"].extend(self._get_fields())
        res["delimiter"] = ","
        res["quoting"] = csv.QUOTE_MINIMAL
        return res
