# Release notes

## 17.0.4.1.4

- When translation mode is on, its top-bar icon sits on a small white chip instead of a full-height white tile.
- The draft count next to the icon is no longer cut off at the top; it looks like the other top-bar counters.

## 17.0.4.1.3

- When translation mode is on, its top-bar icon shows on a white tile instead of turning green, which was hard to see.

## 17.0.4.1.2

- Translation mode lists every place a text appears; it stopped at 60, so a common word like "Name" could miss the label you clicked.
- Clicking a column header or value in a sub-list pre-ticks that list's own field, not the form's.

## 17.0.4.1.1

- The translation-mode icon in the top bar lines up with the other icons and uses their color.
- The translation-mode icon is now a pencil, so it no longer looks like a language switcher.

## 17.0.4.1.0

- Code-term changes reach every worker of a multi-worker server, and stay within their own database.
- Translators can no longer create changes or history entries directly, or point a term at another record.
- Rebuilding the term list is refused for users outside the Translator group.
- Translation mode: the Close button of an error dialog and notifications work again.
- English users get a notice instead of an English term list nobody can edit.
- The column you type in gets room in the Terms and Changes lists.

## 17.0.4.0.0

- Saved translations now apply to every module's strings (Python `_()` and JS `_t`), not only this addon's.
- Menus, field labels, selection values, view text and action names can be translated too.
- Edits are drafts until Apply; every Apply and Revert is kept in History.
- Revert one term, one change set, or everything back to Odoo's own translation; uninstalling restores the originals.
- Changes come back by themselves after a module upgrade or a language reload.
- Translation mode: click any text; one popup per click; it lists every place that text appears.
- One Terms list replaces Browse All, Comparison and Quick Translation.
- New Translator group; Settings admins have it.
- Translations that drop placeholders or add HTML tags are refused.
- Lithuanian translation of the addon's own screens.
- The term list rebuilds itself after modules are installed or upgraded.
