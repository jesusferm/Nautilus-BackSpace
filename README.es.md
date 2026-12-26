<div align="center">

<img src="assets/logo.svg" width="128" height="128" alt="Logotipo de Nautilus BackSpace">

# Nautilus BackSpace

**Pulsa <kbd>Retroceso</kbd> para ir a la carpeta superior en GNOME Archivos (Nautilus) y en sus diálogos de abrir y guardar.**

Una pequeña extensión de Nautilus en Python, creada por Linuxitos. Sin atajos globales y sin cambios en archivos del sistema.

[![GitHub stars](https://img.shields.io/github/stars/jesusferm/Nautilus-BackSpace?style=flat&logo=github&color=33c748)](https://github.com/jesusferm/Nautilus-BackSpace/stargazers)
[![GitHub forks](https://img.shields.io/github/forks/jesusferm/Nautilus-BackSpace?style=flat&logo=github&color=33c748)](https://github.com/jesusferm/Nautilus-BackSpace/network/members)
[![Licencia: MIT](https://img.shields.io/badge/License-MIT-33c748)](LICENSE)
[![Python 3](https://img.shields.io/badge/Python-3-33c748?logo=python&logoColor=white)](https://gitlab.gnome.org/GNOME/nautilus-python)
[![GTK 4](https://img.shields.io/badge/GTK-4-33c748?logo=gtk&logoColor=white)](https://www.gtk.org/)
[![GNOME Archivos](https://img.shields.io/badge/GNOME-Files%20%28Nautilus%29-33c748?logo=gnome&logoColor=white)](https://apps.gnome.org/Nautilus/)
[![Plataforma: Linux](https://img.shields.io/badge/Platform-Linux-33c748?logo=linux&logoColor=white)](#compatibilidad)

[Características](#características) ·
[Instalación](#instalación) ·
[Compatibilidad](#compatibilidad) ·
[Desinstalación](#desinstalación) ·
[Solución de problemas](#solución-de-problemas) ·
[Contribuir](#contribuir) ·
[Licencia](#licencia)

[English](README.md)

</div>

---

## Características

- <kbd>Retroceso</kbd> abre la carpeta superior en Nautilus, en todas las vistas, ventanas y pestañas.
- También funciona en los **diálogos de abrir y guardar** que GNOME muestra a través de Nautilus. Probado con **Firefox** y **Yandex Browser**. Chromium y Google Chrome usan los mismos diálogos y deberían funcionar, pero no se han probado directamente.
- Los campos de texto siguen funcionando: <kbd>Retroceso</kbd> sigue borrando texto en la búsqueda, la barra de dirección y los campos de nombre de archivo.
- Los demás atajos no cambian, como <kbd>Ctrl</kbd>+<kbd>Retroceso</kbd> y <kbd>Alt</kbd>+<kbd>Izquierda</kbd> (atrás en el historial).

> [!NOTE]
> Solo se cubren los diálogos de abrir y guardar que proporciona Nautilus. Las aplicaciones que dibujan su propio diálogo GTK o Qt mantienen su comportamiento.

## Instalación

> [!TIP]
> **En Ubuntu, prueba <kbd>Retroceso</kbd> antes de instalar.** El Nautilus de Ubuntu ya abre la carpeta superior con <kbd>Retroceso</kbd>, así que Ubuntu, y los derivados que conservan el Nautilus de Ubuntu, normalmente no necesitan esta extensión.

### Automática (recomendada)

```bash
git clone https://github.com/jesusferm/Nautilus-BackSpace.git
cd Nautilus-BackSpace
./install.sh
```

Ejecuta primero `./install.sh --dry-run` para ver lo que haría sin cambiar nada.

El instalador detecta tu sistema, instala los paquetes que faltan después de preguntar, elige el script adecuado para tu versión de Nautilus, respalda las versiones anteriores y nunca toca otras extensiones. Pregunta antes de reiniciar Nautilus. Ejecútalo con tu usuario normal, no con `sudo`.

Para actualizar, ejecuta `git pull` y de nuevo `./install.sh`.

### Manual

1. Instala nautilus-python:

   ```bash
   sudo dnf install nautilus-python                    # Fedora
   sudo pacman -S --needed nautilus-python             # Arch Linux, EndeavourOS, Manjaro
   sudo zypper install python313-nautilus              # openSUSE (según tu versión de python3)
   sudo apt install python3-nautilus gir1.2-gtk-4.0    # Debian
   ```

2. Copia la extensión y reinicia Nautilus:

   ```bash
   mkdir -p ~/.local/share/nautilus-python/extensions
   cp BackSpaceGnome50.py ~/.local/share/nautilus-python/extensions/BackspaceBack.py
   nautilus -q
   ```

`BackSpaceGnome50.py` es para Nautilus 50 y posteriores. Para versiones anteriores, consulta [docs/technical.md](docs/technical.md#nautilus-versions-and-scripts).

## Compatibilidad

Nautilus BackSpace necesita Nautilus 43 o posterior y nautilus-python. El soporte de los diálogos de abrir y guardar necesita Nautilus 50 o posterior.

| Familia | Distribuciones | Notas |
|---|---|---|
| Fedora / Red Hat | Fedora, RHEL, Rocky Linux, AlmaLinux, CentOS Stream | Los sistemas basados en RHEL necesitan EPEL. |
| Arch | Arch Linux, EndeavourOS, Manjaro | |
| SUSE | openSUSE Tumbleweed, Leap | Leap trae un Nautilus más antiguo. |
| Debian / Ubuntu | Debian, Ubuntu | Ubuntu normalmente no necesita la extensión. |

**Probado en:** Fedora 45, openSUSE Tumbleweed y EndeavourOS, con Nautilus 51. Diálogos de abrir y guardar probados en Fedora 45.

## Desinstalación

```bash
./uninstall.sh
```

Elimina solo los archivos de esta extensión y guarda una copia de respaldo. Usa `--dry-run` para ver lo que haría, o `--remove-backups` para borrar también los respaldos.

Para desinstalar a mano, borra `~/.local/share/nautilus-python/extensions/BackspaceBack.py` y ejecuta `nautilus -q`.

## Solución de problemas

| Problema | Qué revisar |
|---|---|
| <kbd>Retroceso</kbd> no hace nada | Reinicia Nautilus con `nautilus -q`. Ejecuta `./install.sh --dry-run` para comprobar las dependencias. |
| Sube dos carpetas | Hay otra extensión de Retroceso instalada. `./install.sh` la muestra. |
| No funciona en un diálogo de archivos | La aplicación puede dibujar su propio diálogo. En Firefox, pon `widget.use-xdg-desktop-portal.file-picker` en `1` en `about:config`. |

Más detalles (en inglés): [docs/technical.md](docs/technical.md).

## Contribuir

Las contribuciones son bienvenidas. Consulta [CONTRIBUTING.md](CONTRIBUTING.md) y [CHANGELOG.md](CHANGELOG.md).

## Licencia

Publicado bajo la [licencia MIT](LICENSE). Copyright (c) 2023 Fernando Merino.

Creado y mantenido por **Linuxitos** (Fernando Merino), <contact@linuxitos.com>.
