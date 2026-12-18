import base64
import io
import logging

from PIL import Image, ImageDraw, ImageFont

from odoo import api, fields, models
from odoo.exceptions import ValidationError
from odoo.tools.misc import file_path

from . import escpos

_logger = logging.getLogger(__name__)


class PosPrinter(models.Model):
    """Address, paper size, receipt or preparation use and cash drawer are core fields;
    this type only adds the TCP port."""

    _inherit = "pos.printer"

    printer_type = fields.Selection(
        selection_add=[("escpos_network", "ESC/POS via the Odoo server")],
        ondelete={"escpos_network": "set default"},
    )
    escpos_port = fields.Integer(
        "Port",
        default=9100,
        help="TCP port of the printer, 9100 on most ESC/POS printers",
    )

    @api.depends("printer_type")
    def _compute_paper_size_keys(self):
        res = super()._compute_paper_size_keys()
        # A raster receipt printer: no Zebra label size
        for printer in self.filtered(lambda p: p.printer_type == "escpos_network"):
            printer.paper_size_keys = "80,58"
        return res

    @api.onchange("printer_ip")
    def _onchange_printer_ip(self):
        # Core turns a dotless name into an Epson certificate domain: not for ours
        others = self.filtered(lambda p: p.printer_type != "escpos_network")
        return super(PosPrinter, others)._onchange_printer_ip()

    @api.constrains("printer_type", "printer_ip", "escpos_port")
    def _check_escpos_address(self):
        for printer in self.filtered(lambda p: p.printer_type == "escpos_network"):
            if not (printer.printer_ip or "").strip():
                raise ValidationError(
                    self.env._("Enter the address of the ESC/POS printer.")
                )
            if not 0 < printer.escpos_port < 65536:
                raise ValidationError(
                    self.env._("The port must be between 1 and 65535.")
                )

    def _escpos_paper(self):
        return self.paper_size if self.paper_size in escpos.PAPER_DOTS else "80"

    def _escpos_send(self, payload):
        """Send raw ESC/POS bytes. Returns {"result": bool, "message": str}."""
        self.ensure_one()
        host = self.printer_ip.strip()
        try:
            escpos.send(host, self.escpos_port, payload)
        except OSError as error:
            _logger.warning("ESC/POS printer %s (%s): %s", self.name, host, error)
            return {
                "result": False,
                "message": self.env._(
                    "Not reachable from the Odoo server at %(address)s (%(error)s).",
                    address=f"{host}:{self.escpos_port}",
                    error=error.strerror or str(error),
                ),
            }
        return {"result": True}

    def _escpos_print_image(self, image_b64):
        """Print a receipt image (base64 PNG or JPEG) and cut the paper."""
        self.ensure_one()
        try:
            payload = escpos.image_to_escpos(
                base64.b64decode(image_b64), self._escpos_paper()
            )
        except (ValueError, OSError) as error:
            _logger.warning("ESC/POS printer %s: bad image: %s", self.name, error)
            return {
                "result": False,
                "message": self.env._("The receipt image is invalid."),
            }
        return self._escpos_send(payload)

    def _escpos_open_cashbox(self):
        self.ensure_one()
        return self._escpos_send(escpos.INIT + escpos.DRAWER)

    def escpos_test_print(self):
        """Print a test ticket for core's Test button. Returns {"result", "message"}."""
        self.ensure_one()
        self.check_access("write")  # only those who set printers up
        paper = self._escpos_paper()
        lines = [
            self.env._("Test print"),
            self.name,
            f"{self.printer_ip}:{self.escpos_port}",
            self.env._("Paper: %(width)s mm", width=paper),
            fields.Datetime.to_string(fields.Datetime.now()),
        ]
        font = ImageFont.truetype(
            file_path("web/static/fonts/google/Open_Sans/Open_Sans-Regular.ttf"), 28
        )
        width = escpos.PAPER_DOTS[paper]
        image = Image.new("L", (width, 60 + 40 * len(lines)), 255)
        draw = ImageDraw.Draw(image)
        draw.rectangle((2, 2, width - 3, image.height - 3), outline=0, width=3)
        for i, line in enumerate(lines):
            draw.text((20, 30 + 40 * i), line, fill=0, font=font)
        buffer = io.BytesIO()
        image.save(buffer, "PNG")
        result = self._escpos_print_image(base64.b64encode(buffer.getvalue()))
        if result["result"]:
            result["message"] = self.env._(
                "Test ticket sent to %(printer)s.", printer=self.name
            )
        return result
