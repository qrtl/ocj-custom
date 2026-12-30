# Copyright 2026 Quartile (https://www.quartile.co)
# License LGPL-3.0 or later (https://www.gnu.org/licenses/lgpl).
{
    "name": "Stock Lot Service Life",
    "version": "19.0.1.0.0",
    "category": "Inventory/Inventory",
    "website": "https://www.quartile.co",
    "author": "Quartile",
    "maintainers": ["yostashiro"],
    "license": "LGPL-3",
    "summary": "Show the age and the end of service life of serial/lot numbers",
    "installable": True,
    "depends": ["resource", "stock"],
    "data": [
        "views/product_template_views.xml",
        "views/stock_lot_views.xml",
        "views/stock_quant_views.xml",
    ],
}
