from markupsafe import Markup

from odoo import api, fields, models
from odoo.exceptions import UserError


class CrmLead(models.Model):
    _inherit = "crm.lead"

    checklist_item_ids = fields.Many2many(
        "simple.crm.checklist.item",
        string="Checkpoints",
        compute="_compute_checklist",
        help="The checkpoints of the current stage for this opportunity's team.",
    )
    checklist_done_ids = fields.Many2many(
        "simple.crm.checklist.item",
        "crm_lead_simple_crm_checklist_done_rel",
        "lead_id",
        "item_id",
        string="Checklist",
        copy=False,
    )
    checklist_total = fields.Integer(compute="_compute_checklist")
    checklist_done = fields.Integer(compute="_compute_checklist")

    @api.depends("stage_id", "team_id", "checklist_done_ids")
    def _compute_checklist(self):
        for lead in self:
            items = lead._checklist_items(lead.stage_id)
            lead.checklist_item_ids = items
            lead.checklist_total = len(items)
            # in a form onchange the ticked items are new records: compare their origin
            lead.checklist_done = len(items & lead.checklist_done_ids._origin)

    def _checklist_items(self, stage):
        self.ensure_one()
        return stage.checklist_item_ids._applies_to(self)

    def write(self, vals):
        if self.env.su or not {"stage_id", "checklist_done_ids"} & set(vals):
            return super().write(vals)
        before = {lead.id: (lead.stage_id, lead.checklist_done_ids) for lead in self}
        res = super().write(vals)
        # checked after the write, so ticks saved with the stage change count
        for lead in self:
            lead._checklist_after_write(*before[lead.id])
        return res

    def _checklist_after_write(self, old_stage, old_done):
        added = self.checklist_done_ids - old_done
        removed = old_done - self.checklist_done_ids
        if added or removed:
            denied = (added | removed).filtered(
                lambda item: not item._can_tick(self.env.user)
            )
            if denied:
                raise UserError(
                    self.env._(
                        "Only %(groups)s can tick or untick %(items)s.",
                        groups=", ".join(denied.group_ids.sudo().mapped("full_name")),
                        items=", ".join(denied.mapped("name")),
                    )
                )
            lines = [self.env._("Checked: %s", item.name) for item in added] + [
                self.env._("Unchecked: %s", item.name) for item in removed
            ]
            # a log, like core's stage tracking: it needs no sender email
            self._message_log(body=Markup("<br/>").join(lines))
        if self.stage_id != old_stage:
            error = self._checklist_move_error(old_stage, self.stage_id)
            if error:
                raise UserError(error)

    def _checklist_move_error(self, old, new):
        """Why the move from old to new is not allowed, or None."""
        if not old or not new:
            return None
        # the pipeline of this opportunity, in kanban column order
        stages = list(
            self.env["crm.stage"].search(
                [
                    "|",
                    "|",
                    ("id", "in", (old | new).ids),
                    ("team_ids", "=", False),
                    ("team_ids", "in", self.team_id.ids),
                ]
            )
        )
        start, end = stages.index(old), stages.index(new)
        if end < start:
            if new.checklist_no_back:
                return self.env._(
                    "%(lead)s cannot go back to %(stage)s.",
                    lead=self.display_name,
                    stage=new.name,
                )
            return None
        # moving forward: the stage it leaves and every stage it jumps over
        for stage in stages[start:end]:
            if stage != old and stage.checklist_no_skip:
                return self.env._(
                    "%(lead)s cannot skip %(stage)s: move it there first.",
                    lead=self.display_name,
                    stage=stage.name,
                )
            missing = self._checklist_items(stage) - self.checklist_done_ids
            if missing:
                return self.env._(
                    "%(lead)s cannot move to %(new)s yet. Still open in %(stage)s:\n"
                    "%(items)s",
                    lead=self.display_name,
                    new=new.name,
                    stage=stage.name,
                    # hint and "only <group>" tell the salesman whom to ask
                    items="\n".join(
                        f"- {label}"
                        for label in missing.with_context(
                            simple_crm_checklist_label=True
                        ).mapped("display_name")
                    ),
                )
        return None
