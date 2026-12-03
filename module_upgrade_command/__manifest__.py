{
    "name": "Module Upgrade Command",
    "summary": "Upgrade modules from the Ctrl+K command palette and stay on the page",
    "version": "20.0.1.0.0",
    "category": "Technical",
    "website": "https://github.com/Paulius11/odoo-custom-addons",
    "author": "Paulius Gaizauskas",
    "maintainers": ["Paulius11"],
    "support": "paulius.gaizauskas@gmail.com",
    "license": "LGPL-3",
    "depends": ["web"],
    "data": [],
    "assets": {
        "web.assets_backend": [
            "module_upgrade_command/static/src/module_upgrade_command.js",
        ],
        "web.assets_unit_tests": [
            "module_upgrade_command/static/tests/module_upgrade_command.test.js",
        ],
    },
    "images": ["static/description/banner.png"],
    "installable": True,
    "application": False,
}
