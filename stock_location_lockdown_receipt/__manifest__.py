# Copyright 2026 Quartile (https://www.quartile.co)
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).
{
    "name": "Stock Location Lockdown Receipt",
    "version": "19.0.1.0.0",
    "category": "Inventory/Inventory",
    "website": "https://www.quartile.co",
    "author": "Quartile",
    "maintainers": ["yurikamori33"],
    "license": "AGPL-3",
    "summary": "Offer only the sublocations of a locked receipt destination",
    "installable": True,
    "depends": ["base_view_inheritance_extension", "stock_location_lockdown"],
    "data": [
        "views/stock_picking_views.xml",
        "views/stock_move_line_views.xml",
    ],
}
