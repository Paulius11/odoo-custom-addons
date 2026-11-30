# CRM Stage Checklist

[![Odoo 20.0](https://img.shields.io/badge/Odoo-20.0-714B67)](https://apps.odoo.com/apps/modules/20.0/simple_crm_checklist)
[![License: LGPL-3](https://img.shields.io/badge/license-LGPL--3-blue)](https://www.gnu.org/licenses/lgpl-3.0)

Stage checklists that must be ticked before an opportunity moves on.

![CRM Stage Checklist](static/description/screenshot_1.png)

## Why

Sales teams agree on a process (budget confirmed, decision maker met, a manager approves the discount) and then skip steps when the pipeline gets busy. This module gives every CRM stage a checklist and refuses to move an opportunity forward until the points of its stage are ticked. Points can be reserved for managers, so a checklist doubles as a sign-off.

## Features

- **Checklist per stage**: any number of points per stage, in order, each with a short hint; a point can be limited to some sales teams
- **Blocks moving on**: kanban drag, the status bar and the Won button fail while a point of the stage being left, or of a stage jumped over, is open; the message lists the missing points
- **Manager sign-off**: a point can name groups (e.g. Sales / Administrator); only their members tick or untick it
- **Pipeline guards**: a stage can be *Cannot Be Skipped* (deals must stop there) or *No Going Back* (later deals cannot return to it)
- **Progress**: done / total on every kanban card, checkboxes on the opportunity form
- **History**: each tick and untick is posted in the chatter with user and time

## Usage

1. **CRM › Configuration › Checklists** (or a stage under **Pipeline › Stages**): add points with their stage, name, hint, teams and **Who Can Tick**.
2. Open an opportunity: its stage's points are checkboxes under **Checklist**, with the progress bar above.
3. Tick them and move the opportunity on. With a point open, Save, a kanban drag or **Won** shows what is missing.

| | |
|---|---|
| ![Won refused](static/description/screenshot_2.png) | ![Checklist and chatter](static/description/screenshot_3.png) |
| ![Stage setup](static/description/screenshot_4.png) | ![All checklists](static/description/screenshot_5.png) |

## Configuration

Sales managers (Sales / Administrator) set up points and stage guards; salespeople tick points on the opportunities they can edit. Changes made as the superuser (`sudo()`, e.g. server-side automation) are not checked. Only stage moves are checked: an opportunity created straight in a later column is allowed, and moving backwards is free unless the target stage has *No Going Back*.

## Technical

- **Depends on**: `crm`
- **Models**: `simple.crm.checklist.item` (new); `crm.stage` (points, guards) and `crm.lead` (ticks, progress, the check in `write`) extended
- **Odoo versions**: see the branches of this repository (one branch per series)

## Support

Bugs and ideas: [GitHub issues](https://github.com/Paulius11/odoo-custom-addons/issues).
Free and open source under LGPL-3 by Paulius Gaizauskas.
