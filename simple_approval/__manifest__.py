{
    "name": "Simple Approvals",
    "summary": "Make any button wait for approval: rules, levels, approve or reject",
    "version": "17.0.1.0.0",
    "category": "Productivity",
    "website": "https://github.com/Paulius11/odoo-custom-addons",
    "author": "Paulius Gaizauskas",
    "maintainers": ["Paulius11"],
    "support": "paulius.gaizauskas@gmail.com",
    "license": "LGPL-3",
    "depends": ["mail"],
    "data": [
        "security/ir.model.access.csv",
        "security/security.xml",
        "data/mail_activity_type.xml",
        "views/approval_rule_views.xml",
        "views/approval_request_views.xml",
    ],
    "assets": {
        "web.assets_backend": [
            "simple_approval/static/src/button_picker/*",
        ],
    },
    "images": ["static/description/banner.png"],
    "installable": True,
    "application": True,
}
