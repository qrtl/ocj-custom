# Copyright 2026 Quartile (https://www.quartile.co)
# License LGPL-3.0 or later (https://www.gnu.org/licenses/lgpl).
{
    "name": "Stock Lot Asset",
    "version": "19.0.1.0.0",
    "category": "Inventory/Inventory",
    "website": "https://www.quartile.co",
    "author": "Quartile",
    "maintainers": ["yostashiro"],
    "license": "LGPL-3",
    "summary": "Capitalise a serial number at its first installation "
    "and show its book value",
    "installable": True,
    "depends": [
        "stock_account",
        "product_classification",
        "stock_lot_asset_category",
        "stock_lot_installation_status",
    ],
    "data": [
        "views/product_category_views.xml",
        "views/res_config_settings_views.xml",
        "views/stock_lot_asset_category_views.xml",
        "views/stock_lot_views.xml",
        "views/stock_quant_views.xml",
    ],
}
