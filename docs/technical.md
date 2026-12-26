# Nautilus BackSpace: technical notes

Details that are not needed to install the extension. For installation, see the
[README](../README.md).

## How it works

`BackSpaceGnome50.py` is a nautilus-python extension. When Nautilus starts, it
attaches a `Gtk.EventControllerKey` (bubble phase) to every supported window,
including windows created later (`window-added`). On a plain
<kbd>Backspace</kbd> it calls the window's `slot.up` action, the same action as
<kbd>Alt</kbd>+<kbd>Up</kbd>.

- **Supported windows:** regular Nautilus windows (`Gtk.ApplicationWindow`) and
  the Open and Save dialogs that Nautilus shows for the file chooser portal
  (`NautilusFileChooser`, an `AdwWindow`).
- **Text fields:** if the focused widget, or one of its ancestors, is a
  `Gtk.Editable` or a `Gtk.TextView`, the key is left alone.
- **Modifiers:** <kbd>Backspace</kbd> with <kbd>Ctrl</kbd>, <kbd>Shift</kbd>,
  <kbd>Alt</kbd> or <kbd>Super</kbd> is left alone.
- **No action:** if a window has no `slot.up` action, the key keeps propagating.
- **Duplicates:** each window gets at most one controller.

## Open and Save dialogs

Since GNOME 47, xdg-desktop-portal-gnome delegates the FileChooser portal to
Nautilus. Applications that ask the portal for a file dialog get a
`NautilusFileChooser` window, which is handled like any Nautilus window.

| Application | Dialog | Covered |
|---|---|---|
| Firefox (default `widget.use-xdg-desktop-portal.file-picker = 2`) | Portal → Nautilus | Yes, tested |
| Yandex Browser | Portal → Nautilus | Yes, tested |
| Chromium, Google Chrome | Portal → Nautilus | Expected, not tested directly |
| GTK 4 apps using `GtkFileDialog` or `GtkFileChooserNative`, Flatpak apps | Portal → Nautilus | Expected |
| GTK 3 apps, unless under Flatpak or with `GTK_USE_PORTAL=1` | Drawn by the app (GTK 3) | No |
| GTK 4 apps using `GtkFileChooserDialog` directly | Drawn by the app (GTK 4) | No |
| Qt apps with their own `QFileDialog` | Drawn by the app (Qt) | No; Qt already maps <kbd>Backspace</kbd> to the parent folder |

To check which dialog an application uses, watch the portal calls:

```bash
dbus-monitor --session "interface='org.freedesktop.impl.portal.FileChooser'"
```

An `OpenFile` or `SaveFile` call means the dialog is provided by Nautilus.

## Nautilus versions and scripts

| Nautilus | Nautilus API | nautilus-python | Script | Open and Save dialogs |
|---|---|---|---|---|
| 50 and newer | 4.1 | 4.1.0 or newer | `BackSpaceGnome50.py` | Yes |
| 49 | 4.1 | 4.1.0 or newer | `BackSpaceGnome49.py` (legacy) | No |
| 47 – 48 | 4.0 | 4.0 or newer | `BackSpaceGnome47.py` (legacy) | No |
| 43 – 46 | 4.0 | 4.0 or newer | `BackSpaceGnome31-46.py` (legacy) | No |
| 42 and older | GTK 3 | — | Not supported | — |

The legacy scripts are kept unchanged for historical compatibility and have not
been revalidated. `BackSpaceGnome31-46.py` keeps its historical name, but it
needs the Nautilus 4.0 API, so it only works with Nautilus 43–46.

## Installer

`install.sh` installs the extension for the current user as
`~/.local/share/nautilus-python/extensions/BackspaceBack.py` (it follows
`XDG_DATA_HOME`).

1. Reads the distribution from `/etc/os-release`, and the Nautilus version from
   the package database (or `nautilus --version` on unknown distributions).
2. Checks Python 3, PyGObject, GTK 4 and Gdk 4 introspection, the Nautilus API
   and nautilus-python.
3. Selects the script for the Nautilus version and shows its status:
   - **Tested:** the system is listed in `VALIDATED_SYSTEMS`.
   - **Compatible:** supported Nautilus and API, not tested directly. Shown as
     information.
   - **Legacy:** an older script. Shows a warning and asks for confirmation.
   - **Not tested:** Nautilus newer than the tested versions. Shows a warning.
4. Detects Ubuntu's patched Nautilus (native <kbd>Backspace</kbd>), explains
   that the extension is usually not needed, and asks before continuing.
