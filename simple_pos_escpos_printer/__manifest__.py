{
    "name": "POS Network Printer",
    "summary": "Receipts and kitchen tickets on ESC/POS network printers, no IoT box",
    "version": "20.0.1.0.3",
    "category": "Sales/Point of Sale",
    "website": "https://github.com/Paulius11/odoo-custom-addons",
    "author": "Paulius Gaizauskas",
    "maintainers": ["Paulius11"],
    "support": "paulius.gaizauskas@gmail.com",
    "license": "LGPL-3",
    "depends": ["point_of_sale"],
    "data": [
        "views/pos_printer_views.xml",
    ],
    "assets": {
        "point_of_sale._assets_pos": [
            "simple_pos_escpos_printer/static/src/app/**/*",
        ],
        "web.assets_backend": [
            "simple_pos_escpos_printer/static/src/backend/**/*",
        ],
        # point_of_sale drops its backend files (Test button) from the unit test bundle
        "web.assets_unit_tests_setup": [
            ("remove", "simple_pos_escpos_printer/static/src/backend/**/*"),
        ],
    },
    "images": ["static/description/banner.png"],
    "installable": True,
    "application": False,
}
