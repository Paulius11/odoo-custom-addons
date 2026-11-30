import logging

from markupsafe import Markup

from odoo import _, api, fields, models
from odoo.exceptions import UserError
from odoo.tools import format_amount

_logger = logging.getLogger(__name__)


class SimpleApprovalRequest(models.Model):
    _name = "simple.approval.request"
    _inherit = ("mail.thread", "mail.activity.mixin")
    _description = "Approval Request"
    _order = "id desc"
    _rec_name = "res_name"

    rule_id = fields.Many2one(
        "simple.approval.rule",
        string="Level",
        required=True,
        ondelete="restrict",
        index=True,
    )
    res_model = fields.Char(related="rule_id.model_name", store=True, string="Model")
    res_id = fields.Integer(string="Document ID", required=True, index=True)
    res_name = fields.Char(string="Document", compute="_compute_res_name", store=True)
    res_summary = fields.Char(string="Details", compute="_compute_res_summary")
    state = fields.Selection(
        [("pending", "Waiting"), ("approved", "Approved"), ("rejected", "Rejected")],
        string="Status",
        default="pending",
        required=True,
        tracking=True,
    )
    done = fields.Boolean(help="The button ran with this approval.")
    requested_by = fields.Many2one(
        "res.users", default=lambda self: self.env.user, required=True, readonly=True
    )
    decided_by = fields.Many2one("res.users", readonly=True)
    decided_date = fields.Datetime(readonly=True)
    reason = fields.Text(readonly=True)
    approver_names = fields.Char(string="Approvers", compute="_compute_approver_names")
    can_decide = fields.Boolean(compute="_compute_can_decide")

    @api.depends("res_model", "res_id")
    def _compute_res_name(self):
        for request in self:
            request.res_name = request._document().sudo().display_name

    def _compute_res_summary(self):
        """Partner and total of the document, when it has them."""
        for request in self:
            document = request._document().sudo()
            parts = []
            if "partner_id" in document._fields and document.partner_id:
                parts.append(document.partner_id.display_name)
            if "amount_total" in document._fields and "currency_id" in document._fields:
                parts.append(
                    format_amount(self.env, document.amount_total, document.currency_id)
                )
            request.res_summary = " · ".join(parts)

    @api.depends("rule_id")
    def _compute_approver_names(self):
        for request in self:
            request.approver_names = ", ".join(
                request.rule_id.sudo()._approver_users().mapped("name")
            )

    @api.depends_context("uid")
    def _compute_can_decide(self):
        for request in self:
            request.can_decide = (
                request.state == "pending"
                and request.rule_id.sudo()._can_decide(self.env.user)
            )

    def _document(self):
        self.ensure_one()
        if self.res_model not in self.env:
            return self.env["res.partner"].browse()
        return self.env[self.res_model].browse(self.res_id).exists()

    def _announce(self):
        """Tell the approvers: a message on the document, an activity each here."""
        for request in self:
            users = request.rule_id._approver_users()
            # a level asked during an approval is told in that approval's message
            if not self.env.context.get("simple_approval_requester"):
                request._document().sudo().message_post(
                    body=_(
                        "Sent for approval: %(rule)s. Waiting for %(users)s.",
                        rule=request.rule_id.name,
                        users=", ".join(users.mapped("name")),
                    ),
                    author_id=self.env.user.partner_id.id,
                )
            for user in users:
                request.sudo().activity_schedule(
                    "simple_approval.mail_activity_type_approval",
                    user_id=user.id,
                    summary=_("Approve: %s", request.rule_id.name),
                    note=request.res_summary,
                )

    def _close_activities(self):
        self.sudo().activity_ids.unlink()

    def _decide(self, state, reason=False):
        for request in self:
            if not request.can_decide:
                raise UserError(
                    _(
                        "You cannot decide on %s: it is not waiting for you.",
                        request.res_name,
                    )
                )
        self.sudo().write(
            {
                "state": state,
                "decided_by": self.env.uid,
                "decided_date": fields.Datetime.now(),
                "reason": reason,
            }
        )
        self._close_activities()

    def _post(self, body):
        document = self._document().sudo()
        document.message_post(
            body=body,
            author_id=self.env.user.partner_id.id,
            partner_ids=self.requested_by.partner_id.ids,
        )

    def action_approve(self):
        self._decide("approved")
        lines = []
        for request in self:
            line, outcome = request._run_button()
            request._post(
                Markup("%s %s") % (_("Approved: %s.", request.rule_id.name), outcome)
            )
            lines.append(line)
        return {
            "type": "ir.actions.client",
            "tag": "display_notification",
            "params": {
                "title": _("Approved"),
                "message": "\n".join(lines),
                "type": "success",
                "next": {"type": "ir.actions.client", "tag": "soft_reload"},
            },
        }

    def _run_button(self):
        """Press the button again as the approver: the next level is asked, or it runs.

        Returns a line for the approver and the outcome for the document's chatter.
        """
        document = self._document()
        rule = self.rule_id.sudo()
        if not document:
            return _("%s no longer exists.", self.res_name), ""
        method = rule.method.strip()
        label = rule._button_label()
        try:
            with self.env.cr.savepoint():
                getattr(
                    document.with_context(
                        simple_approval_requester=self.requested_by.id
                    ),
                    method,
                )()
        # any failure: the savepoint undid it, the approval itself stays
        except Exception as error:  # noqa: BLE001  # pylint: disable=broad-except
            _logger.info("Approved %s, but %s failed: %s", self.res_name, method, error)
            message = error.args[0] if isinstance(error, UserError) else str(error)
            outcome = Markup("%s<br/>%s") % (
                _(
                    "All approved, but %(button)s did not run as %(user)s; "
                    "press it again:",
                    button=label,
                    user=self.env.user.name,
                ),
                message,
            )
            line = _(
                "%(doc)s: %(button)s did not run, the requester can press it again.",
                doc=self.res_name,
                button=label,
            )
            return line, outcome
        waiting = self.sudo().search(
            [
                ("res_model", "=", self.res_model),
                ("res_id", "=", self.res_id),
                ("rule_id.method", "=", rule.method),
                ("state", "=", "pending"),
            ],
            limit=1,
        )
        if waiting:
            outcome = _(
                "Next: %(rule)s, waiting for %(users)s.",
                rule=waiting.rule_id.name,
                users=waiting.approver_names,
            )
            return f"{self.res_name}: {outcome}", outcome
        outcome = _("%s done.", label)
        return f"{self.res_name}: {outcome}", outcome

    def action_reject(self):
        return {
            "type": "ir.actions.act_window",
            "name": _("Reject"),
            "res_model": "simple.approval.reject.wizard",
            "view_mode": "form",
            "target": "new",
            "context": {"active_ids": self.ids},
        }

    def _reject(self, reason):
        self._decide("rejected", reason)
        for request in self:
            request._post(
                _(
                    "Rejected: %(rule)s. Reason: %(reason)s",
                    rule=request.rule_id.name,
                    reason=reason,
                )
            )

    def action_open_document(self):
        self.ensure_one()
        return {
            "type": "ir.actions.act_window",
            "res_model": self.res_model,
            "res_id": self.res_id,
            "view_mode": "form",
        }
