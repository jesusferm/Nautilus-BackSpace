#!/usr/bin/env python
# created by linuxitos (mod GNOME 50)
# Nautilus-BackSpace: https://github.com/jesusferm/Nautilus-BackSpace
# nautilus-backspace-script: BackSpaceGnome50
#
# Backspace opens the parent folder in Nautilus windows and in the Open and
# Save dialogs that Nautilus shows for the GNOME file chooser portal.
import gi
import sys

gi.require_version('Nautilus', '4.1')
gi.require_version('Gtk', '4.0')
gi.require_version('Gdk', '4.0')

from gi.repository import GObject, Nautilus, Gtk, Gdk

# Nautilus windows that are not Gtk.ApplicationWindow but host a window slot
# with the "slot.up" action. NautilusFileChooser is an AdwWindow.
EXTRA_WINDOW_TYPES = ("NautilusFileChooser",)


def _type_name(window):
    return type(window).__gtype__.name


def _is_supported_window(window):
    """Return True for Nautilus windows and Nautilus file chooser dialogs."""
    if isinstance(window, Gtk.ApplicationWindow):
        return True
    return isinstance(window, Gtk.Window) and _type_name(window) in EXTRA_WINDOW_TYPES


def _is_text_input(widget):
    """Return True if widget, or one of its ancestors, is a text input."""
    while widget is not None:
        if isinstance(widget, (Gtk.Editable, Gtk.TextView)):
            return True
        widget = widget.get_parent()
    return False


class BackspaceBack(GObject.GObject, Nautilus.InfoProvider):

    def __init__(self):
        super().__init__()

        app = Gtk.Application.get_default()
        if not app:
            print("[BackspaceBack] Gtk.Application.get_default() is None", file=sys.stderr)
            return

        app.connect("window-added", self.on_window_added)

        for window in app.get_windows():
            self._maybe_attach(window)

    def update_file_info(self, file: Nautilus.FileInfo):
        return Nautilus.OperationResult.COMPLETE

    def on_window_added(self, app, window):
        self._maybe_attach(window)

    def _maybe_attach(self, window):
        if _is_supported_window(window):
            self._attach_controller(window)

    def _attach_controller(self, window: Gtk.Window):
        if getattr(window, "_backspace_nav_attached", False):
            return

        key_controller = Gtk.EventControllerKey.new()
        key_controller.connect("key-pressed", self.on_key_pressed, window)
        window.add_controller(key_controller)

        window._backspace_nav_attached = True

    def on_key_pressed(self, controller, keyval, keycode, state, window: Gtk.Window):
        if keyval != Gdk.KEY_BackSpace:
            return False

        if state & Gtk.accelerator_get_default_mod_mask():
            return False

        if _is_text_input(window.get_focus()):
            return False

        try:
            # Returns False when the action is not found (for example in a
            # window without a slot), so the key event keeps propagating.
            return bool(window.activate_action("slot.up", None))
        except Exception as e:
            print(f"[BackspaceBack] Error activating 'slot.up': {e}", file=sys.stderr)
            return False


def init():
    return BackspaceBack()
