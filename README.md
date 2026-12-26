<div align="center">

<img src="assets/logo.svg" width="128" height="128" alt="Nautilus BackSpace logo">

# Nautilus BackSpace

**Press <kbd>Backspace</kbd> to go to the parent folder in GNOME Files (Nautilus) and in its Open and Save dialogs.**

A small Nautilus Python extension by Linuxitos. No global shortcuts, no system files changed.

[![GitHub stars](https://img.shields.io/github/stars/jesusferm/Nautilus-BackSpace?style=flat&logo=github&color=33c748)](https://github.com/jesusferm/Nautilus-BackSpace/stargazers)
[![GitHub forks](https://img.shields.io/github/forks/jesusferm/Nautilus-BackSpace?style=flat&logo=github&color=33c748)](https://github.com/jesusferm/Nautilus-BackSpace/network/members)
[![License: MIT](https://img.shields.io/badge/License-MIT-33c748)](LICENSE)
[![Python 3](https://img.shields.io/badge/Python-3-33c748?logo=python&logoColor=white)](https://gitlab.gnome.org/GNOME/nautilus-python)
[![GTK 4](https://img.shields.io/badge/GTK-4-33c748?logo=gtk&logoColor=white)](https://www.gtk.org/)
[![GNOME Files](https://img.shields.io/badge/GNOME-Files%20%28Nautilus%29-33c748?logo=gnome&logoColor=white)](https://apps.gnome.org/Nautilus/)
[![Platform: Linux](https://img.shields.io/badge/Platform-Linux-33c748?logo=linux&logoColor=white)](#compatibility)

[Features](#features) ·
[Installation](#installation) ·
[Compatibility](#compatibility) ·
[Uninstallation](#uninstallation) ·
[Troubleshooting](#troubleshooting) ·
[Contributing](#contributing) ·
[License](#license)

[Español](README.es.md)

</div>

---

## Features

- <kbd>Backspace</kbd> opens the parent folder in Nautilus, in every view, window and tab.
- It also works in the **Open and Save dialogs** that GNOME shows through Nautilus. Tested with **Firefox** and **Yandex Browser**. Chromium and Google Chrome use the same dialogs and are expected to work, but have not been tested directly.
- Text fields keep working: <kbd>Backspace</kbd> still deletes text in the search bar, the location bar and file name fields.
- Other shortcuts are unchanged, such as <kbd>Ctrl</kbd>+<kbd>Backspace</kbd> and <kbd>Alt</kbd>+<kbd>Left</kbd> (back in history).

> [!NOTE]
> Only the Open and Save dialogs provided by Nautilus are covered. Applications that draw their own GTK or Qt file dialog keep their own behavior.

## Installation

> [!TIP]
> **On Ubuntu, try <kbd>Backspace</kbd> first.** Ubuntu's Nautilus already opens the parent folder with <kbd>Backspace</kbd>, so Ubuntu, and derivatives that keep Ubuntu's Nautilus, usually do not need this extension.

### Automatic (recommended)

```bash
git clone https://github.com/jesusferm/Nautilus-BackSpace.git
cd Nautilus-BackSpace
./install.sh
```

Run `./install.sh --dry-run` first to see what it would do without changing anything.

The installer detects your system, installs missing packages after asking, picks the right script for your Nautilus version, backs up previous versions and never touches other extensions. It asks before restarting Nautilus. Run it as your normal user, not with `sudo`.

To update, run `git pull` and `./install.sh` again.

### Manual

1. Install nautilus-python:

   ```bash
   sudo dnf install nautilus-python                    # Fedora
   sudo pacman -S --needed nautilus-python             # Arch Linux, EndeavourOS, Manjaro
   sudo zypper install python313-nautilus              # openSUSE (match your python3 version)
   sudo apt install python3-nautilus gir1.2-gtk-4.0    # Debian
   ```

2. Copy the extension and restart Nautilus:

   ```bash
   mkdir -p ~/.local/share/nautilus-python/extensions
   cp BackSpaceGnome50.py ~/.local/share/nautilus-python/extensions/BackspaceBack.py
   nautilus -q
   ```

`BackSpaceGnome50.py` is for Nautilus 50 and newer. For older versions, see [docs/technical.md](docs/technical.md#nautilus-versions-and-scripts).

## Compatibility

Nautilus BackSpace needs Nautilus 43 or newer and nautilus-python. Support for the Open and Save dialogs needs Nautilus 50 or newer.

| Family | Distributions | Notes |
|---|---|---|
| Fedora / Red Hat | Fedora, RHEL, Rocky Linux, AlmaLinux, CentOS Stream | RHEL-based systems need EPEL. |
| Arch | Arch Linux, EndeavourOS, Manjaro | |
| SUSE | openSUSE Tumbleweed, Leap | Leap ships an older Nautilus. |
| Debian / Ubuntu | Debian, Ubuntu | Ubuntu usually does not need the extension. |

**Tested on:** Fedora 45, openSUSE Tumbleweed and EndeavourOS, with Nautilus 51. Open and Save dialogs tested on Fedora 45.

## Uninstallation

```bash
./uninstall.sh
```

It removes only this extension's files and keeps a backup copy. Use `--dry-run` to preview, or `--remove-backups` to also delete the backups.

To uninstall manually, delete `~/.local/share/nautilus-python/extensions/BackspaceBack.py` and run `nautilus -q`.

## Troubleshooting

| Problem | What to check |
|---|---|
| <kbd>Backspace</kbd> does nothing | Restart Nautilus with `nautilus -q`. Run `./install.sh --dry-run` to check the dependencies. |
| It goes up two folders | Another Backspace extension is installed. `./install.sh` lists them. |
| It does not work in a file dialog | The application may draw its own dialog. In Firefox, set `widget.use-xdg-desktop-portal.file-picker` to `1` in `about:config`. |

More details: [docs/technical.md](docs/technical.md).

## Contributing

Contributions are welcome. See [CONTRIBUTING.md](CONTRIBUTING.md) and [CHANGELOG.md](CHANGELOG.md).

## License

Released under the [MIT License](LICENSE). Copyright (c) 2023 Fernando Merino.

Created and maintained by **Linuxitos** (Fernando Merino), <contact@linuxitos.com>.
