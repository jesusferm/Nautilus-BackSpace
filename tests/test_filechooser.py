#!/usr/bin/env python3
"""Isolated tests for the file chooser support in BackSpaceGnome50.py.

A Gtk.Window subclass registered with the GType name "NautilusFileChooser"
stands in for the Open and Save dialog that Nautilus shows for the file
chooser portal. Nautilus is not started and the installed extension is not
touched. Widget tests need a display; without one they are skipped.

Run from anywhere:
    python3 tests/test_filechooser.py
"""
import importlib.util
import sys
import unittest
from pathlib import Path
from unittest import mock

sys.dont_write_bytecode = True

import gi  # noqa: E402

gi.require_version('Gtk', '4.0')
gi.require_version('Gdk', '4.0')
from gi.repository import Gdk, Gio, Gtk  # noqa: E402

REPO = Path(__file__).resolve().parent.parent
SCRIPT = REPO / "BackSpaceGnome50.py"

HAVE_DISPLAY = Gtk.init_check()
NO_MODS = Gdk.ModifierType(0)


def load(path, name):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


MOD = load(SCRIPT, "backspace_gnome50_filechooser")


class FakeFileChooser(Gtk.Window):
    """Same GType name as Nautilus' file chooser dialog (an AdwWindow)."""
    __gtype_name__ = "NautilusFileChooser"


class OtherWindow(Gtk.Window):
    __gtype_name__ = "NbsTestOtherWindow"


class FakeApp:
    def __init__(self, windows):
        self._windows = windows
        self.handlers = []

    def connect(self, signal, handler):
        self.handlers.append((signal, handler))

    def get_windows(self):
        return list(self._windows)


def make_extension(windows):
    app = FakeApp(windows)
    with mock.patch.object(MOD.Gtk.Application, "get_default", return_value=app):
        ext = MOD.BackspaceBack()
    return ext, app


class StaticTests(unittest.TestCase):

    def test_no_diagnostic_code(self):
        text = SCRIPT.read_text(encoding="utf-8")
        self.assertNotIn("NAUTILUS_BACKSPACE_DEBUG", text)
        self.assertNotIn("experimental", text.lower())
        self.assertIn("NautilusFileChooser", text)


@unittest.skipUnless(HAVE_DISPLAY, "no display available for GTK widgets")
class WindowSelectionTests(unittest.TestCase):

    def test_supported_window_types(self):
        self.assertTrue(MOD._is_supported_window(Gtk.ApplicationWindow()))
        self.assertTrue(MOD._is_supported_window(FakeFileChooser()))
        self.assertFalse(MOD._is_supported_window(Gtk.Window()))
        self.assertFalse(MOD._is_supported_window(OtherWindow()))

    def test_type_name_of_registered_subclass(self):
        self.assertEqual(MOD._type_name(FakeFileChooser()), "NautilusFileChooser")


@unittest.skipUnless(HAVE_DISPLAY, "no display available for GTK widgets")
class LifecycleTests(unittest.TestCase):

    @staticmethod
    def key_controllers(window):
        controllers = window.observe_controllers()
        return sum(isinstance(controllers.get_item(i), Gtk.EventControllerKey)
                   for i in range(controllers.get_n_items()))

    def test_existing_windows_at_startup(self):
        chooser, main, plain = FakeFileChooser(), Gtk.ApplicationWindow(), Gtk.Window()
        before = {w: self.key_controllers(w) for w in (chooser, main, plain)}
        _, app = make_extension([chooser, main, plain])
        self.assertEqual([s for s, _ in app.handlers], ["window-added"])
        self.assertEqual(self.key_controllers(chooser) - before[chooser], 1)
        self.assertEqual(self.key_controllers(main) - before[main], 1)
        self.assertEqual(self.key_controllers(plain) - before[plain], 0)

    def test_windows_added_later(self):
        ext, _ = make_extension([])
        chooser, other = FakeFileChooser(), OtherWindow()
        before_c, before_o = self.key_controllers(chooser), self.key_controllers(other)
        ext.on_window_added(None, chooser)
        ext.on_window_added(None, other)
        self.assertEqual(self.key_controllers(chooser) - before_c, 1)
        self.assertEqual(self.key_controllers(other) - before_o, 0)

    def test_no_duplicate_controllers(self):
        chooser = FakeFileChooser()
        before = self.key_controllers(chooser)
        ext, _ = make_extension([chooser])
        ext.on_window_added(None, chooser)
        ext._maybe_attach(chooser)
        self.assertEqual(self.key_controllers(chooser) - before, 1)


@unittest.skipUnless(HAVE_DISPLAY, "no display available for GTK widgets")
class FileChooserKeyTests(unittest.TestCase):

    def setUp(self):
        self.ext, _ = make_extension([])
        self.calls = []

    def make_chooser(self, with_action=True):
        window = FakeFileChooser()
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

    def test_navigates_from_file_view(self):
        window, box = self.make_chooser()
        button = Gtk.Button()
        box.append(button)
        window.set_focus(button)
        self.assertIs(self.press(window), True)
        self.assertEqual(self.calls, ["up"])

    def test_filename_search_and_location_fields_keep_backspace(self):
        for widget_type in (Gtk.Entry, Gtk.SearchEntry, Gtk.Text, Gtk.TextView):
            with self.subTest(widget=widget_type.__name__):
                window, box = self.make_chooser()
                widget = widget_type()
                box.append(widget)
                window.set_focus(widget)
                self.calls.clear()
                self.assertIs(self.press(window), False)
                self.assertEqual(self.calls, [])

    def test_modifiers_and_other_keys(self):
        window, box = self.make_chooser()
        button = Gtk.Button()
        box.append(button)
        window.set_focus(button)
        for mods in (Gdk.ModifierType.CONTROL_MASK, Gdk.ModifierType.SHIFT_MASK,
                     Gdk.ModifierType.ALT_MASK):
            with self.subTest(mods=mods):
                self.assertIs(self.press(window, state=mods), False)
        self.assertIs(self.press(window, keyval=Gdk.KEY_a), False)
        self.assertEqual(self.calls, [])

    def test_missing_action_is_not_swallowed(self):
        window, box = self.make_chooser(with_action=False)
        button = Gtk.Button()
        box.append(button)
        window.set_focus(button)
        self.assertIs(self.press(window), False)


if __name__ == "__main__":
    result = unittest.main(exit=False, verbosity=2).result
    sys.exit(0 if result.wasSuccessful() else 1)
