import json

from odoo.exceptions import UserError, ValidationError
from odoo.tests import Form, TransactionCase, new_test_user, tagged


@tagged("post_install", "-at_install")
class TestSimpleApproval(TransactionCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        groups = "base.group_user,base.group_partner_manager"
        cls.requester = new_test_user(cls.env, "sa_requester", groups=groups)
        cls.manager = new_test_user(cls.env, "sa_manager", groups=groups)
        cls.director = new_test_user(cls.env, "sa_director", groups=groups)
        cls.outsider = new_test_user(cls.env, "sa_outsider", groups=groups)
        cls.Rule = cls.env["simple.approval.rule"]
        cls.Request = cls.env["simple.approval.request"]
        cls.rule = cls.Rule.create(
            {
                "name": "Manager",
                "model_id": cls.env["ir.model"]._get_id("res.partner"),
                "method": "action_archive",
                "domain": "[('is_company', '=', True)]",
                "user_ids": [(6, 0, cls.manager.ids)],
                "sequence": 10,
            }
        )
        cls.company = cls.env["res.partner"].create(
            {"name": "SA Company", "is_company": True}
        )

    def archive(self, user=None):
        return self.company.with_user(user or self.requester).action_archive()

    def requests(self):
        return self.Request.search([("res_id", "=", self.company.id)], order="id")

    def test_hold_then_approve_runs_the_button(self):
        result = self.archive()
        self.assertEqual(result["tag"], "display_notification")
        self.assertTrue(self.company.active)
        request = self.requests()
        self.assertEqual(request.state, "pending")
        self.assertEqual(request.requested_by, self.requester)
        self.assertIn("SA Company", request.res_name)
        self.assertEqual(request.activity_ids.user_id, self.manager)
        self.assertFalse(self.company.activity_ids)
        self.assertIn("Sent for approval", self.company.message_ids[0].body)

        # clicking again does not create a second request
        self.archive()
        self.assertEqual(len(self.requests()), 1)

        result = request.with_user(self.manager).action_approve()
        self.assertIn("done", result["params"]["message"])
        self.assertEqual(request.state, "approved")
        self.assertEqual(request.decided_by, self.manager)
        self.assertTrue(request.done)
        self.assertFalse(self.company.active)
        self.assertFalse(request.activity_ids)

    def test_unmatched_document_runs_at_once(self):
        person = self.env["res.partner"].create({"name": "SA Person"})
        person.with_user(self.requester).action_archive()
        self.assertFalse(person.active)
        self.assertFalse(self.Request.search([("res_id", "=", person.id)]))

    def test_levels_in_sequence(self):
        self.Rule.create(
            {
                "name": "Director",
                "model_id": self.rule.model_id.id,
                "method": "action_archive",
                "user_ids": [(6, 0, self.director.ids)],
                "sequence": 20,
            }
        )
        self.archive()
        first = self.requests()
        self.assertEqual(first.rule_id, self.rule)
        with self.assertRaises(UserError):
            first.with_user(self.director).action_approve()
        result = first.with_user(self.manager).action_approve()
        self.assertIn("Next: Director", result["params"]["message"])
        self.assertIn("Next: Director", self.company.message_ids[0].body)
        self.assertTrue(self.company.active)
        second = self.requests() - first
        self.assertEqual(second.rule_id.name, "Director")
        self.assertEqual(second.requested_by, self.requester)
        self.assertEqual(second.activity_ids.user_id, self.director)
        second.with_user(self.director).action_approve()
        self.assertFalse(self.company.active)
        self.assertTrue((first | second).mapped("done") == [True, True])

    def test_group_approver(self):
        group = self.env["res.groups"].create({"name": "SA Approvers"})
        self.director.groups_id = [(4, group.id)]
        self.rule.write({"user_ids": [(5,)], "group_id": group.id})
        self.archive()
        request = self.requests()
        self.assertTrue(request.with_user(self.director).can_decide)
        self.assertFalse(request.with_user(self.manager).can_decide)
        request.with_user(self.director).action_approve()
        self.assertFalse(self.company.active)

    def test_reject_then_resubmit(self):
        self.archive()
        request = self.requests()
        action = request.with_user(self.manager).action_reject()
        wizard = Form(
            self.env[action["res_model"]]
            .with_user(self.manager)
            .with_context(**action["context"])
        )
        wizard.reason = "Still a customer"
        wizard.save().action_reject()
        self.assertEqual(request.state, "rejected")
        self.assertEqual(request.reason, "Still a customer")
        self.assertTrue(self.company.active)
        self.assertIn("Still a customer", self.company.message_ids[0].body)
        self.assertIn(
            self.requester.partner_id, self.company.message_ids[0].partner_ids
        )
        self.archive()
        self.assertEqual(self.requests().mapped("state"), ["rejected", "pending"])

    def test_failed_action_keeps_the_approval(self):
        clerk = new_test_user(self.env, "sa_clerk", groups="base.group_user")
        self.rule.user_ids = clerk
        self.archive()
        request = self.requests()
        result = request.with_user(
            clerk
        ).action_approve()  # clerk may not write partners
        self.assertIn("did not run", result["params"]["message"])
        self.assertEqual(request.state, "approved")
        self.assertFalse(request.done)
        self.assertTrue(self.company.active)
        self.assertIn("did not run", self.company.message_ids[0].body)
        self.archive()
        self.assertFalse(self.company.active)
        self.assertTrue(request.done)

    def test_approval_is_used_once(self):
        self.archive()
        self.requests().with_user(self.manager).action_approve()
        self.company.action_unarchive()
        self.archive()
        self.assertTrue(self.company.active)
        self.assertEqual(self.requests().mapped("state"), ["approved", "pending"])

    def test_sudo_passes(self):
        self.company.with_user(self.requester).sudo().action_archive()
        self.assertFalse(self.company.active)
        self.assertFalse(self.requests())

    def test_archived_rule_stops_holding(self):
        self.rule.active = False
        self.archive()
        self.assertFalse(self.company.active)

    def test_visibility(self):
        self.archive()
        self.assertTrue(self.Request.with_user(self.requester).search([]))
        self.assertTrue(self.Request.with_user(self.manager).search([]))
        self.assertFalse(self.Request.with_user(self.outsider).search([]))

    def test_rule_checks(self):
        model_id = self.rule.model_id.id
        for method in ("write", "_private", "no_such_method"):
            with self.assertRaises(ValidationError):
                self.Rule.create(
                    {
                        "name": "Bad",
                        "model_id": model_id,
                        "method": method,
                        "user_ids": self.manager.ids,
                    }
                )
        with self.assertRaises(ValidationError):
            self.Rule.create(
                {"name": "Nobody", "model_id": model_id, "method": "action_archive"}
            )
        with self.assertRaises(ValidationError):
            self.rule.domain = "[('no_field', '=', 1)]"
        options = dict(json.loads(self.rule.button_options))
        self.assertEqual(options.get("action_archive"), None)  # not a form button
        self.assertEqual(self.rule._button_label(), "action_archive")
