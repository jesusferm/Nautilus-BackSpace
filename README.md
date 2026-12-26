<div align="center">

<img src="assets/logo.svg" width="128" height="128" alt="Nautilus BackSpace logo">

# Nautilus BackSpace

**Press <kbd>Backspace</kbd> to go to the parent folder in GNOME Files (Nautilus).**

A small Nautilus Python extension by Linuxitos. No global shortcuts, no system files changed.

[![GitHub stars](https://img.shields.io/github/stars/jesusferm/Nautilus-BackSpace?style=flat&logo=github&color=33c748)](https://github.com/jesusferm/Nautilus-BackSpace/stargazers)
[![GitHub forks](https://img.shields.io/github/forks/jesusferm/Nautilus-BackSpace?style=flat&logo=github&color=33c748)](https://github.com/jesusferm/Nautilus-BackSpace/network/members)
[![License: MIT](https://img.shields.io/badge/License-MIT-33c748)](LICENSE)
[![Python 3](https://img.shields.io/badge/Python-3-33c748?logo=python&logoColor=white)](https://gitlab.gnome.org/GNOME/nautilus-python)
[![GTK 4](https://img.shields.io/badge/GTK-4-33c748?logo=gtk&logoColor=white)](https://www.gtk.org/)
[![GNOME Files](https://img.shields.io/badge/GNOME-Files%20%28Nautilus%29-33c748?logo=gnome&logoColor=white)](https://apps.gnome.org/Nautilus/)
[![Platform: Linux](https://img.shields.io/badge/Platform-Linux-33c748?logo=linux&logoColor=white)](#supported-distributions)

[Features](#features) ·
[Preview](#preview) ·
[Installation](#installation) ·
[Distributions](#supported-distributions) ·
[Compatibility](#nautilus-compatibility) ·
[Usage](#usage) ·
[Updating](#updating) ·
[Uninstallation](#uninstallation) ·
[Troubleshooting](#troubleshooting) ·
[Development](#development-and-testing) ·
[Roadmap](#roadmap) ·
[Contributing](#contributing) ·
[License](#license)

[Español](README.es.md)

</div>

---

## Features

- <kbd>Backspace</kbd> opens the parent folder, using Nautilus' own `slot.up` action (the same as <kbd>Alt</kbd>+<kbd>Up</kbd>). It goes up one level; it does not go back in history.
- Designed for the icon view, the list view and the tree view, including expanded folders, in every window and tab.
- Text editing keeps working: <kbd>Backspace</kbd> still deletes characters in the search bar, the location bar, rename and new-folder fields, and any other text field, even when it is empty.
- Key combinations are left alone: <kbd>Ctrl</kbd>+<kbd>Backspace</kbd>, <kbd>Shift</kbd>+<kbd>Backspace</kbd> and <kbd>Alt</kbd>+<kbd>Backspace</kbd> behave as before.
- Per-window key handling with GTK 4 events, developed for Wayland. No global key remapping and no changes to system files.
- Lightweight: one Python file, no dependencies beyond nautilus-python and PyGObject.
- Installer that detects your system, picks the right script, checks dependencies, backs up previous versions and never overwrites other extensions.

> [!NOTE]
> File open and save dialogs of other applications (GTK file chooser, XDG Desktop Portal) are **not supported**. They are under investigation.

## Preview

Real screenshots from the validated Fedora 45 environment will be added soon.

## Installation

There are two ways to install. The installer is optional: it automates the [manual installation](#manual-installation-advanced) steps and adds checks. Both give the same result, a single `BackspaceBack.py` in your Nautilus extension folder.

### Automatic installation (recommended)

Clone the repository, or download it from GitHub as a ZIP file and extract it. Then run the installer as your normal user:

```bash
git clone https://github.com/jesusferm/Nautilus-BackSpace.git
cd Nautilus-BackSpace
./install.sh
```

Try it first without changing anything:

```bash
./install.sh --dry-run
```

The installer:

1. Detects the distribution from `/etc/os-release`, the Nautilus version, and GNOME Shell when available.
2. Checks Python 3, PyGObject, the GTK 4 and Gdk 4 introspection data, the Nautilus API and nautilus-python.
3. Selects the script that matches your Nautilus version, including the legacy ones. Legacy and untested combinations show a warning and ask for confirmation.
4. Lists any missing packages with the exact command, and installs them with `sudo` only if you agree. It checks the dependencies again afterwards.
5. Installs the extension for your user only, without `sudo`, as `~/.local/share/nautilus-python/extensions/BackspaceBack.py` (it follows `XDG_DATA_HOME`).
6. Asks before restarting Nautilus. Restarting closes all Files windows.

Safety rules:

- **Do not run it with `sudo`.** It refuses to run as root.
- **It never enables repositories** (EPEL, RPM Fusion, universe and so on). If a package is only available from a repository that is not enabled, it tells you and stops.
- **Third-party files are protected.** A file is replaced or removed only if it belongs to this project. It must carry the project marker line or match a published version of one of the scripts. Any other `BackspaceBack.py` is left untouched and the installer stops.
- **Duplicate detection.** Other copies of this extension in your extension folder would make <kbd>Backspace</kbd> go up twice. The installer offers to move them to the backup folder. System-wide copies and other Backspace extensions are reported, never modified.
- **Backups.** Before a previous version is replaced, it is copied to `~/.local/share/nautilus-backspace/backups/<date>-<time>-<pid>/`. This is outside the extension folder, so Nautilus never loads a backup.
- **Idempotent.** Running it again when the same version is installed changes nothing.

| Option | Description |
|---|---|
| `-n`, `--dry-run` | Show every step and command. Changes no files and installs no packages. |
| `-h`, `--help` | Show the help. |
| `NO_COLOR=1` | Environment variable. Disables colored output. |

Exit status: `0` success or already up to date, `1` error, `2` usage error (also when run as root), `3` unsupported system or unavailable dependencies, `4` cancelled.

### Manual installation (advanced)

1. Install the dependencies for your distribution (see [Supported distributions](#supported-distributions)).
2. Pick the script for your Nautilus version from [Nautilus compatibility](#nautilus-compatibility). Check the version with `nautilus --version`.
3. Copy it to your extension folder as `BackspaceBack.py`. Keep only one copy of this extension in that folder:

   ```bash
   mkdir -p ~/.local/share/nautilus-python/extensions
   cp BackSpaceGnome50.py ~/.local/share/nautilus-python/extensions/BackspaceBack.py
   ```

4. Restart Nautilus: `nautilus -q`, then open Files again.

## Supported distributions

| Status | Meaning |
|---|---|
| **Tested** | Validated in this exact environment (see [Validated environments](#validated-environments)). |
| **Available, not tested** | Dependencies verified in the official repositories. Functional tests pending. |
| **Legacy** | Uses an older script that has not been revalidated. |
| **Unsupported** | The required packages or Nautilus version are not available. |
| **Under investigation** | Not verified yet. |

Package data was verified in official container images in December 2026. Those checks confirm package names and versions, not the behavior of Nautilus.

| Distribution | Nautilus | nautilus-python | Dependencies | Status |
|---|---|---|---|---|
| Fedora 45 | 51.1, 51.2 | 4.1.0 | `nautilus-python` | **Tested** ¹ |
| Fedora 45 | later updates | 4.1.0 | `nautilus-python` | Available, not tested ¹ |
| Fedora 44 | 50 | 4.1.0 | `nautilus-python` | Available, not tested |
| Fedora 43 | 49 | 4.1.0 (updates) | `nautilus-python` | Legacy |
| RHEL, Rocky Linux, AlmaLinux, CentOS Stream 10 | 47 | 4.0.1 (EPEL) | EPEL, then `nautilus-python` | Legacy ² |
| RHEL, Rocky Linux, AlmaLinux, CentOS Stream 9 | 40 (GTK 3) | 1.2.3 (EPEL) | — | Unsupported |
| Debian 14 "forky" / unstable | 51 | 4.1.0 | `python3-nautilus` `gir1.2-gtk-4.0` | Available, not tested |
| Debian 13 "trixie" | 48 | 4.0.1 | `python3-nautilus` `gir1.2-gtk-4.0` | Legacy |
| Ubuntu 26.04 LTS | 50 | 4.1.0 (universe) | `python3-nautilus` `gir1.2-gtk-4.0` | Available, not tested |
| Ubuntu 25.10 | 49 | 4.0.1 | — | Unsupported ³ |
| Ubuntu 24.04 LTS | 46 | 4.0 (universe) | `python3-nautilus` `gir1.2-gtk-4.0` | Legacy |
| Linux Mint 22 | 46 (Ubuntu 24.04 packages) | 4.0 | `python3-nautilus` | Under investigation ⁴ |
| Arch Linux, Manjaro | 51 | 4.2.0 | `nautilus-python` | Available, not tested |
| EndeavourOS | Arch repositories | — | `nautilus-python` | Under investigation |
| openSUSE Tumbleweed | 51 | 4.2.0 | `python313-nautilus` ⁵ | Available, not tested |
| openSUSE Leap 16.0 | 48 | 4.0.1 | `python313-nautilus` | Legacy |
| openSUSE Leap 15.6 | 45 | 4.0 | `python3-nautilus` | Legacy |

1. `BackSpaceGnome50.py` was validated on Fedora 45 with Nautilus 51.1 and 51.2 (see [Validated environments](#validated-environments)). The installer matches the exact Nautilus version. Any later Fedora 45 update uses the same script and API, but it is reported as "Available, not tested" until it is validated.
2. Only the CentOS Stream 10, Rocky Linux 10 and AlmaLinux 10 images were checked. RHEL 10 is assumed to match. Enable EPEL yourself; the installer does not.
3. Nautilus 49 needs nautilus-python 4.1.0 or newer. The installer stops on this combination.
4. Linux Mint uses Nemo by default. The container image used for the check reports itself as Ubuntu, so Mint detection has not been verified.
5. openSUSE names the package after the Python version (`python313-nautilus`, `python314-nautilus`). The installer picks the one that matches `python3`.

### Validated environments

`BackSpaceGnome50.py` (SHA-256 `93d2b4dd6c0380ad36a56d6fa4952c387382217893afeb261cacaa99fd8e3366`) was validated on December 25, 2026, in a VirtualBox virtual machine, in two rounds:

| Component | Nautilus 51.1 (full validation) | Nautilus 51.2 (follow-up validation) |
|---|---|---|
| Distribution | Fedora Linux 45 Workstation | Fedora Linux 45 Workstation |
| Session | Wayland | Wayland |
| GNOME Shell | 51.1 | 51.2 |
| Nautilus | 51.1 (API 4.1) | 51.2-3.fc45 (API 4.1) |
| nautilus-python | 4.1.0 | 4.1.0-12.fc45 |
| Python | 3.15.2 | 3.15.3 |
| PyGObject | 3.58.1 | 3.58.1 |
| GTK | 4.24.1 | 4.24.2 |

Results with Nautilus 51.2:

- Automated tests: 17/17 for the extension and 66/66 for the installer and uninstaller.
- The installer reports the environment as Tested and recognises the installed extension without changing it.
- Manual use of <kbd>Backspace</kbd> works correctly.
- Uninstall and reinstall succeed, and the backup is created.
- The installed file is identical to `BackSpaceGnome50.py` (same SHA-256).
- No errors from the extension in the logs that were checked.

The individual manual checks listed below were run with Nautilus 51.1 only.

Results with Nautilus 51.1:

- Automated tests: 17/17 for the extension and 63/63 for the installer and uninstaller (an earlier version of the test suite).
- Manual functional tests: 20/20.
- <kbd>Backspace</kbd> opens the parent folder in the icon, list and tree views, and in several windows and tabs.
- Text is still deleted normally in the search, location, rename and new-folder fields. Key combinations with modifiers are unchanged.
- No errors from the extension in the logs that were checked.
- Installer: clean install, dependency checks, dry run without file changes, idempotent re-runs, and update from `BackSpaceGnome49.py` with a backup verified by SHA-256.
- Duplicates are removed safely. Third-party extensions are left intact, verified by SHA-256.
- Uninstaller: keeps backups, Nautilus returns to its native behavior afterwards, and `--remove-backups` and repeated runs work as documented. Reinstalling restores <kbd>Backspace</kbd>.

Manual dependency commands:

```bash
sudo dnf install nautilus-python                      # Fedora, and EL 10 with EPEL enabled
sudo apt install python3-nautilus gir1.2-gtk-4.0      # Debian, Ubuntu, Linux Mint
sudo pacman -S --needed nautilus-python               # Arch Linux, Manjaro, EndeavourOS
sudo zypper install python313-nautilus                # openSUSE Tumbleweed and Leap 16.0
sudo zypper install python3-nautilus                  # openSUSE Leap 15.6
```

## Nautilus compatibility

| Nautilus | GNOME | Nautilus API | nautilus-python | Script | Status |
|---|---|---|---|---|---|
| 51.1, 51.2 (Fedora 45) | 51 | 4.1 | 4.1.0 or newer | `BackSpaceGnome50.py` | Tested |
| 50 – 51, other versions and distributions | 50 – 51 | 4.1 | 4.1.0 or newer | `BackSpaceGnome50.py` | Available, not tested |
| 49 | 49 | 4.1 | 4.1.0 or newer | `BackSpaceGnome49.py` | Legacy |
| 47 – 48 | 47 – 48 | 4.0 | 4.0 or newer | `BackSpaceGnome47.py` | Legacy |
| 43 – 46 | 43 – 46 | 4.0 | 4.0 or newer | `BackSpaceGnome31-46.py` | Legacy |
| 42 and older | 42 and older | 3.0 (GTK 3) | — | — | Unsupported |
| 52 and newer | — | — | — | `BackSpaceGnome50.py` if API 4.1 is present | Under investigation |

- `BackSpaceGnome50.py` handles <kbd>Backspace</kbd> with a key controller on each Files window and calls `slot.up`.
- The legacy scripts are kept unchanged for historical compatibility. When they were published, the author reported them working on Fedora with GNOME 41–49. They have not been revalidated.
- `BackSpaceGnome31-46.py` keeps its historical name, but it needs the Nautilus 4.0 API, so it only works with Nautilus 43–46.
- For Nautilus newer than 51 the installer warns that the version has not been tested and asks before continuing.

## Usage

Open Files and press <kbd>Backspace</kbd> to go to the parent folder.

- Press <kbd>Alt</kbd>+<kbd>Left</kbd> to go back in history. That shortcut is unchanged.
- At the root folder (`/`), <kbd>Backspace</kbd> does nothing.
- While a text field has the focus (search, location bar, rename, new folder), <kbd>Backspace</kbd> deletes text as usual.

## Updating

```bash
cd Nautilus-BackSpace
git pull
./install.sh
```

If you downloaded a ZIP file, download and extract the new one, then run `./install.sh` from it. The previous version is backed up first. If it is already up to date, nothing changes.

Manual installations are updated the same way they were installed: copy the new script over `BackspaceBack.py` and restart Nautilus.

## Uninstallation

```bash
./uninstall.sh --dry-run    # preview
./uninstall.sh
```

The uninstaller removes only files that belong to this project from `~/.local/share/nautilus-python/extensions`: the current script, legacy copies and locally modified copies that still carry the project marker. It keeps a backup copy, then asks before restarting Nautilus. Packages, system files and other extensions are never touched.

| Option | Description |
|---|---|
| `-n`, `--dry-run` | Show what would be removed. Changes nothing. |
| `--remove-backups` | Also delete the backup folder. Only a folder created by the installer is deleted. |
| `-h`, `--help` | Show the help. |
| `NO_COLOR=1` | Environment variable. Disables colored output. |

## Troubleshooting

| Problem | What to check |
|---|---|
| Nothing happens | Restart Nautilus with `nautilus -q`. Check that nautilus-python is installed and that `~/.local/share/nautilus-python/extensions/BackspaceBack.py` exists. Run `./install.sh --dry-run` to see what is detected. |
| <kbd>Backspace</kbd> goes up two folders | Two Backspace extensions are loaded. Run `./install.sh`: it lists duplicates in your folder and system-wide copies. |
| Error messages | Start Nautilus from a terminal (`nautilus -q; nautilus`) and look for lines starting with `[BackspaceBack]`. |
| Installer: "does not belong to Nautilus BackSpace" | Another extension uses the file name `BackspaceBack.py`. Rename or remove it yourself, then run the installer again. |
| Installer: packages not available | On RHEL and its rebuilds, enable EPEL. On Ubuntu, enable the universe component. Then run the installer again. |
| Installer stops on Ubuntu 25.10 | Nautilus 49 needs nautilus-python 4.1.0, which is not in that release. |
| Open and save dialogs of other apps | Not supported yet. |

## Development and testing

```bash
bash tests/run_tests.sh
```

The test suite never installs anything and never touches the active Nautilus installation:

- `tests/test_backspace.py` loads `BackSpaceGnome50.py` with hidden GTK windows and a simulated `slot.up` action. It needs PyGObject, GTK 4 and a display; without a display the widget tests are reported as skipped.
- `tests/test_installers.py` runs `install.sh` and `uninstall.sh` in temporary folders with an isolated `PATH`. `sudo`, the package managers and Nautilus are simulated.
- `tests/run_tests.sh` also runs `bash -n`, and ShellCheck if it is installed. Its exit status is non-zero when any check fails, also when piped.

Functional tests (key presses in Nautilus, installation, update, removal and restart) are done in a Fedora 45 virtual machine, not on a development machine. When a new environment passes them, add it to `VALIDATED_SYSTEMS` in `install.sh` and to [Validated environments](#validated-environments).

## Roadmap

- [x] Script for Nautilus 50 and newer (`BackSpaceGnome50.py`).
- [x] Installer and uninstaller with automated tests.
- [x] Validation on Fedora 45 with Nautilus 51.1 and 51.2 (VM).
- [ ] Real screenshots.
- [ ] Functional tests on other distributions.
- [ ] Investigate the GTK file chooser and XDG Desktop Portal dialogs.

## Contributing

Contributions are welcome. Read [CONTRIBUTING.md](CONTRIBUTING.md) before opening a pull request. Changes are listed in [CHANGELOG.md](CHANGELOG.md).

## License

Released under the [MIT License](LICENSE).
Copyright (c) 2023 Fernando Merino.

### Credits

- Created and maintained by **Linuxitos** (Fernando Merino), <contact@linuxitos.com>.
- Related projects that solve the same problem, for reference only (no code copied):
  [riclc/nautilus_backspace](https://github.com/riclc/nautilus_backspace),
  [EstebanForge/nautilus-backspace-nav](https://github.com/EstebanForge/nautilus-backspace-nav) (MIT),
  [gleb-kun/nautilus-backspace](https://github.com/gleb-kun/nautilus-backspace) (0BSD).
- Built on [Nautilus](https://gitlab.gnome.org/GNOME/nautilus), [nautilus-python](https://gitlab.gnome.org/GNOME/nautilus-python) and [GTK](https://www.gtk.org/).
