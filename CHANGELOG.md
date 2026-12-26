# Changelog

All notable changes to Nautilus BackSpace are documented here.
The format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/).
Earlier entries are reconstructed from the Git history.

## [Unreleased]

### Added

- `BackSpaceGnome50.py` also handles the Open and Save dialogs that Nautilus shows for the GNOME file chooser portal (`NautilusFileChooser` windows, Nautilus 50 and newer).
  - Tested on Fedora 45 with Nautilus 51.2, in a VM and on a physical machine, with Firefox and Yandex Browser.
  - Chromium and Google Chrome use the same dialogs and are expected to work, but have not been tested directly.
  - SHA-256 `67e0c9d6811f046c5def91bb53b97400bcc262aa8def898ed74ec2429f310cb1`.
- `install.sh` detects Ubuntu's patched Nautilus (native <kbd>Backspace</kbd>), explains that the extension is usually not needed, and asks before continuing.
- `tests/test_filechooser.py` for the dialog support.
- `docs/technical.md` with the technical details that used to be in the README.
- `docs/upstream-backspace-proposal.md`: internal draft of a proposal to GNOME for an optional native setting in Nautilus.

### Changed

- `install.sh`:
  - `VALIDATED_SYSTEMS` entries accept `*` as `VERSION_ID` and match a Nautilus version together with its updates (`51` matches 51.x).
  - "Tested": Fedora 45 with Nautilus 51.1 and 51.2, and openSUSE Tumbleweed and EndeavourOS with Nautilus 51.
  - Other systems with a supported Nautilus and API are reported as "Compatible", as information. Warnings are kept for legacy scripts and for Nautilus versions newer than the tested ones.
- `install.sh` and `uninstall.sh` recognise the first published `BackSpaceGnome50.py` and the experimental test build of the dialog support, so they are updated or removed as files of this project.
- The published installer worked unmodified on openSUSE Tumbleweed (Nautilus 51.2, nautilus-python 4.2.0, zypper) and EndeavourOS (Nautilus 51.2, nautilus-python 4.2.0, pacman).
- README shortened, with compatibility by distribution family and a note that Ubuntu usually does not need the extension. Technical details moved to `docs/technical.md`.

### Known limitations

- File dialogs that applications draw themselves (GTK 3, GTK 4 `GtkFileChooserDialog`, Qt) are not covered.
- The behavior together with Ubuntu's native <kbd>Backspace</kbd> has not been tested on Ubuntu.

### Unchanged

- `BackSpaceGnome31-46.py`, `BackSpaceGnome47.py` and `BackSpaceGnome49.py`.

## 2026-12-25 (b4eefad)

### Added

- `BackSpaceGnome50.py` for Nautilus 50 and newer (Nautilus API 4.1). SHA-256 `93d2b4dd6c0380ad36a56d6fa4952c387382217893afeb261cacaa99fd8e3366`.
  - Validated in a Fedora 45 Workstation VM with Wayland: Nautilus 51.1 (20/20 manual functional tests) and Nautilus 51.2 (follow-up validation).
  - Returns the real result of `activate_action("slot.up")`, so the key is not consumed when the action does not exist.
  - Keeps <kbd>Backspace</kbd> in text fields: `Gtk.Editable` and `Gtk.TextView`, including widgets inside them.
  - Returns `Nautilus.OperationResult.COMPLETE` from `update_file_info`.
  - Project marker line, so the installer can recognise its own files.
- `install.sh`: optional per-user installer. It detects the system, selects the compatible script (legacy ones included), installs missing packages only after confirmation and never enables repositories, backs up previous versions, detects duplicates, protects third-party files and asks before restarting Nautilus. Options `--dry-run` and `--help`.
- `uninstall.sh`: removes only this project's files and keeps a backup copy. Options `--dry-run`, `--remove-backups` and `--help`.
- Automated tests in `tests/`.
- Logo (`assets/logo.svg`), English `README.md`, Spanish `README.es.md`, `CONTRIBUTING.md` and this changelog.

### Changed

- README rewritten. The old list of build tools, kernel packages and RPM Fusion is no longer required.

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
