from contextlib import contextmanager

from odoo.exceptions import UserError
from odoo.tests import Form, TransactionCase, new_test_user, tagged


@tagged("post_install", "-at_install")
class TestSimpleCrmChecklist(TransactionCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.team = cls.env["crm.team"].create({"name": "SCC Team"})
        cls.other_team = cls.env["crm.team"].create({"name": "SCC Other"})
        Stage = cls.env["crm.stage"]
        # this team's pipeline holds only the test stages
        Stage.search([]).team_ids = cls.other_team
        cls.new, cls.qualified, cls.proposal, cls.won = (
            Stage.create(
                {"name": name, "sequence": seq, "team_ids": cls.team.ids, **extra}
            )
            for name, seq, extra in [
                ("SCC New", 1, {}),
                ("SCC Qualified", 2, {}),
                ("SCC Proposal", 3, {}),
                ("SCC Won", 4, {"is_won": True}),
            ]
        )
        cls.salesman = new_test_user(
            cls.env,
            "scc_salesman",
            groups="base.group_user,sales_team.group_sale_salesman_all_leads",
        )
        cls.manager = new_test_user(
            cls.env,
            "scc_manager",
            groups="base.group_user,sales_team.group_sale_manager",
        )
        Item = cls.env["simple.crm.checklist.item"]
        cls.budget = Item.create({"name": "Budget confirmed", "stage_id": cls.new.id})
        cls.meeting = Item.create(
            {"name": "Decision maker met", "stage_id": cls.new.id, "hint": "name them"}
        )
        cls.discount = Item.create(
            {
                "name": "Discount approved",
                "stage_id": cls.proposal.id,
                "group_ids": cls.env.ref("sales_team.group_sale_manager").ids,
            }
        )
        cls.lead = cls.env["crm.lead"].create(
            {
                "name": "SCC Deal",
                "type": "opportunity",
                "team_id": cls.team.id,
                "stage_id": cls.new.id,
                "user_id": cls.salesman.id,
            }
        )

    @contextmanager
    def refused(self, pattern):
        # Odoo's assertRaises rolls back to a savepoint; assertRaisesRegex does not
        # before 20.0, so the refused write would stay in the cache
        with self.assertRaises(UserError) as caught:
            yield
        self.assertRegex(caught.exception.args[0], pattern)

    def as_salesman(self):
        return self.lead.with_user(self.salesman)

    def tick(self, *items, user=None):
        lead = self.lead.with_user(user or self.salesman)
        lead.checklist_done_ids = [(4, item.id) for item in items]

    def test_checklist_of_current_stage(self):
        self.assertEqual(self.lead.checklist_item_ids, self.budget | self.meeting)
        self.assertEqual((self.lead.checklist_total, self.lead.checklist_done), (2, 0))
        self.tick(self.budget)
        self.assertEqual(self.lead.checklist_done, 1)
        self.assertIn("Checked: Budget confirmed", self.lead.message_ids[0].body)
        self.assertEqual(self.lead.message_ids[0].author_id, self.salesman.partner_id)

    def test_open_points_block_the_move(self):
        with self.refused("Decision maker met"):
            self.as_salesman().stage_id = self.qualified
        self.assertEqual(self.lead.stage_id, self.new)
        self.tick(self.budget, self.meeting)
        self.as_salesman().stage_id = self.qualified
        self.assertEqual(self.lead.stage_id, self.qualified)
        self.assertFalse(self.lead.checklist_total)

    def test_tick_and_move_in_one_save(self):
        self.as_salesman().write(
            {
                "checklist_done_ids": [(6, 0, (self.budget | self.meeting).ids)],
                "stage_id": self.qualified.id,
            }
        )
        self.assertEqual(self.lead.stage_id, self.qualified)

    def test_form_like_the_status_bar(self):
        with Form(self.as_salesman()) as form:
            form.checklist_done_ids.add(self.budget)
            self.assertEqual(form.checklist_done, 1)  # progress follows the ticks
            form.checklist_done_ids.add(self.meeting)
            form.stage_id = self.qualified
        self.assertEqual(self.lead.stage_id, self.qualified)

    def test_jumping_over_a_stage_with_open_points(self):
        self.tick(self.budget, self.meeting)
        self.lead.stage_id = self.qualified
        with self.refused("SCC Proposal"):
            self.as_salesman().stage_id = self.won
        with self.refused("- Discount approved, only Sales / Administrator"):
            self.as_salesman().action_set_won()

    def test_going_back_is_free_unless_forbidden(self):
        self.tick(self.budget, self.meeting)
        self.as_salesman().stage_id = self.qualified
        self.as_salesman().stage_id = self.new
        self.as_salesman().stage_id = self.qualified
        self.new.checklist_no_back = True
        with self.refused("cannot go back"):
            self.as_salesman().stage_id = self.new

    def test_stage_cannot_be_skipped(self):
        self.tick(self.budget, self.meeting)
        self.qualified.checklist_no_skip = True
        with self.refused("cannot skip SCC Qualified"):
            self.as_salesman().stage_id = self.proposal
        self.as_salesman().stage_id = self.qualified
        self.as_salesman().stage_id = self.proposal

    def test_only_the_group_ticks(self):
        self.tick(self.budget, self.meeting)
        self.lead.stage_id = self.proposal
        with self.refused("Only Sales / Administrator"):
            self.tick(self.discount)
        self.tick(self.discount, user=self.manager)
        with self.refused("Only"):
            self.as_salesman().checklist_done_ids = [(3, self.discount.id)]
        self.as_salesman().action_set_won()
        self.assertEqual(self.lead.stage_id, self.won)

    def test_user_without_email_ticks(self):
        clerk = new_test_user(
            self.env,
            "scc_no_email",
            groups="base.group_user,sales_team.group_sale_salesman_all_leads",
            email=False,
        )
        self.assertFalse(clerk.partner_id.email)
        self.tick(self.budget, user=clerk)
        self.assertEqual(self.lead.message_ids[0].author_id, clerk.partner_id)

    def test_untick_is_logged(self):
        self.tick(self.budget)
        self.as_salesman().checklist_done_ids = [(3, self.budget.id)]
        self.assertIn("Unchecked: Budget confirmed", self.lead.message_ids[0].body)

    def test_points_of_other_teams(self):
        self.meeting.team_ids = self.other_team
        self.assertEqual(self.lead.checklist_item_ids, self.budget)
        self.tick(self.budget)
        self.as_salesman().stage_id = self.qualified

    def test_archived_point_does_not_block(self):
        self.meeting.active = False
        self.tick(self.budget)
        self.as_salesman().stage_id = self.qualified

    def test_superuser_and_copy(self):
        self.lead.sudo().stage_id = self.qualified
        self.tick(self.budget, self.meeting)
        self.assertFalse(self.lead.copy().checklist_done_ids)

    def test_checkbox_label(self):
        labels = (
            (self.meeting | self.discount)
            .with_context(simple_crm_checklist_label=True)
            .mapped("display_name")
        )
        self.assertEqual(
            labels,
            [
                "Decision maker met (name them)",
                "Discount approved, only Sales / Administrator",
            ],
        )
        self.assertEqual(self.meeting.display_name, "Decision maker met")
