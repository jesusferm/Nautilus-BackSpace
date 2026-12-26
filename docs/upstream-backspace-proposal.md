# Proposal: optional Backspace navigation in Nautilus (internal draft)

Status: internal draft, not submitted. This initiative is independent of the
Nautilus BackSpace extension. No Nautilus C code has been written for it yet.
For how the extension works, see [technical.md](technical.md).

## Summary

Add an optional GSettings key to Nautilus that makes <kbd>Backspace</kbd> open
the parent folder, as <kbd>Alt</kbd>+<kbd>Up</kbd> does. The default stays as
it is today (off). Because the Nautilus window slot is shared by the main
windows and by the file chooser portal dialog, one change would cover both.

## Current behavior upstream

- Nautilus maps the parent folder to <kbd>Alt</kbd>+<kbd>Up</kbd> (`slot.up`).
  <kbd>Backspace</kbd> only edits text and the search query.
- Since GNOME 47, xdg-desktop-portal-gnome delegates the FileChooser portal to
  Nautilus. Open and Save dialogs requested through the portal (Firefox,
  Chromium, GTK 4 apps using `GtkFileDialog`, Flatpak apps) are
  `NautilusFileChooser` windows that embed a `NautilusWindowSlot`.

## What Ubuntu does

Ubuntu's Nautilus package carries `debian/patches/ubuntu/ubuntu_backspace_behaviour.patch`
(Jeremy Bícha, 2022, "Restore backspace for going to parent folder"). Checked in
`nautilus_51.0.1-0ubuntu3.debian.tar.xz`:

- It changes only `src/nautilus-window-slot.c`, two lines.
- It registers <kbd>Backspace</kbd> as an extra shortcut for `slot.up` in the
  slot's shortcut controller (managed scope, bubble phase). It also adds an
  alias action that nothing uses.
- Text fields are protected implicitly: the focused text widget handles
  <kbd>Backspace</kbd> before the event bubbles up to the shortcut manager.
- It works in the portal dialogs because they reuse the window slot and its
  shortcuts.
- Ubuntu does not patch GTK 3 or GTK 4 for this, and Debian does not carry the
  patch.

## Evidence from the Nautilus BackSpace extension

The extension implements the same behavior without changing Nautilus, which
shows that the approach works in both kinds of window:

- It attaches a bubble-phase key controller to regular Nautilus windows and to
  `NautilusFileChooser` dialogs. It calls `slot.up` on a plain
  <kbd>Backspace</kbd> and leaves the key alone while a text widget has focus.
- Regular windows: validated on Fedora 45 with Nautilus 51.1 (20 manual checks:
  icon, list and tree views, several windows and tabs, search, location bar,
  rename, new folder, modifiers) and Nautilus 51.2.
- Portal dialogs: validated on Fedora 45 with Nautilus 51.2, in a VM and on a
  physical machine, with Firefox and Yandex Browser. The parent folder opens
  one level per press, and the file name, search and location fields keep
  deleting text.
- Not tested yet: Chromium and Google Chrome (expected to behave the same,
  because they use the same portal dialog), and Ubuntu with its native patch.

A native setting would make this work without an extension and without
depending on Nautilus' internal window types.

## History of user requests

- GNOME Bugzilla [692188](https://bugzilla.gnome.org/show_bug.cgi?id=692188) and
  [701128](https://bugzilla.gnome.org/show_bug.cgi?id=701128) (2013): Backspace
  was removed as "parent folder" from the GTK file chooser. The rationale was
  that one key with two meanings depending on focus was unpredictable.
- GNOME Bugzilla [752277](https://bugzilla.gnome.org/show_bug.cgi?id=752277)
  (2015): users missing Backspace in Nautilus. The answer pointed to
  <kbd>Alt</kbd>+<kbd>Up</kbd>.
- Ask Ubuntu questions [289535](https://askubuntu.com/questions/289535),
  [722125](https://askubuntu.com/questions/722125) and
  [1046296](https://askubuntu.com/questions/1046296) (the last one about the
  file dialogs).
- Several independent extensions restore the key: this project,
  riclc/nautilus_backspace, EstebanForge/nautilus-backspace-nav,
  gleb-kun/nautilus-backspace, TheWeirdDev/nautilus-backspace and
  darrenoshan/nautilus_backspace.
- A major distribution (Ubuntu) has kept a downstream patch since 2022.

## Proposed change

1. New key in `org.gnome.nautilus.preferences`, for example
   `backspace-goes-up` (boolean, default `false`), with a summary and
   description that explain the behavior.
2. When the key is `true`, the window slot adds a <kbd>Backspace</kbd> shortcut
   for `slot.up` to its existing shortcut controller. When it becomes `false`,
   the shortcut is removed. The slot listens to changes of the key, so no
   restart is needed.
3. Text fields keep their behavior because the shortcut stays in the bubble
   phase, as in Ubuntu's patch. Tests should cover the search bar (with and
   without text), the location entry, rename, new folder and the file chooser
   name field.
4. No change to the Preferences window at first. Whether to expose the option
   in the interface is a design question for the maintainers.
5. Distributions could enable it with a GSettings override. Ubuntu could then
   replace its patch with an override that sets the default to `true`.

## Open questions for the maintainers

- Is an opt-in setting acceptable, given the 2013 design decision?
- Should the key also apply to the file chooser portal dialog, or only to the
  main windows? Sharing the slot makes "both" the simplest option.
- How should <kbd>Backspace</kbd> behave while the search bar is visible but the
  focus is in the file view?
- Should the setting be visible in Preferences?

## Plan

1. Open an issue on the [GNOME/nautilus](https://gitlab.gnome.org/GNOME/nautilus)
   GitLab with this summary. Ask whether the maintainers and designers would
   accept the setting before writing code.
2. If they agree, prepare a merge request with the GSettings key, the
   shortcut handling and tests. Code for Nautilus is written from scratch under
   Nautilus' license (GPL-3.0-or-later). Nothing is taken from this MIT project
   or copied from Ubuntu's patch without attribution.
3. Coordinate with the Ubuntu desktop team about replacing their patch.
4. Keep the Nautilus BackSpace extension for Nautilus versions without the
   setting.
