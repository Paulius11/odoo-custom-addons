import json
import logging

from lxml import etree

from odoo import _, api, fields, models
from odoo.exceptions import ValidationError
from odoo.tools.safe_eval import safe_eval

_logger = logging.getLogger(__name__)

# ORM methods a rule may hold although every model has them
ALLOWED_BASE_METHODS = {"action_archive", "action_unarchive"}


class SimpleApprovalRule(models.Model):
    _name = "simple.approval.rule"
    _description = "Approval Rule"
    _order = "model_id, method, sequence, id"

    name = fields.Char(required=True, translate=True)
    active = fields.Boolean(default=True)
    sequence = fields.Integer(
        default=10, help="Levels of the same button are approved in this order."
    )
    model_id = fields.Many2one(
        "ir.model",
        required=True,
        ondelete="cascade",
        domain=[("is_mail_activity", "=", True), ("transient", "=", False)],
        help="Documents with a chatter and activities.",
    )
    model_name = fields.Char(related="model_id.model", store=True, string="Model Name")
    method = fields.Char(
        string="Button",
        required=True,
        help="The button that waits for approval. The list shows the buttons of the "
        "model's form; its technical name is in brackets.",
    )
    button_options = fields.Char(compute="_compute_button_options")
    domain = fields.Char(
        string="Condition",
        default="[]",
        help="The rule holds only documents that match. Empty: every document.",
    )
    user_ids = fields.Many2many("res.users", string="Approvers")
    group_id = fields.Many2one(
        "res.groups",
        string="Approver Group",
        help="Any member of this group may decide, like the approvers listed.",
    )
    company_id = fields.Many2one("res.company", default=lambda self: self.env.company)

    @api.depends("model_id")
    def _compute_button_options(self):
        for rule in self:
            rule.button_options = json.dumps(list(rule._form_buttons().items()))

    def _form_buttons(self):
        """{method: label} of the form's object buttons, sub-lists left out."""
        model = self.env.get(self.model_name) if self.model_name else None
        if model is None:
            return {}
        arch = etree.fromstring(model.get_view(view_type="form")["arch"])
        buttons = {}
        for button in arch.xpath(
            "//button[@type='object'][@name][not(ancestor::field)]"
        ):
            label = button.get("string") or button.get("title") or ""
            buttons.setdefault(button.get("name"), label)
        return buttons

    def _button_label(self):
        return self._form_buttons().get(self.method) or self.method

    @api.constrains("model_id", "method")
    def _check_method(self):
        for rule in self:
            model = self.env.get(rule.model_name)
            name = (rule.method or "").strip()
            if (
                model is None
                or not name.isidentifier()
                or name.startswith("_")
                or not callable(getattr(model, name, None))
                or (
                    hasattr(models.BaseModel, name) and name not in ALLOWED_BASE_METHODS
                )
            ):
                raise ValidationError(
                    _(
                        "%(method)s is not a button method of %(model)s.",
                        method=rule.method,
                        model=rule.model_id.name,
                    )
                )

    @api.constrains("model_id", "user_ids", "group_id")
    def _check_approvers(self):
        for rule in self:
            if not rule.user_ids and not rule.group_id:
                raise ValidationError(
                    _("Rule %s needs approvers: users or a group.", rule.name)
                )

    @api.constrains("domain")
    def _check_domain(self):
        for rule in self:
            try:
                self.env[rule.model_name].search_count(rule._get_domain(), limit=1)
            except Exception as error:
                raise ValidationError(
                    _(
                        "Invalid condition on %(rule)s: %(error)s",
                        rule=rule.name,
                        error=error,
                    )
                ) from error

    def _get_domain(self):
        return safe_eval(
            self.domain or "[]", {"uid": self.env.uid, "user": self.env.user}
        )

    def _approver_users(self):
        return self.user_ids | self.group_id.users

    def _can_decide(self, user):
        return user in self._approver_users()

    # Holding the button ---------------------------------------------------

    @api.model
    def _hold(self, records, method):
        """Create or find the open request for every record that still needs one.

        Returns the held records and the notification lines for the user.
        """
        rules = self.sudo().search(
            [("model_name", "=", records._name), ("method", "=", method)],
            order="sequence, id",
        )
        held = records.browse()
        lines = []
        Request = self.env["simple.approval.request"].sudo()
        for record in records:
            for rule in rules:
                if (
                    rule.company_id
                    and "company_id" in record._fields
                    and record.company_id
                    and record.company_id != rule.company_id
                ):
                    continue
                if not record.filtered_domain(rule._get_domain()):
                    continue
                request = Request.search(
                    [
                        ("rule_id", "=", rule.id),
                        ("res_id", "=", record.id),
                        ("state", "in", ("pending", "approved")),
                        ("done", "=", False),
                    ],
                    limit=1,
                )
                if request.state == "approved":
                    continue
                approvers = ", ".join(rule._approver_users().mapped("name"))
                if request:
                    lines.append(
                        _(
                            "%(doc)s waits for %(rule)s: %(users)s",
                            doc=record.display_name,
                            rule=rule.name,
                            users=approvers,
                        )
                    )
                else:
                    # a next level, asked during an approval, keeps the requester
                    requester = self.env.context.get("simple_approval_requester")
                    Request.create(
                        {
                            "rule_id": rule.id,
                            "res_id": record.id,
                            "requested_by": requester or self.env.uid,
                        }
                    )._announce()
                    lines.append(
                        _(
                            "%(doc)s sent for approval to %(users)s (%(rule)s)",
                            doc=record.display_name,
                            users=approvers,
                            rule=rule.name,
                        )
                    )
                held |= record
                break
        return held, lines

    @api.model
    def _consume(self, records, method):
        """The button ran: its approvals are used up, the next run asks again."""
        self.env["simple.approval.request"].sudo().search(
            [
                ("rule_id.model_name", "=", records._name),
                ("rule_id.method", "=", method),
                ("res_id", "in", records.ids),
                ("state", "=", "approved"),
                ("done", "=", False),
            ]
        ).done = True

    # Patching the models --------------------------------------------------

    def _register_hook(self):
        super()._register_hook()

        def make_guard(method):
            def guard(self, *args, **kwargs):
                if self.env.su or not self:
                    return guard.origin(self, *args, **kwargs)
                Rule = self.env["simple.approval.rule"]
                held, lines = Rule._hold(self, method)
                ready = self - held
                result = None
                if ready:
                    result = guard.origin(ready, *args, **kwargs)
                    Rule._consume(ready, method)
                if not held:
                    return result
                return {
                    "type": "ir.actions.client",
                    "tag": "display_notification",
                    "params": {
                        "title": _("Approval needed"),
                        "message": "\n".join(lines),
                        "type": "warning",
                        "next": {"type": "ir.actions.client", "tag": "soft_reload"},
                    },
                }

            guard._simple_approval_guard = True
            return guard

        # Archived rules are patched too: the guard reads the rules on every call, and a
        # patch left in place after a rollback must never miss a rule.
        rules = self.sudo().with_context(active_test=False).search([])
        for model_name, method in {(r.model_name, r.method.strip()) for r in rules}:
            Model = self.env.registry.get(model_name)
            if Model is None:
                _logger.warning("Approval rule on missing model %s skipped", model_name)
                continue
            if getattr(Model.__dict__.get(method), "_simple_approval_guard", False):
                continue
            guard = make_guard(method)
            guard.origin = getattr(Model, method)
            setattr(Model, method, guard)

    def _unregister_hook(self):
        for Model in self.env.registry.values():
            for name, value in list(Model.__dict__.items()):
                if getattr(value, "_simple_approval_guard", False):
                    delattr(Model, name)
        return super()._unregister_hook()

    def _update_registry(self):
        # Only adds patches: an unused guard just calls the original method.
        if self.env.registry.ready and not self.env.context.get("import_file"):
            self._register_hook()
            self.env.registry.registry_invalidated = True

    @api.model_create_multi
    def create(self, vals_list):
        rules = super().create(vals_list)
        self._update_registry()
        return rules

    def write(self, vals):
        res = super().write(vals)
        if {"model_id", "method", "active"} & set(vals):
            self._update_registry()
        return res

    def unlink(self):
        res = super().unlink()
        self._update_registry()
        return res
