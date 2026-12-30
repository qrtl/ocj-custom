# Copyright 2026 Quartile (https://www.quartile.co)
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).
{
    "name": "Account Commission Manual Amount",
    "version": "19.0.1.0.0",
    "category": "Sales/Commissions",
    "website": "https://www.quartile.co",
    "author": "Quartile",
    "maintainers": ["yostashiro"],
    "license": "AGPL-3",
    "summary": "Adjust the computed commission amounts of invoices",
    "installable": True,
    "depends": ["account_commission_oca"],
    "data": ["views/account_invoice_line_agent_views.xml"],
}
