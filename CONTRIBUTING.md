# Contributing to Nautilus BackSpace

Thank you for helping. The project is small on purpose. Keep changes small, focused and easy to review.

## Ground rules

- Keep the extension lightweight: one Python file, no new dependencies.
- Keep the behavior: <kbd>Backspace</kbd> calls `slot.up` (parent folder), never `slot.back` (history). Text fields and key combinations must keep their normal behavior.
- No global key remapping, no changes to system files.
- The legacy scripts (`BackSpaceGnome31-46.py`, `BackSpaceGnome47.py`, `BackSpaceGnome49.py`) are kept unchanged.
- If you change a published script, add its SHA-256 to `KNOWN_HASHES` in **both** `install.sh` and `uninstall.sh`. The tests check this.
- The installers must never overwrite or remove files that do not belong to this project. They must never run as root, enable repositories or restart Nautilus without asking.
- Do not claim support you have not tested. Use the statuses from the README: Tested, Available not tested, Legacy, Unsupported, Under investigation.
- An environment becomes "Tested" only after it has been validated in a virtual machine. Then add its exact entry to `VALIDATED_SYSTEMS` in `install.sh` (`<ID> <VERSION_ID> <Nautilus version>`) and to the README section "Validated environments".
- Document only the checks that were actually run for each environment, with their real results. Do not carry results over from another version.
- Keep both installation methods working and documented. The installer is optional; manual installation must stay possible.

## Before opening a pull request

```bash
bash tests/run_tests.sh
```

All checks must pass. ShellCheck is run when it is installed.

For changes that affect key handling, also test manually, preferably in a virtual machine:

- icon view, list view, tree view and expanded folders;
- several windows and tabs;
- search bar (with text and empty), location bar, rename, new folder;
- <kbd>Ctrl</kbd>, <kbd>Shift</kbd> and <kbd>Alt</kbd> with <kbd>Backspace</kbd>.

Write down the distribution, the Nautilus version (`nautilus --version`) and the nautilus-python version in the pull request.

## Reporting problems

Open an issue with:

- the distribution and version, Nautilus version, and Wayland or X11;
- the output of `./install.sh --dry-run`;
- lines starting with `[BackspaceBack]` when Nautilus is started from a terminal (`nautilus -q; nautilus`);
- the steps to reproduce the problem.

## Style

- Python: PEP 8, no tabs, messages in English.
- Shell: Bash with `set -euo pipefail`, ShellCheck clean, messages in English.
- Documentation: `README.md` in English and `README.es.md` in Spanish, kept in sync.

## License

By contributing, you agree that your contributions are released under the [MIT License](LICENSE) of the project.
