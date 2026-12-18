# POS Network Printer

[![Odoo 20.0](https://img.shields.io/badge/Odoo-20.0-714B67)](https://apps.odoo.com/apps/modules/20.0/simple_pos_escpos_printer)
[![License: LGPL-3](https://img.shields.io/badge/license-LGPL--3-blue)](https://www.gnu.org/licenses/lgpl-3.0)

Receipts and kitchen tickets on ESC/POS network printers, no IoT box

![POS Network Printer](static/description/screenshot_1.png)

## Why

Odoo's Point of Sale prints to an ordinary thermal receipt printer only through an IoT box
(Epson ePOS models aside). Most shops already have an ESC/POS printer on the network. This
module lets the Odoo server print receipts and kitchen tickets on it and open the cash drawer.

## Features

- **A printer type next to ePoS**: Odoo's own printer form, for receipt and preparation
  printers alike; address, port, 80 or 58 mm paper.
- **Receipts**: receipts and reprints print on the shop's receipt printers.
- **Kitchen and bar tickets**: each preparation printer gets the products of its categories.
- **Cash drawer**: tick **Link Cashdrawer** on the receipt printer; it opens on cash payments
  and with **Open Cashbox**.
- **Clear errors**: an unreachable printer shows its name, address and the cause, with Retry;
  the order is saved either way.
- **Test**: Odoo's **Test** button on the printer prints a test ticket, or says why it could not.

## Usage

1. **Point of Sale › Configuration › Settings**: tick **Receipt Printers**, type a name in
   **Printers** and choose **Create and edit**. Pick the printer type **ESC/POS via the Odoo
   server**, enter its address, tick **Link Cashdrawer** if the drawer is wired to it, save.
2. For the kitchen, do the same under **Preparation Printers** and choose its categories.
3. Save the settings. **Test** on the printer form prints a test ticket.
4. Open the POS: kitchen tickets print when an order is sent, the receipt after payment.

![Printer form](static/description/screenshot_2.png)

![Settings](static/description/screenshot_3.png)

![Printer offline](static/description/screenshot_4.png)

## Configuration

The Odoo server must reach the printer over TCP (port 9100 by default): Odoo hosted in the
shop or on its network, or connected by VPN. Odoo.sh and other cloud hosts cannot reach a
printer in your shop. Only POS managers set printer addresses; cashiers send jobs by printer.

## Technical

- **Depends on**: `point_of_sale`
- **Models**: `pos.printer` gets the type `escpos_network` and a port; address, paper size,
  receipt or preparation use and cash drawer are core fields.
- **How it prints**: a JS printer class (core `BasePrinter`, made by
  `PosTicketPrinterPlugin.createPrinterInstance`) sends the receipt image the POS
  already renders to `/simple_pos_escpos_printer/print`. The server turns it into an ESC/POS raster
  (`GS v 0`) with Pillow, centred on 576 or 384 dots, ends with a cut (`GS V A`) and writes it
  to the printer over TCP. The drawer is `ESC p` on both pins. Printers without raster
  graphics (e.g. impact models) are not supported.
- **Tests**: a fake TCP printer in `tests/` checks the raster, paper widths, slicing, cut,
  drawer, errors and access to the routes.
- **Upgrading from 19.0**: Odoo 20 has its own receipt printer setting, so enter each
  printer's address and choose the receipt printers again.
- **Odoo versions**: see the branches of this repository (one branch per series)

## Support

Bugs and ideas: [GitHub issues](https://github.com/Paulius11/odoo-custom-addons/issues).
Free and open source under LGPL-3 by Paulius Gaizauskas.
