# Module Upgrade Command

[![Odoo 20.0](https://img.shields.io/badge/Odoo-20.0-714B67)](https://apps.odoo.com/apps/modules/20.0/module_upgrade_command)
[![License: LGPL-3](https://img.shields.io/badge/license-LGPL--3-blue)](https://www.gnu.org/licenses/lgpl-3.0)

Upgrade modules from the Ctrl+K command palette and stay on the page

![Module Upgrade Command](static/description/screenshot_1.png)

## Why

When you work on a module you upgrade it again and again. After each upgrade, Odoo sends you
back to the home screen, and you have to open Apps, find the module and click Upgrade again.
This module puts the upgrade in the command palette and keeps you on the page you were on.

Upgrading from the server command line (`odoo-bin -u my_module`) needs shell access and a
server restart. With this module you type the command inside Odoo instead: **Ctrl+K**,
`upgrade my_module`, **Enter**.

## Features

- **Upgrade from any screen**: the command palette works everywhere, so there is no trip to the Apps menu.
- **Stay on the same page**: after the upgrade the screen you were on reloads, ready for the next upgrade.
- **Find by name or title**: type part of the technical name or of the app title; only installed modules are listed.
- **Several modules at once**: separate technical names with commas, e.g. `upgrade sale, stock`; they upgrade in one run.
- **Administrators only**: only Settings administrators see the upgrade commands; other users' palette is unchanged.

## Usage

1. On any screen press **Ctrl+K**.
2. Type **upgrade** and part of the module name, e.g. `upgrade sale`.
3. Pick the module and press **Enter**: the screen waits while the module upgrades, then the
   same page reloads. If the upgrade opens a configuration wizard, the wizard opens as usual.
4. To upgrade several modules, type their exact technical names separated by commas, e.g.
   `upgrade sale, stock, acc`; the last name is searched as in step 2.

## Configuration

None: works right after install.

## Technical

- **Depends on**: `web`
- **Models**: none. A `command_provider` in the web client calls
  `ir.module.module.button_immediate_upgrade` and replaces its redirect to `/web` with a
  reload of the current URL.
- **Odoo versions**: see the branches of this repository (one branch per series)

## Support

Bugs and ideas: [GitHub issues](https://github.com/Paulius11/odoo-custom-addons/issues).
Free and open source under LGPL-3 by Paulius Gaizauskas.
