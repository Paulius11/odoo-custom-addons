# Simple Approvals

[![Odoo 17.0](https://img.shields.io/badge/Odoo-17.0-714B67)](https://apps.odoo.com/apps/modules/17.0/simple_approval)
[![License: LGPL-3](https://img.shields.io/badge/license-LGPL--3-blue)](https://www.gnu.org/licenses/lgpl-3.0)

Make any button wait for approval: rules, levels, approve or reject

![Simple Approvals](static/description/screenshot_1.png)

## Why

Companies want a manager to say yes before a big purchase order, quote or bill goes out.
Odoo Community has only the purchase double validation (one amount, one group). This module
makes any button on any document wait for approval, with levels, conditions and a history.

## Features

- **Any button, any document**: pick the model and the button from a list (Confirm Order,
  Post, Validate, Archive…). Models with a chatter and activities.
- **Conditions**: only matching documents wait, e.g. Total of 5,000 or more.
- **Levels**: several rules on one button are asked in order, e.g. manager from 5,000, then
  director from 50,000.
- **Approve or reject**: approvers get an activity and a *To Approve* list with the partner
  and total; Approve works on several rows at once; Reject asks for a reason.
- **The button runs by itself** after the last approval. If it fails (rights, stock), the
  approval stays, the chatter says why and the requester presses the button again.
- **History**: who asked, who decided, when and why, on the document's chatter and in
  *Requests*. The requester is notified of every decision.

![Sent for approval](static/description/screenshot_2.png)
![History in the chatter](static/description/screenshot_3.png)

## Usage

1. **Approvals › Configuration › Approval Rules › New**: pick the model (e.g. Purchase
   Order), the button (*Confirm Order*), the approvers (users and/or a group) and a
   condition. Add a second rule on the same button with a higher *Level order* for a
   second level.
2. A user clicks the button on a matching document: instead of running, it says *sent for
   approval*, and the chatter shows who it waits for.
3. Approvers open **Approvals › To Approve** (or the activity) and click **Approve** or
   **Reject**. After the last level, the button runs.

![Rule form](static/description/screenshot_4.png)

## Configuration

Rules are managed by settings administrators. Everyone else sees the requests they made or
may decide. Code running as superuser (`sudo()`, e.g. website checkout) is never held.

An approval is used once: pressing the button again later (e.g. after a reset to draft)
asks again. Not in this version: locking the document while it waits, substitutes,
"all approvers must approve", deadlines.

## Technical

- **Depends on**: `mail`
- **Models**: `simple.approval.rule`, `simple.approval.request` (with chatter and
  activities), wizard `simple.approval.reject.wizard`
- **How the hold works**: each rule's method is wrapped on the model's class at registry
  load, like core `base_automation` does; the wrapper reads the rules on every call.
- **Odoo versions**: see the branches of this repository (one branch per series)

## Support

Bugs and ideas: [GitHub issues](https://github.com/Paulius11/odoo-custom-addons/issues).
Free and open source under LGPL-3 by Paulius Gaizauskas.
