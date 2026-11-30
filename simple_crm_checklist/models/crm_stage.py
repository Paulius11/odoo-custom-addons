from odoo import fields, models


class CrmStage(models.Model):
    _inherit = "crm.stage"

    checklist_item_ids = fields.One2many(
        "simple.crm.checklist.item", "stage_id", string="Checklist"
    )
    checklist_no_skip = fields.Boolean(
        string="Cannot Be Skipped",
        help="An opportunity cannot jump past this stage: it has to stop here first.",
    )
    checklist_no_back = fields.Boolean(
        string="No Going Back",
        help="An opportunity in a later stage cannot be moved back to this one.",
    )