5. Lists missing packages with the exact command and installs them with `sudo`
   only after confirmation. It never enables repositories (EPEL, universe and
   so on). Dependencies are checked again afterwards.
6. Installs the file, backing up any previous version of this project to
   `~/.local/share/nautilus-backspace/backups/`, outside the extension folder.
7. Asks before restarting Nautilus.

Safety rules:

- It refuses to run as root.
- A file is replaced or removed only if it belongs to this project: it carries
  the `# nautilus-backspace-script:` marker or matches a published version
  (`KNOWN_HASHES`). Any other `BackspaceBack.py` is left untouched.
- Other copies of this extension in the user folder are moved to the backup
  folder after confirmation. System-wide copies and other Backspace extensions
  are reported, never modified.
- Running it again when the same version is installed changes nothing.

| `install.sh` option | Description |
|---|---|
| `-n`, `--dry-run` | Show every step and command. Changes no files and installs no packages. |
| `-h`, `--help` | Show the help. |

| `uninstall.sh` option | Description |
|---|---|
| `-n`, `--dry-run` | Show what would be removed. Changes nothing. |
| `--remove-backups` | Also delete the backup folder created by the installer. |
| `-h`, `--help` | Show the help. |

Both scripts honor `NO_COLOR=1`. Exit status: `0` success or nothing to do,
`1` error, `2` usage error (also when run as root), `3` unsupported system or
unavailable dependencies (installer), `4` cancelled.

### `VALIDATED_SYSTEMS`

Entries have the form `<os-release ID> <VERSION_ID or *> <Nautilus version>`.
The ID must match exactly. `*` accepts any `VERSION_ID`, for rolling releases.
The Nautilus version also matches its updates: `51` matches 51.x and `51.1`
matches 51.1.x.

## Distributions

| Family | Packages | Details |
|---|---|---|
| Fedora / Red Hat | `nautilus-python` | RHEL, Rocky Linux, AlmaLinux and CentOS Stream 10 need EPEL and use `BackSpaceGnome47.py` (Nautilus 47). Version 9 ships a GTK 3 Nautilus and is not supported. |
| Arch | `nautilus-python` | Arch Linux, EndeavourOS and Manjaro share the same packages. |
| SUSE | `python3XX-nautilus` for your `python3`, `typelib-1_0-Nautilus-4_1` | openSUSE Leap ships an older Nautilus and uses a legacy script. |
| Debian / Ubuntu | `python3-nautilus`, `gir1.2-gtk-4.0` | Debian 13 ships Nautilus 48 (legacy script). Ubuntu 25.10 pairs Nautilus 49 with nautilus-python 4.0.1, which is too old, so the installer stops. |

### Ubuntu

Ubuntu's Nautilus package carries `ubuntu_backspace_behaviour.patch`, which adds
<kbd>Backspace</kbd> as a shortcut for `slot.up` in the window slot. Because the
portal dialogs reuse the window slot, it also works there. Debian does not carry
this patch. Linux Mint uses Nemo by default, so this does not apply to it.

If the extension is installed on Ubuntu anyway, GTK's event order should let the
native shortcut handle the key first, so <kbd>Backspace</kbd> would still go up
one folder. This has not been tested on Ubuntu.

## Tested environments

| Distribution | Nautilus | nautilus-python | Package manager | Scope |
|---|---|---|---|---|
| Fedora 45 (VM) | 51.1, 51.2 | 4.1.0 | `dnf` | Nautilus windows and installer (51.1, 51.2); Open and Save dialogs with Firefox and Yandex (51.2) |
| Fedora 45 (physical machine) | 51.2 | 4.1.0 | `dnf` | Open and Save dialogs (Firefox, Yandex) |
| openSUSE Tumbleweed (VM) | 51.2 | 4.2.0 | `zypper` | Installer and Nautilus windows |
| EndeavourOS (VM) | 51.2 | 4.2.0 | `pacman` | Installer and Nautilus windows |

## Related projects

Other projects that restore <kbd>Backspace</kbd> in Nautilus, listed for
reference (no code copied):
[riclc/nautilus_backspace](https://github.com/riclc/nautilus_backspace),
[EstebanForge/nautilus-backspace-nav](https://github.com/EstebanForge/nautilus-backspace-nav) (MIT),
[gleb-kun/nautilus-backspace](https://github.com/gleb-kun/nautilus-backspace) (0BSD).
