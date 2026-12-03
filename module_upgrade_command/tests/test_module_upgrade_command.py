from odoo.tests import HttpCase, tagged

# Module import, not the names: a test class imported here would run the whole web suite
from odoo.addons.web.tests import test_js


@tagged("post_install", "-at_install")
class TestModuleUpgradeCommand(HttpCase):
    def test_hoot(self):
        """The Hoot tests in static/tests (needs Chrome; skipped without it)"""
        self.browser_js(
            "/web/tests?headless&loglevel=2&preset=desktop&timeout=15000"
            "&filter=module_upgrade_command",
            "",
            "",
            login="admin",
            timeout=300,
            success_signal="[HOOT] Test suite succeeded",
            error_checker=test_js.unit_test_error_checker,
        )
