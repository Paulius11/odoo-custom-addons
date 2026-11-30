from odoo import fields, models


class SimpleApprovalRejectWizard(models.TransientModel):
    _name = "simple.approval.reject.wizard"
    _description = "Reject Approval Request"

    reason = fields.Text(required=True)

    def action_reject(self):
        requests = self.env["simple.approval.request"].browse(
            self.env.context.get("active_ids")
        )
        requests._reject(self.reason)
        return {"type": "ir.actions.act_window_close"}
