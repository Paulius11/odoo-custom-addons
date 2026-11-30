from odoo import api, fields, models


class SimpleCrmChecklistItem(models.Model):
    _name = "simple.crm.checklist.item"
    _description = "CRM Checkpoint"
    _order = "stage_id, sequence, id"

    name = fields.Char(string="Checkpoint", required=True, translate=True)
    sequence = fields.Integer(default=10)
    active = fields.Boolean(default=True)
    stage_id = fields.Many2one(
        "crm.stage", required=True, index=True, ondelete="cascade"
    )
    hint = fields.Char(
        translate=True,
        help="Shown next to the checkbox, e.g. where to find the proof.",
    )
    team_ids = fields.Many2many(
        "crm.team",
        string="Sales Teams",
        help="Only opportunities of these teams get it. Empty: every team.",
    )
    group_ids = fields.Many2many(
        "res.groups",
        string="Who Can Tick",
        help="Only members of these groups tick or untick it, e.g. a manager's "
        "approval. Empty: anyone who can edit the opportunity.",
    )

    @api.depends("name", "hint", "group_ids")
    @api.depends_context("simple_crm_checklist_label")
    def _compute_display_name(self):
        if not self.env.context.get("simple_crm_checklist_label"):
            return super()._compute_display_name()
        for item in self:
            label = item.name
            if item.hint:
                label = f"{label} ({item.hint})"
            if item.group_ids:
                label = self.env._(
                    "%(label)s, only %(groups)s",
                    label=label,
                    groups=", ".join(item.group_ids.sudo().mapped("full_name")),
                )
            item.display_name = label

    def _applies_to(self, lead):
        return self.filtered(lambda i: not i.team_ids or lead.team_id in i.team_ids)

    def _can_tick(self, user):
        return not self.group_ids or bool(self.group_ids & user.all_group_ids)
