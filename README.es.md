<div align="center">

<img src="assets/logo.svg" width="128" height="128" alt="Logotipo de Nautilus BackSpace">

# Nautilus BackSpace

**Pulsa <kbd>Retroceso</kbd> para ir a la carpeta superior en GNOME Archivos (Nautilus).**

Una pequeña extensión de Nautilus en Python, creada por Linuxitos. Sin atajos globales y sin cambios en archivos del sistema.

[![GitHub stars](https://img.shields.io/github/stars/jesusferm/Nautilus-BackSpace?style=flat&logo=github&color=33c748)](https://github.com/jesusferm/Nautilus-BackSpace/stargazers)
[![GitHub forks](https://img.shields.io/github/forks/jesusferm/Nautilus-BackSpace?style=flat&logo=github&color=33c748)](https://github.com/jesusferm/Nautilus-BackSpace/network/members)
[![Licencia: MIT](https://img.shields.io/badge/License-MIT-33c748)](LICENSE)
[![Python 3](https://img.shields.io/badge/Python-3-33c748?logo=python&logoColor=white)](https://gitlab.gnome.org/GNOME/nautilus-python)
[![GTK 4](https://img.shields.io/badge/GTK-4-33c748?logo=gtk&logoColor=white)](https://www.gtk.org/)
[![GNOME Archivos](https://img.shields.io/badge/GNOME-Files%20%28Nautilus%29-33c748?logo=gnome&logoColor=white)](https://apps.gnome.org/Nautilus/)
[![Plataforma: Linux](https://img.shields.io/badge/Platform-Linux-33c748?logo=linux&logoColor=white)](#distribuciones-compatibles)

[Características](#características) ·
[Vista previa](#vista-previa) ·
[Instalación](#instalación) ·
[Distribuciones](#distribuciones-compatibles) ·
[Compatibilidad](#compatibilidad-con-nautilus) ·
[Uso](#uso) ·
[Actualización](#actualización) ·
[Desinstalación](#desinstalación) ·
[Solución de problemas](#solución-de-problemas) ·
[Desarrollo](#desarrollo-y-pruebas) ·
[Hoja de ruta](#hoja-de-ruta) ·
[Contribuir](#contribuir) ·
[Licencia](#licencia)

[English](README.md)

</div>

---

## Características

- <kbd>Retroceso</kbd> abre la carpeta superior con la acción propia de Nautilus `slot.up` (la misma que <kbd>Alt</kbd>+<kbd>Arriba</kbd>). Sube un nivel; no retrocede en el historial.
- Pensada para la vista de iconos, la vista de lista y la vista de árbol, incluidas las carpetas expandidas, en todas las ventanas y pestañas.
- La edición de texto no cambia: <kbd>Retroceso</kbd> sigue borrando caracteres en la búsqueda, la barra de dirección, el renombrado, la creación de carpetas y cualquier otro campo de texto, aunque esté vacío.
- Las combinaciones no se tocan: <kbd>Ctrl</kbd>+<kbd>Retroceso</kbd>, <kbd>Mayús</kbd>+<kbd>Retroceso</kbd> y <kbd>Alt</kbd>+<kbd>Retroceso</kbd> funcionan como antes.
- Teclado gestionado por ventana con eventos de GTK 4, desarrollada para Wayland. Sin reasignaciones globales y sin cambios en archivos del sistema.
- Ligera: un solo archivo Python, sin más dependencias que nautilus-python y PyGObject.
- Instalador que detecta el sistema, elige el script adecuado, comprueba dependencias, respalda versiones anteriores y nunca sobrescribe otras extensiones.

> [!NOTE]
> Los diálogos de abrir y guardar archivos de otras aplicaciones (selector de archivos de GTK, XDG Desktop Portal) **no están soportados**. Están en investigación.

## Vista previa

Pronto se añadirán capturas reales del entorno validado en Fedora 45.

## Instalación

Hay dos formas de instalarla. El instalador es opcional: automatiza los pasos de la [instalación manual](#instalación-manual-avanzada) y añade comprobaciones. Ambas dan el mismo resultado, un único `BackspaceBack.py` en tu carpeta de extensiones de Nautilus.

### Instalación automática (recomendada)

Clona el repositorio, o descárgalo desde GitHub como archivo ZIP y extráelo. Después ejecuta el instalador con tu usuario normal:

```bash
git clone https://github.com/jesusferm/Nautilus-BackSpace.git
cd Nautilus-BackSpace
./install.sh
```

Para probarlo antes sin cambiar nada:

```bash
./install.sh --dry-run
```

El instalador:

1. Detecta la distribución a partir de `/etc/os-release`, la versión de Nautilus y, si está disponible, la de GNOME Shell.
2. Comprueba Python 3, PyGObject, los datos de introspección de GTK 4 y Gdk 4, la API de Nautilus y nautilus-python.
3. Elige el script que corresponde a tu versión de Nautilus, incluidos los legacy. Las combinaciones legacy o no probadas muestran una advertencia y piden confirmación.
4. Muestra los paquetes que faltan con el comando exacto y solo los instala con `sudo` si aceptas. Después vuelve a comprobar las dependencias.
5. Instala la extensión solo para tu usuario, sin `sudo`, como `~/.local/share/nautilus-python/extensions/BackspaceBack.py` (respeta `XDG_DATA_HOME`).
6. Pregunta antes de reiniciar Nautilus. Reiniciar cierra todas las ventanas de Archivos.

Reglas de seguridad:

- **No lo ejecutes con `sudo`.** Se niega a ejecutarse como root.
- **Nunca habilita repositorios** (EPEL, RPM Fusion, universe, etc.). Si un paquete solo está en un repositorio no habilitado, lo indica y se detiene.
- **Los archivos de terceros están protegidos.** Solo se reemplaza o elimina un archivo que pertenece a este proyecto: debe llevar la línea de marcador del proyecto o coincidir con una versión publicada de alguno de los scripts. Cualquier otro `BackspaceBack.py` queda intacto y el instalador se detiene.
- **Detección de duplicados.** Otras copias de esta extensión en tu carpeta de extensiones harían que <kbd>Retroceso</kbd> subiera dos niveles. El instalador ofrece moverlas a la carpeta de respaldos. Las copias instaladas en el sistema y las extensiones de Retroceso de terceros se avisan, nunca se modifican.
- **Respaldos.** Antes de reemplazar una versión anterior, se copia en `~/.local/share/nautilus-backspace/backups/<fecha>-<hora>-<pid>/`. Está fuera de la carpeta de extensiones, así que Nautilus nunca carga un respaldo.
- **Idempotente.** Si ya está instalada la misma versión, volver a ejecutarlo no cambia nada.

| Opción | Descripción |
|---|---|
| `-n`, `--dry-run` | Muestra cada paso y cada comando. No cambia archivos ni instala paquetes. |
| `-h`, `--help` | Muestra la ayuda. |
| `NO_COLOR=1` | Variable de entorno. Desactiva los colores. |

Códigos de salida: `0` correcto o ya actualizado, `1` error, `2` uso incorrecto (también al ejecutarlo como root), `3` sistema no soportado o dependencias no disponibles, `4` cancelado.

### Instalación manual (avanzada)

1. Instala las dependencias de tu distribución (ver [Distribuciones compatibles](#distribuciones-compatibles)).
2. Elige el script de tu versión de Nautilus en [Compatibilidad con Nautilus](#compatibilidad-con-nautilus). Consulta la versión con `nautilus --version`.
3. Cópialo en tu carpeta de extensiones como `BackspaceBack.py`. Deja solo una copia de esta extensión en esa carpeta:

   ```bash
   mkdir -p ~/.local/share/nautilus-python/extensions
   cp BackSpaceGnome50.py ~/.local/share/nautilus-python/extensions/BackspaceBack.py
   ```

4. Reinicia Nautilus: `nautilus -q` y vuelve a abrir Archivos.

## Distribuciones compatibles

| Estado | Significado |
|---|---|
| **Tested** (probada) | Validada en ese entorno exacto (ver [Entornos validados](#entornos-validados)). |
| **Available, not tested** (disponible, sin probar) | Dependencias verificadas en los repositorios oficiales. Pruebas funcionales pendientes. |
| **Legacy** | Usa un script antiguo que no se ha revalidado. |
| **Unsupported** (no soportada) | Los paquetes o la versión de Nautilus necesarios no están disponibles. |
| **Under investigation** (en investigación) | Aún sin verificar. |

Los paquetes se verificaron en imágenes oficiales de contenedores en diciembre de 2026. Esas comprobaciones confirman nombres y versiones de paquetes, no el funcionamiento de Nautilus.

| Distribución | Nautilus | nautilus-python | Dependencias | Estado |
|---|---|---|---|---|
| Fedora 45 | 51.1, 51.2 | 4.1.0 | `nautilus-python` | **Tested** ¹ |
| Fedora 45 | actualizaciones posteriores | 4.1.0 | `nautilus-python` | Available, not tested ¹ |
| Fedora 44 | 50 | 4.1.0 | `nautilus-python` | Available, not tested |
| Fedora 43 | 49 | 4.1.0 (updates) | `nautilus-python` | Legacy |
| RHEL, Rocky Linux, AlmaLinux, CentOS Stream 10 | 47 | 4.0.1 (EPEL) | EPEL y `nautilus-python` | Legacy ² |
| RHEL, Rocky Linux, AlmaLinux, CentOS Stream 9 | 40 (GTK 3) | 1.2.3 (EPEL) | — | Unsupported |
| Debian 14 "forky" / unstable | 51 | 4.1.0 | `python3-nautilus` `gir1.2-gtk-4.0` | Available, not tested |
| Debian 13 "trixie" | 48 | 4.0.1 | `python3-nautilus` `gir1.2-gtk-4.0` | Legacy |
| Ubuntu 26.04 LTS | 50 | 4.1.0 (universe) | `python3-nautilus` `gir1.2-gtk-4.0` | Available, not tested |
| Ubuntu 25.10 | 49 | 4.0.1 | — | Unsupported ³ |
| Ubuntu 24.04 LTS | 46 | 4.0 (universe) | `python3-nautilus` `gir1.2-gtk-4.0` | Legacy |
| Linux Mint 22 | 46 (paquetes de Ubuntu 24.04) | 4.0 | `python3-nautilus` | Under investigation ⁴ |
| Arch Linux, Manjaro | 51 | 4.2.0 | `nautilus-python` | Available, not tested |
| EndeavourOS | repositorios de Arch | — | `nautilus-python` | Under investigation |
| openSUSE Tumbleweed | 51 | 4.2.0 | `python313-nautilus` ⁵ | Available, not tested |
| openSUSE Leap 16.0 | 48 | 4.0.1 | `python313-nautilus` | Legacy |
| openSUSE Leap 15.6 | 45 | 4.0 | `python3-nautilus` | Legacy |

1. `BackSpaceGnome50.py` se validó en Fedora 45 con Nautilus 51.1 y 51.2 (ver [Entornos validados](#entornos-validados)). El instalador compara la versión exacta de Nautilus. Cualquier actualización posterior de Fedora 45 usa el mismo script y la misma API, pero se muestra como "Available, not tested" hasta que se valide.
2. Solo se comprobaron las imágenes de CentOS Stream 10, Rocky Linux 10 y AlmaLinux 10. Se supone que RHEL 10 coincide. Habilita EPEL tú mismo; el instalador no lo hace.
3. Nautilus 49 necesita nautilus-python 4.1.0 o posterior. El instalador se detiene con esta combinación.
4. Linux Mint usa Nemo por defecto. La imagen de contenedor usada se identifica como Ubuntu, así que la detección de Mint no se ha verificado.
5. openSUSE nombra el paquete según la versión de Python (`python313-nautilus`, `python314-nautilus`). El instalador elige el que corresponde a `python3`.

### Entornos validados

`BackSpaceGnome50.py` (SHA-256 `93d2b4dd6c0380ad36a56d6fa4952c387382217893afeb261cacaa99fd8e3366`) se validó el 25 de diciembre de 2026 en una máquina virtual de VirtualBox, en dos rondas:

| Componente | Nautilus 51.1 (validación completa) | Nautilus 51.2 (validación de seguimiento) |
|---|---|---|
| Distribución | Fedora Linux 45 Workstation | Fedora Linux 45 Workstation |
| Sesión | Wayland | Wayland |
| GNOME Shell | 51.1 | 51.2 |
| Nautilus | 51.1 (API 4.1) | 51.2-3.fc45 (API 4.1) |
| nautilus-python | 4.1.0 | 4.1.0-12.fc45 |
| Python | 3.15.2 | 3.15.3 |
| PyGObject | 3.58.1 | 3.58.1 |
| GTK | 4.24.1 | 4.24.2 |

Resultados con Nautilus 51.2:

- Pruebas automatizadas: 17/17 de la extensión y 66/66 del instalador y el desinstalador.
- El instalador muestra el entorno como Tested y reconoce la extensión instalada sin modificarla.
- El uso manual de <kbd>Retroceso</kbd> funciona correctamente.
- La desinstalación y la reinstalación funcionan, y se crea el respaldo.
- El archivo instalado es idéntico a `BackSpaceGnome50.py` (mismo SHA-256).
- Sin errores de la extensión en los registros consultados.

Las pruebas manuales individuales que se detallan a continuación solo se hicieron con Nautilus 51.1.

Resultados con Nautilus 51.1:

- Pruebas automatizadas: 17/17 de la extensión y 63/63 del instalador y el desinstalador (una versión anterior del conjunto de pruebas).
- Pruebas funcionales manuales: 20/20.
- <kbd>Retroceso</kbd> abre la carpeta superior en las vistas de iconos, lista y árbol, y con varias ventanas y pestañas.
- Los campos de búsqueda, ubicación, renombrado y nueva carpeta siguen borrando texto con normalidad. Las combinaciones con modificadores no cambian.
- Sin errores de la extensión en los registros consultados.
- Instalador: instalación limpia, comprobación de dependencias, simulación sin cambios en los archivos, ejecuciones repetidas idempotentes y actualización desde `BackSpaceGnome49.py` con respaldo verificado por SHA-256.
- Los duplicados se retiran de forma segura. Las extensiones de terceros quedan intactas, verificado por SHA-256.
- Desinstalador: conserva los respaldos, Nautilus recupera su comportamiento nativo después, y `--remove-backups` y las ejecuciones repetidas funcionan como se documenta. Al reinstalar, <kbd>Retroceso</kbd> vuelve a funcionar.

Comandos de dependencias para instalación manual:

```bash
sudo dnf install nautilus-python                      # Fedora, y EL 10 con EPEL habilitado
sudo apt install python3-nautilus gir1.2-gtk-4.0      # Debian, Ubuntu, Linux Mint
sudo pacman -S --needed nautilus-python               # Arch Linux, Manjaro, EndeavourOS
sudo zypper install python313-nautilus                # openSUSE Tumbleweed y Leap 16.0
sudo zypper install python3-nautilus                  # openSUSE Leap 15.6
```

## Compatibilidad con Nautilus

| Nautilus | GNOME | API de Nautilus | nautilus-python | Script | Estado |
|---|---|---|---|---|---|
| 51.1, 51.2 (Fedora 45) | 51 | 4.1 | 4.1.0 o posterior | `BackSpaceGnome50.py` | Tested |
| 50 – 51, otras versiones y distribuciones | 50 – 51 | 4.1 | 4.1.0 o posterior | `BackSpaceGnome50.py` | Available, not tested |
| 49 | 49 | 4.1 | 4.1.0 o posterior | `BackSpaceGnome49.py` | Legacy |
| 47 – 48 | 47 – 48 | 4.0 | 4.0 o posterior | `BackSpaceGnome47.py` | Legacy |
| 43 – 46 | 43 – 46 | 4.0 | 4.0 o posterior | `BackSpaceGnome31-46.py` | Legacy |
| 42 y anteriores | 42 y anteriores | 3.0 (GTK 3) | — | — | Unsupported |
| 52 y posteriores | — | — | — | `BackSpaceGnome50.py` si existe la API 4.1 | Under investigation |

- `BackSpaceGnome50.py` atiende <kbd>Retroceso</kbd> con un controlador de teclado en cada ventana de Archivos y llama a `slot.up`.
- Los scripts legacy se conservan sin cambios por compatibilidad histórica. Cuando se publicaron, el autor los indicó como funcionales en Fedora con GNOME 41–49. No se han revalidado.
- `BackSpaceGnome31-46.py` conserva su nombre histórico, pero necesita la API 4.0 de Nautilus, así que solo funciona con Nautilus 43–46.
- Con Nautilus posterior a 51, el instalador avisa de que la versión no está probada y pide confirmación.

## Uso

Abre Archivos y pulsa <kbd>Retroceso</kbd> para ir a la carpeta superior.

- Para retroceder en el historial, usa <kbd>Alt</kbd>+<kbd>Izquierda</kbd>. Ese atajo no cambia.
- En la carpeta raíz (`/`), <kbd>Retroceso</kbd> no hace nada.
- Mientras un campo de texto tiene el foco (búsqueda, barra de dirección, renombrado, nueva carpeta), <kbd>Retroceso</kbd> borra texto como siempre.

## Actualización

```bash
cd Nautilus-BackSpace
git pull
./install.sh
```

Si descargaste un archivo ZIP, descarga y extrae el nuevo y ejecuta `./install.sh` desde él. La versión anterior se respalda antes. Si ya está actualizada, no cambia nada.

Las instalaciones manuales se actualizan igual que se instalaron: copia el script nuevo sobre `BackspaceBack.py` y reinicia Nautilus.

## Desinstalación

```bash
./uninstall.sh --dry-run    # vista previa
./uninstall.sh
```

El desinstalador elimina de `~/.local/share/nautilus-python/extensions` solo los archivos de este proyecto: el script actual, las copias legacy y las copias modificadas que conservan el marcador del proyecto. Guarda una copia de respaldo y pregunta antes de reiniciar Nautilus. Nunca toca paquetes, archivos del sistema ni otras extensiones.

| Opción | Descripción |
|---|---|
| `-n`, `--dry-run` | Muestra lo que se eliminaría. No cambia nada. |
| `--remove-backups` | Elimina también la carpeta de respaldos. Solo se borra una carpeta creada por el instalador. |
| `-h`, `--help` | Muestra la ayuda. |
| `NO_COLOR=1` | Variable de entorno. Desactiva los colores. |

## Solución de problemas

| Problema | Qué revisar |
|---|---|
| No pasa nada | Reinicia Nautilus con `nautilus -q`. Comprueba que nautilus-python está instalado y que existe `~/.local/share/nautilus-python/extensions/BackspaceBack.py`. Ejecuta `./install.sh --dry-run` para ver qué detecta. |
| <kbd>Retroceso</kbd> sube dos carpetas | Hay dos extensiones de Retroceso cargadas. Ejecuta `./install.sh`: muestra los duplicados de tu carpeta y las copias del sistema. |
| Mensajes de error | Inicia Nautilus desde una terminal (`nautilus -q; nautilus`) y busca líneas que empiecen por `[BackspaceBack]`. |
| Instalador: "does not belong to Nautilus BackSpace" | Otra extensión usa el nombre `BackspaceBack.py`. Renómbrala o elimínala tú mismo y vuelve a ejecutar el instalador. |
| Instalador: paquetes no disponibles | En RHEL y sus derivadas, habilita EPEL. En Ubuntu, habilita el componente universe. Después vuelve a ejecutar el instalador. |
| El instalador se detiene en Ubuntu 25.10 | Nautilus 49 necesita nautilus-python 4.1.0, que no está en esa versión. |
| Diálogos de abrir y guardar de otras aplicaciones | Todavía no están soportados. |

## Desarrollo y pruebas

```bash
bash tests/run_tests.sh
```

Las pruebas nunca instalan nada ni tocan la instalación activa de Nautilus:

- `tests/test_backspace.py` carga `BackSpaceGnome50.py` con ventanas GTK ocultas y una acción `slot.up` simulada. Necesita PyGObject, GTK 4 y una pantalla; sin pantalla, las pruebas de widgets se marcan como omitidas.
- `tests/test_installers.py` ejecuta `install.sh` y `uninstall.sh` en carpetas temporales con un `PATH` aislado. `sudo`, los gestores de paquetes y Nautilus están simulados.
- `tests/run_tests.sh` también ejecuta `bash -n`, y ShellCheck si está instalado. Su código de salida es distinto de cero si falla cualquier comprobación, también a través de un pipe.

Las pruebas funcionales (pulsaciones en Nautilus, instalación, actualización, eliminación y reinicio) se hacen en una máquina virtual con Fedora 45, no en un equipo de desarrollo. Cuando un entorno nuevo las supere, añádelo a `VALIDATED_SYSTEMS` en `install.sh` y a [Entornos validados](#entornos-validados).

## Hoja de ruta

- [x] Script para Nautilus 50 y posteriores (`BackSpaceGnome50.py`).
- [x] Instalador y desinstalador con pruebas automatizadas.
- [x] Validación en Fedora 45 con Nautilus 51.1 y 51.2 (VM).
- [ ] Capturas reales.
- [ ] Pruebas funcionales en otras distribuciones.
- [ ] Investigar los diálogos del selector de archivos de GTK y de XDG Desktop Portal.

## Contribuir

Las contribuciones son bienvenidas. Lee [CONTRIBUTING.md](CONTRIBUTING.md) antes de abrir un pull request. Los cambios se registran en [CHANGELOG.md](CHANGELOG.md).

## Licencia

Publicado bajo la [licencia MIT](LICENSE).
Copyright (c) 2023 Fernando Merino.

### Créditos

- Creado y mantenido por **Linuxitos** (Fernando Merino), <contact@linuxitos.com>.
- Proyectos relacionados que resuelven el mismo problema, solo como referencia (sin código copiado):
  [riclc/nautilus_backspace](https://github.com/riclc/nautilus_backspace),
  [EstebanForge/nautilus-backspace-nav](https://github.com/EstebanForge/nautilus-backspace-nav) (MIT),
  [gleb-kun/nautilus-backspace](https://github.com/gleb-kun/nautilus-backspace) (0BSD).
- Basado en [Nautilus](https://gitlab.gnome.org/GNOME/nautilus), [nautilus-python](https://gitlab.gnome.org/GNOME/nautilus-python) y [GTK](https://www.gtk.org/).
