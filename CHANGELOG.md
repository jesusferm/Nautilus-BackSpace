# Changelog

All notable changes to Nautilus BackSpace are documented here.
The format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/).
Earlier entries are reconstructed from the Git history.

## [Unreleased]

### Added

- `BackSpaceGnome50.py` for Nautilus 50 and newer (Nautilus API 4.1).
  - Validated on 2026-12-25 in a Fedora 45 Workstation VM with Wayland. SHA-256 `93d2b4dd6c0380ad36a56d6fa4952c387382217893afeb261cacaa99fd8e3366`.
    - Nautilus 51.1 (GNOME Shell 51.1): full validation. 20/20 manual functional tests, 17/17 extension tests and 63/63 installer tests.
    - Nautilus 51.2-3.fc45 (GNOME Shell 51.2): follow-up validation. 17/17 extension tests, 66/66 installer tests, manual use, uninstall, reinstall and backup creation.
  - Returns the real result of `activate_action("slot.up")`, so the key is not consumed when the action does not exist.
  - Keeps <kbd>Backspace</kbd> in text fields: `Gtk.Editable` and `Gtk.TextView`, including widgets inside them.
  - Returns `Nautilus.OperationResult.COMPLETE` from `update_file_info`.
  - Project marker line, so the installer can recognise its own files.
  - Diagnostic messages in English on `sys.stderr`.
- `install.sh`:
  - Detects the distribution, Nautilus, GNOME Shell, Python, PyGObject, GTK 4, Gdk 4, the Nautilus API and nautilus-python.
  - Selects the compatible script, including the legacy ones.
  - Installs missing packages only after confirmation, and never enables repositories.
  - Backs up previous versions, detects duplicates and protects third-party files.
  - Options `--dry-run` and `--help`.
  - Reports "Tested" only for validated environments (`VALIDATED_SYSTEMS`: Fedora 45 with Nautilus 51.1 or 51.2, exact match). Every other environment is reported as "Available, not tested", "Legacy" or "Not tested".
  - The installer is optional. Manual installation is still documented and gives the same result.
- `uninstall.sh`: removes only this project's files and keeps a backup copy. Options `--dry-run`, `--remove-backups` and `--help`.
- Automated tests in `tests/`.
- Logo (`assets/logo.svg`), English `README.md`, Spanish `README.es.md`, `CONTRIBUTING.md` and this changelog.

### Changed

- README rewritten. The old list of build tools, kernel packages and RPM Fusion is no longer required.

### Known limitations

- File open and save dialogs of other applications (GTK file chooser, XDG Desktop Portal) are not supported. Their investigation is planned.

### Unchanged

- `BackSpaceGnome31-46.py`, `BackSpaceGnome47.py` and `BackSpaceGnome49.py` are kept as they were, for historical compatibility.

## 2026-03-15

- README update.

## 2026-02-15

- `BackSpaceGnome49.py`: comment about `slot.back` for the tree view.

## 2025-11-17

- `BackSpaceGnome49.py` for GNOME 49 (Nautilus API 4.1). It uses a key controller per window and calls `slot.up`.

## 2025-01-21

- README update.

## 2024-09-20

- `BackSpaceGnome47.py` for GNOME 47 (Fedora 41). It maps <kbd>Backspace</kbd> to `slot.up`.
- `BackSpace.py` renamed to `BackSpaceGnome31-46.py`, with the same content.

## 2023-03-15

- MIT license added. Tested versions updated in the README.

## 2022-11-07

- First release: `BackSpace.py` maps <kbd>Backspace</kbd> to `win.up` in Nautilus 43 on Fedora 37 and newer.
