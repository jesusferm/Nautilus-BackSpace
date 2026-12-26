#!/usr/bin/env python
# created by linuxitos (mod GNOME 50)
# Nautilus-BackSpace: https://github.com/jesusferm/Nautilus-BackSpace
# nautilus-backspace-script: BackSpaceGnome50
import gi
import sys

gi.require_version('Nautilus', '4.1')
gi.require_version('Gtk', '4.0')
gi.require_version('Gdk', '4.0')

from gi.repository import GObject, Nautilus, Gtk, Gdk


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
            if isinstance(window, Gtk.ApplicationWindow):
                self._attach_controller(window)

    def update_file_info(self, file: Nautilus.FileInfo):
        return Nautilus.OperationResult.COMPLETE

    def on_window_added(self, app, window):
        if isinstance(window, Gtk.ApplicationWindow):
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
