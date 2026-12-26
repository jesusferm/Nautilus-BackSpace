#!/usr/bin/env python3
"""Isolated tests for BackSpaceGnome50.py.

The extension module is loaded directly from the repository. Nautilus is not
started and the installed extension is not touched: windows are plain
Gtk.Window objects that are never shown, and "slot.up" is a fake action.

GTK widget tests need a display (Wayland or X11). Without one they are
reported as skipped, never as passed.

Run from anywhere:
    python3 tests/test_backspace.py
"""
import importlib.util
import sys
import unittest
from pathlib import Path

sys.dont_write_bytecode = True

import gi  # noqa: E402

gi.require_version('Gtk', '4.0')
gi.require_version('Gdk', '4.0')
from gi.repository import Gdk, Gio, Gtk  # noqa: E402

REPO = Path(__file__).resolve().parent.parent
SCRIPT = REPO / "BackSpaceGnome50.py"

HAVE_DISPLAY = Gtk.init_check()


def load_extension():
    spec = importlib.util.spec_from_file_location("backspace_gnome50", SCRIPT)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


MOD = load_extension()
NO_MODS = Gdk.ModifierType(0)


def find_descendant(widget, wanted_type):
    child = widget.get_first_child()
    while child is not None:
        if isinstance(child, wanted_type):
            return child
        found = find_descendant(child, wanted_type)
        if found is not None:
            return found
        child = child.get_next_sibling()
    return None


class FakeFocusWindow:
    """Window stand-in whose focus can be any widget, even unfocusable ones."""

    def __init__(self, focus, result=True):
        self._focus = focus
        self._result = result
        self.activated = []

    def get_focus(self):
        return self._focus

    def activate_action(self, name, args):
        self.activated.append(name)
        return self._result


class ApiTests(unittest.TestCase):

    def test_operation_result_complete_exists(self):
        self.assertTrue(hasattr(MOD.Nautilus.OperationResult, "COMPLETE"))

    def test_update_file_info_returns_complete(self):
        self.assertEqual(MOD.BackspaceBack.update_file_info(None, None),
                         MOD.Nautilus.OperationResult.COMPLETE)

    def test_textview_is_not_editable(self):
        # Reason for the explicit Gtk.TextView guard.
        self.assertFalse(issubclass(Gtk.TextView, Gtk.Editable))

    def test_project_marker_present(self):
        text = SCRIPT.read_text(encoding="utf-8")
        self.assertIn("# nautilus-backspace-script: BackSpaceGnome50", text)
        self.assertNotIn("slot.back", text)
        self.assertNotIn("\t", text)


