# Contributing to Nautilus BackSpace

Thank you for helping. The project is small on purpose. Keep changes small, focused and easy to review. Technical details are in [docs/technical.md](docs/technical.md).

## Ground rules

- Keep the extension lightweight: one Python file, no new dependencies.
- Keep the behavior: <kbd>Backspace</kbd> calls `slot.up` (parent folder), never `slot.back` (history), in bubble phase. Text fields and key combinations must keep their normal behavior.
- Supported windows are regular Nautilus windows and Nautilus' file chooser dialogs (`NautilusFileChooser`). Do not attach to other windows without a test and a functional check.
- No global key remapping, no changes to system files, no patched libraries.
- The legacy scripts (`BackSpaceGnome31-46.py`, `BackSpaceGnome47.py`, `BackSpaceGnome49.py`) are kept unchanged.
- If you change a published script, add its new SHA-256 to `KNOWN_HASHES` in **both** `install.sh` and `uninstall.sh`, and keep the old ones so earlier installations are still recognised. The tests check this.
- The installers must never overwrite or remove files that do not belong to this project. They must never run as root, enable repositories or restart Nautilus without asking.
- Keep both installation methods working and documented. The installer is optional; manual installation must stay possible.

## Compatibility claims

- Do not claim support you have not tested. A distribution may be listed as compatible when it shares the packages of a tested one (for example Arch Linux and EndeavourOS).
- An environment becomes "Tested" only after it has been validated, preferably in a virtual machine. Then add it to `VALIDATED_SYSTEMS` in `install.sh` and to "Tested environments" in [docs/technical.md](docs/technical.md#tested-environments).
- Document only the checks that were actually run, with their real results. Do not carry results over from another version or application. For example, Chromium and Google Chrome are expected to work in the file dialogs but have not been tested directly.

## Before opening a pull request

```bash
bash tests/run_tests.sh
```

All checks must pass. ShellCheck is run when it is installed. The suites are:

- `tests/test_backspace.py`: key handling in Nautilus windows, with hidden GTK windows and a simulated `slot.up` action.
- `tests/test_filechooser.py`: the same for a simulated `NautilusFileChooser` dialog, plus window selection and lifecycle.
- `tests/test_installers.py`: `install.sh` and `uninstall.sh` in temporary folders with an isolated `PATH`; `sudo`, package managers and Nautilus are simulated.

Widget tests need a display; without one they are reported as skipped. None of the tests install anything or touch the active Nautilus installation.

For changes that affect key handling, also test manually, preferably in a virtual machine:

- icon view, list view, tree view and expanded folders;
- several windows and tabs;
- search bar (with text and empty), location bar, rename, new folder;
- an Open and a Save dialog from a browser that uses the portal (for example Firefox): parent folder, file name field, search and location;
- one folder per key press, never two;
- <kbd>Ctrl</kbd>, <kbd>Shift</kbd> and <kbd>Alt</kbd> with <kbd>Backspace</kbd>.

Write down the distribution, the Nautilus version (`nautilus --version`), the nautilus-python version and the applications used in the pull request.

## Planned work

- Real screenshots.
- A proposal to GNOME for an optional native setting in Nautilus: [docs/upstream-backspace-proposal.md](docs/upstream-backspace-proposal.md). It is independent of this extension.

## Reporting problems

Open an issue with:

- the distribution and version, Nautilus version, and Wayland or X11;
- the output of `./install.sh --dry-run`;
- lines starting with `[BackspaceBack]` when Nautilus is started from a terminal (`nautilus -q; nautilus`);
- for file dialogs, the application and whether `dbus-monitor` shows a portal call (see [docs/technical.md](docs/technical.md#open-and-save-dialogs));
- the steps to reproduce the problem.

## Style

- Python: PEP 8, no tabs, messages in English.
- Shell: Bash with `set -euo pipefail`, ShellCheck clean, messages in English.
- Documentation: `README.md` in English and `README.es.md` in Spanish, kept in sync and short. Technical details go in `docs/`.

## License

By contributing, you agree that your contributions are released under the [MIT License](LICENSE) of the project.