@unittest.skipUnless(HAVE_DISPLAY, "no display available for GTK widgets")
class KeyHandlerTests(unittest.TestCase):

    def setUp(self):
        self.ext = MOD.BackspaceBack()
        self.calls = []

    def make_window(self, with_action=True):
        window = Gtk.Window()
        box = Gtk.Box()
        window.set_child(box)
        group = Gio.SimpleActionGroup()
        if with_action:
            action = Gio.SimpleAction.new("up", None)
            action.connect("activate", lambda *a: self.calls.append("up"))
            group.add_action(action)
        window.insert_action_group("slot", group)
        return window, box

    def press(self, window, keyval=Gdk.KEY_BackSpace, state=NO_MODS):
        return self.ext.on_key_pressed(None, keyval, 0, state, window)

    def test_navigates_from_non_text_widget(self):
        window, box = self.make_window()
        button = Gtk.Button()
        box.append(button)
        window.set_focus(button)
        self.assertIs(self.press(window), True)
        self.assertEqual(self.calls, ["up"])

    def test_text_widgets_keep_backspace(self):
        for widget_type in (Gtk.Entry, Gtk.SearchEntry, Gtk.Text,
                            Gtk.TextView, Gtk.PasswordEntry):
            with self.subTest(widget=widget_type.__name__):
                window, box = self.make_window()
                widget = widget_type()
                box.append(widget)
                window.set_focus(widget)
                self.calls.clear()
                self.assertIs(self.press(window), False)
                self.assertEqual(self.calls, [])

    def test_empty_entry_keeps_backspace(self):
        window, box = self.make_window()
        entry = Gtk.Entry()
        box.append(entry)
        window.set_focus(entry)
        self.assertEqual(entry.get_text(), "")
        self.assertIs(self.press(window), False)
        self.assertEqual(self.calls, [])

    def test_non_editable_descendant_of_search_entry(self):
        entry = Gtk.SearchEntry()
        icon = find_descendant(entry, Gtk.Image)
        self.assertIsNotNone(icon, "SearchEntry has no Gtk.Image child")
        self.assertNotIsInstance(icon, (Gtk.Editable, Gtk.TextView))
        window = FakeFocusWindow(icon)
        self.assertIs(self.ext.on_key_pressed(None, Gdk.KEY_BackSpace, 0,
                                              NO_MODS, window), False)
        self.assertEqual(window.activated, [])

    def test_non_editable_descendant_of_textview(self):
        textview = Gtk.TextView()
        button = Gtk.Button()
        textview.add_overlay(button, 0, 0)
        self.assertIsNot(button.get_parent(), None)
        self.assertNotIsInstance(button, (Gtk.Editable, Gtk.TextView))
        window = FakeFocusWindow(button)
        self.assertIs(self.ext.on_key_pressed(None, Gdk.KEY_BackSpace, 0,
                                              NO_MODS, window), False)
        self.assertEqual(window.activated, [])

    def test_non_text_descendant_still_navigates(self):
        box = Gtk.Box()
        button = Gtk.Button()
        box.append(button)
        window = FakeFocusWindow(button)
        self.assertIs(self.ext.on_key_pressed(None, Gdk.KEY_BackSpace, 0,
                                              NO_MODS, window), True)
        self.assertEqual(window.activated, ["slot.up"])

    def test_modifiers_are_ignored(self):
        window, box = self.make_window()
        button = Gtk.Button()
        box.append(button)
        window.set_focus(button)
        for mods in (Gdk.ModifierType.CONTROL_MASK, Gdk.ModifierType.SHIFT_MASK,
                     Gdk.ModifierType.ALT_MASK, Gdk.ModifierType.SUPER_MASK):
            with self.subTest(mods=mods):
                self.assertIs(self.press(window, state=mods), False)
        self.assertEqual(self.calls, [])

    def test_other_keys_are_ignored(self):
        window, box = self.make_window()
        self.assertIs(self.press(window, keyval=Gdk.KEY_a), False)
        self.assertIs(self.press(window, keyval=Gdk.KEY_Delete), False)
        self.assertEqual(self.calls, [])

    def test_missing_action_does_not_swallow_key(self):
        window, box = self.make_window(with_action=False)
        button = Gtk.Button()
        box.append(button)
        window.set_focus(button)
        self.assertIs(self.press(window), False)

    def test_no_focus(self):
        window, _ = self.make_window()
        self.assertIs(self.press(window), True)
        self.assertEqual(self.calls, ["up"])

    @staticmethod
    def count_key_controllers(window):
        controllers = window.observe_controllers()
        return sum(isinstance(controllers.get_item(i), Gtk.EventControllerKey)
                   for i in range(controllers.get_n_items()))

    def test_duplicate_attach_is_prevented(self):
        # Gtk.Window owns key controllers of its own, so count the difference.
        window, _ = self.make_window()
        before = self.count_key_controllers(window)
        self.ext._attach_controller(window)
        self.ext._attach_controller(window)
        self.assertEqual(self.count_key_controllers(window) - before, 1)
        self.assertTrue(window._backspace_nav_attached)

    def test_plain_window_is_ignored_by_window_added(self):
        window, _ = self.make_window()
        before = self.count_key_controllers(window)
        self.ext.on_window_added(None, window)
        self.assertEqual(self.count_key_controllers(window) - before, 0)

    def test_duplicate_attach_application_window(self):
        app = Gtk.Application()
        window = Gtk.ApplicationWindow()
        before = self.count_key_controllers(window)
        self.ext.on_window_added(app, window)
        self.ext.on_window_added(app, window)
        self.ext._attach_controller(window)
        self.assertEqual(self.count_key_controllers(window) - before, 1)


if __name__ == "__main__":
    result = unittest.main(exit=False, verbosity=2).result
    sys.exit(0 if result.wasSuccessful() else 1)
