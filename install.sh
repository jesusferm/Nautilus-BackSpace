#!/usr/bin/env bash
# Nautilus BackSpace installer
# Created by linuxitos. MIT License, Copyright (c) 2023 Fernando Merino.
# https://github.com/jesusferm/Nautilus-BackSpace
#
# Installs the Nautilus BackSpace extension for the current user only.
# Run it from a cloned repository or from an extracted release archive.
set -euo pipefail

readonly PROJECT_NAME="Nautilus BackSpace"
readonly PROJECT_URL="https://github.com/jesusferm/Nautilus-BackSpace"
readonly TARGET_NAME="BackspaceBack.py"
readonly MARKER_RE='^# nautilus-backspace-script:'
readonly TESTED_NAUTILUS_MAX=51

# Environments where BackSpaceGnome50.py was tested directly:
# "<os-release ID> <VERSION_ID or *> <Nautilus version>".
# The ID must match exactly. "*" accepts any VERSION_ID (rolling releases).
# The Nautilus version also matches its updates: "51" matches 51.x and
# "51.1" matches 51.1.x. Other systems with a supported Nautilus and API are
# reported as "Compatible", which is not the same as tested.
readonly VALIDATED_SYSTEMS=(
    "fedora 45 51.1"            # Fedora 45 Workstation VM (phase E)
    "fedora 45 51.2"            # Fedora 45 Workstation VM (phase F1.2)
    "opensuse-tumbleweed * 51"  # openSUSE Tumbleweed VM, Nautilus 51.2
    "endeavouros * 51"          # EndeavourOS VM, Nautilus 51.2
)

# SHA-256 of every extension file published by this project. Legacy scripts
# carry no marker line, so they are recognised by content. Keep this list
# identical in install.sh and uninstall.sh (checked by tests).
readonly KNOWN_HASHES=(
    "5ae33f6b828ed83b8a6b44c428d1c7791a90923d63a535337c7bffbc902a841b BackSpaceGnome31-46.py"
    "d712519279c8f5e97bb1496d3ecfb14f9f860a057020fd053f9e013feb0d283d BackSpaceGnome47.py"
    "819d75a38497d2801cdd608342de1f04d177f5db67648953b6a63b94c9adf775 BackSpaceGnome49.py"
    "5a1563edec8c6206966f1d6ed725dc5888506059888ede5a769de6f5565ed782 BackSpaceGnome49.py"
    "93d2b4dd6c0380ad36a56d6fa4952c387382217893afeb261cacaa99fd8e3366 BackSpaceGnome50.py"
    "67e0c9d6811f046c5def91bb53b97400bcc262aa8def898ed74ec2429f310cb1 BackSpaceGnome50.py"
    "4db358fceff8959c559429d6db1e3fdd30faa2d4eec6f14837726aca05d890a0 BackSpaceGnome50-filechooser-experimental"
)

readonly EXIT_ERROR=1 EXIT_USAGE=2 EXIT_UNSUPPORTED=3 EXIT_CANCELLED=4

SRC_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
DATA_HOME="${XDG_DATA_HOME:-$HOME/.local/share}"
USER_EXT_DIR="$DATA_HOME/nautilus-python/extensions"
BACKUP_ROOT="$DATA_HOME/nautilus-backspace/backups"
TARGET="$USER_EXT_DIR/$TARGET_NAME"
STAMP="$(date +%Y%m%d-%H%M%S)-$$"
DRY_RUN=0
TMP_FILE=""

# ---------------------------------------------------------------- output ---

setup_colors() {
    C_GREEN="" C_BOLD="" C_YELLOW="" C_RED="" C_DIM="" C_RESET=""
    if [[ -z "${NO_COLOR:-}" && -t 1 && "${TERM:-dumb}" != "dumb" ]]; then
        case "${COLORTERM:-}" in
            truecolor|24bit) C_GREEN=$'\e[38;2;51;199;72m' ;;   # #33c748
            *)               C_GREEN=$'\e[38;5;71m' ;;           # closest 256-color
        esac
        C_BOLD=$'\e[1m' C_YELLOW=$'\e[33m' C_RED=$'\e[31m' C_DIM=$'\e[2m' C_RESET=$'\e[0m'
    fi
}

step()  { printf '\n%s%s==> %s%s\n' "$C_GREEN" "$C_BOLD" "$*" "$C_RESET"; }
info()  { printf '    %s\n' "$*"; }
ok()    { printf '%s[ OK ]%s %s\n' "$C_GREEN" "$C_RESET" "$*"; }
warn()  { printf '%s[WARN]%s %s\n' "$C_YELLOW" "$C_RESET" "$*"; }
fail()  { printf '%s[FAIL]%s %s\n' "$C_RED" "$C_RESET" "$*"; }
err()   { printf '%s[ERROR]%s %s\n' "$C_RED" "$C_RESET" "$*" >&2; }
die()   { local code=$1; shift; err "$*"; exit "$code"; }
# Success message for an action, worded conditionally in dry-run mode.
did()   { if (( DRY_RUN )); then info "Would: $*"; else ok "$*"; fi; }

usage() {
    cat <<EOF
$PROJECT_NAME installer

Usage: ./install.sh [--dry-run] [--help]

Installs the Backspace extension for Nautilus (GNOME Files) for the current
user in:
  $USER_EXT_DIR/$TARGET_NAME

The installer:
  - detects the distribution, Nautilus, GNOME and the Nautilus Python API;
  - selects the compatible script automatically, including legacy ones;
  - checks Python, PyGObject, GTK 4, Gdk 4 and nautilus-python;
  - offers to install missing packages with your package manager (asks first);
  - backs up previous versions to $BACKUP_ROOT;
  - never overwrites or removes files that do not belong to this project;
  - asks before restarting Nautilus.

Options:
  -n, --dry-run   Show what would be done. Changes no files, installs nothing.
  -h, --help      Show this help.

Environment:
  NO_COLOR=1      Disable colored output.

Exit status: 0 success or already up to date, 1 error, 2 usage error,
3 unsupported system or missing dependencies, 4 cancelled by the user.

Do not run this script as root or with sudo. It calls sudo only to install
packages, after asking.
EOF
}

# Ask a yes/no question. EOF or anything other than yes means no.
confirm() {
    local question=$1 default=${2:-n} hint answer
    if (( DRY_RUN )); then
        info "$question [dry-run: assuming yes]"
        return 0
    fi
    [[ $default == y ]] && hint="[Y/n]" || hint="[y/N]"
    printf '%s%s?%s %s ' "$C_BOLD" "$question" "$C_RESET" "$hint"
    if ! IFS= read -r answer; then
        printf '\n'
        return 1
    fi
    answer=${answer:-$default}
    [[ $answer =~ ^([Yy]|[Yy][Ee][Ss]|[Ss]|[Ss][IiÍí])$ ]]
}

# Run a command, or only print it in dry-run mode.
run() {
    if (( DRY_RUN )); then
        printf '%s[dry-run]%s' "$C_DIM" "$C_RESET"
        printf ' %q' "$@"
        printf '\n'
    else
        "$@"
    fi
}

cleanup() {
    if [[ -n $TMP_FILE && -e $TMP_FILE ]]; then
        rm -f -- "$TMP_FILE"
    fi
}
trap cleanup EXIT

# --------------------------------------------------------------- helpers ---

sha_of() { sha256sum -- "$1" | cut -d' ' -f1; }

known_hash_name() {
    local hash=$1 entry
    for entry in "${KNOWN_HASHES[@]}"; do
        if [[ ${entry%% *} == "$hash" ]]; then
            printf '%s\n' "${entry#* }"
            return 0
        fi
    done
    return 1
}

# project | foreign-backspace | other
classify_file() {
    local file=$1
    if grep -qE "$MARKER_RE" -- "$file" 2>/dev/null \
        || known_hash_name "$(sha_of "$file")" >/dev/null; then
        echo project
    elif grep -qE "KEY_BackSpace|[\"']BackSpace[\"']" -- "$file" 2>/dev/null; then
        echo foreign-backspace
    else
        echo other
    fi
}

# Upstream part of a package version: drop epoch, release and suffixes.
normalize_version() {
    local v=$1
    v=${v#*:}
    v=${v%%-*}
    v=${v%%+*}
    v=${v%%~*}
    printf '%s\n' "$v"
}

version_ge() {
    [[ "$(printf '%s\n%s\n' "$2" "$1" | sort -V | head -n1)" == "$2" ]]
}

os_release_get() {
    sed -n "s/^$1=//p" "$OS_RELEASE" 2>/dev/null | head -n1 \
        | sed -e 's/^"//' -e 's/"$//' -e "s/^'//" -e "s/'$//"
}

system_ext_dirs() {
    local dirs entry
    IFS=: read -r -a dirs <<<"${XDG_DATA_DIRS:-/usr/local/share:/usr/share}"
    for entry in "${dirs[@]}"; do
        [[ -n $entry ]] && printf '%s\n' "$entry/nautilus-python/extensions"
    done
}

# ------------------------------------------------------------- detection ---

detect_os() {
    OS_RELEASE=${NBS_OS_RELEASE:-/etc/os-release}
    OS_ID="" OS_LIKE="" OS_VERSION_ID="" OS_NAME="unknown"
    if [[ -r $OS_RELEASE ]]; then
        OS_ID=$(os_release_get ID)
        OS_LIKE=$(os_release_get ID_LIKE)
        OS_VERSION_ID=$(os_release_get VERSION_ID)
        OS_NAME=$(os_release_get PRETTY_NAME)
        OS_NAME=${OS_NAME:-$OS_ID}
    fi

    FAMILY=unknown PKG_TOOL=""
    local id
    for id in $OS_ID $OS_LIKE; do
        case $id in
            fedora)                       FAMILY=fedora PKG_TOOL=dnf ;;
            rhel|centos|rocky|almalinux)  FAMILY=el PKG_TOOL=dnf ;;
            debian|ubuntu|linuxmint)      FAMILY=debian PKG_TOOL=apt-get ;;
            arch|manjaro|endeavouros)     FAMILY=arch PKG_TOOL=pacman ;;
            opensuse*|suse|sles)          FAMILY=suse PKG_TOOL=zypper ;;
            *) continue ;;
        esac
        break
    done
}

detect_nautilus() {
    NAUTILUS_VERSION="" NAUTILUS_MAJOR=0 GNOME_VERSION=""
    # Prefer the package database: "nautilus --version" may create files in
    # the user's data folder, which --dry-run must not do.
    if command -v nautilus >/dev/null 2>&1; then
        NAUTILUS_VERSION=$(pkg_installed_version nautilus || true)
    fi
    if [[ -z $NAUTILUS_VERSION ]] && command -v nautilus >/dev/null 2>&1; then
        NAUTILUS_VERSION=$(nautilus --version 2>/dev/null \
            | sed -n 's/.*[Nn]autilus \([0-9][0-9.]*\).*/\1/p' | tail -n1 || true)
    fi
    if [[ $NAUTILUS_VERSION =~ ^[0-9]+ ]]; then
        NAUTILUS_MAJOR=${BASH_REMATCH[0]}
    fi
    if command -v gnome-shell >/dev/null 2>&1; then
        GNOME_VERSION=$(gnome-shell --version 2>/dev/null \
            | sed -n 's/^GNOME Shell \([0-9][0-9.]*\).*/\1/p' || true)
    fi
}

readonly PY_PROBE='
import sys
print("python=%d.%d.%d" % sys.version_info[:3])
try:
    import gi
except Exception:
    print("gi=")
    sys.exit(0)
print("gi=" + str(getattr(gi, "__version__", "unknown")))
for ns in ("Gtk", "Gdk"):
    try:
        gi.require_version(ns, "4.0")
        print(ns.lower() + "4=ok")
    except Exception:
        print(ns.lower() + "4=missing")
try:
    versions = gi.Repository.get_default().enumerate_versions("Nautilus")
except Exception:
    versions = []
print("nautilus=" + " ".join(sorted(versions)))
'

probe_python() {
    PY_VERSION="" GI_VERSION="" GTK4_OK=0 GDK4_OK=0 NAUTILUS_APIS=""
    command -v python3 >/dev/null 2>&1 || return 0
    local out key value
    out=$(python3 -c "$PY_PROBE" 2>/dev/null || true)
    while IFS='=' read -r key value; do
        case $key in
            python)   PY_VERSION=$value ;;
            gi)       GI_VERSION=$value ;;
            gtk4)     [[ $value == ok ]] && GTK4_OK=1 ;;
            gdk4)     [[ $value == ok ]] && GDK4_OK=1 ;;
            nautilus) NAUTILUS_APIS=$value ;;
        esac
    done <<<"$out"
}

has_api() { [[ " $NAUTILUS_APIS " == *" $1 "* ]]; }

# --------------------------------------------------------------- packages ---

pkg_installed_version() {
    local pkg=$1 v=""
    case $FAMILY in
        fedora|el|suse)
            v=$(rpm -q --qf '%{VERSION}\n' "$pkg" 2>/dev/null) || return 1 ;;
        debian)
            v=$(dpkg-query -W -f='${db:Status-Status} ${Version}\n' "$pkg" 2>/dev/null) || return 1
            [[ $v == "installed "* ]] || return 1
            v=${v#installed } ;;
        arch)
            v=$(pacman -Q "$pkg" 2>/dev/null) || return 1
            v=${v#* } ;;
        *) return 1 ;;
    esac
    [[ -n $v ]] || return 1
    normalize_version "$v"
}

pkg_candidate_version() {
    local pkg=$1 v=""
    case $FAMILY in
        fedora|el)
            v=$(dnf -q repoquery --available --latest-limit=1 --qf '%{version}\n' "$pkg" 2>/dev/null | tail -n1 || true) ;;
        debian)
            v=$(apt-cache policy "$pkg" 2>/dev/null | awk '/Candidate:/ {print $2; exit}' || true)
            [[ $v == "(none)" ]] && v="" ;;
        arch)
            v=$(pacman -Si "$pkg" 2>/dev/null | awk '/^Version/ {print $3; exit}' || true) ;;
        suse)
            v=$(zypper -n --no-refresh info "$pkg" 2>/dev/null | awk -F': *' '/^Version/ {print $2; exit}' || true) ;;
    esac
    [[ -n $v ]] || return 1
    normalize_version "$v"
}

# Package names for one component, most specific first.
pkg_candidates() {
    local component=$1 pyflavor=""
    if [[ $PY_VERSION =~ ^3\.([0-9]+) ]]; then
        pyflavor="python3${BASH_REMATCH[1]}"
    fi
    case "$FAMILY:$component" in
        fedora:loader|el:loader)   echo nautilus-python ;;
        fedora:gi|el:gi)           echo python3-gobject-base ;;
        fedora:gtk|el:gtk)         echo gtk4 ;;
        fedora:api|el:api)         echo nautilus-extensions ;;
        fedora:python|el:python)   echo python3 ;;
        debian:loader)             echo python3-nautilus ;;
        debian:gi)                 echo python3-gi ;;
        debian:gtk)                echo gir1.2-gtk-4.0 ;;
        debian:api)                echo "gir1.2-nautilus-${REQUIRED_API}" ;;
        debian:python)             echo python3 ;;
        arch:loader)               echo nautilus-python ;;
        arch:gi)                   echo python-gobject ;;
        arch:gtk)                  echo gtk4 ;;
        arch:api)                  echo libnautilus-extension ;;
        arch:python)               echo python ;;
        # openSUSE names Python modules after the interpreter (python313-...).
        suse:loader)               echo ${pyflavor:+$pyflavor-nautilus} python3-nautilus \
                                        python314-nautilus python313-nautilus python311-nautilus ;;
        suse:gi)                   echo ${pyflavor:+$pyflavor-gobject} python3-gobject \
                                        python314-gobject python313-gobject python311-gobject ;;
        suse:gtk)                  echo typelib-1_0-Gtk-4_0 ;;
        suse:api)                  echo "typelib-1_0-Nautilus-${REQUIRED_API/./_}" ;;
        suse:python)               echo python3 ;;
    esac
}

# Installed package for a component, else the first available one.
resolve_pkg() {
    local component=$1 pkg first=""
    for pkg in $(pkg_candidates "$component"); do
        if pkg_installed_version "$pkg" >/dev/null; then
            printf '%s\n' "$pkg"
            return 0
        fi
    done
    for pkg in $(pkg_candidates "$component"); do
        [[ -z $first ]] && first=$pkg
        if pkg_candidate_version "$pkg" >/dev/null; then
            printf '%s\n' "$pkg"
            return 0
        fi
    done
    [[ -n $first ]] && printf '%s\n' "$first"
    return 1
}

loader_ext_dirs() {
    if [[ -n ${NBS_NAUTILUS_EXT_DIRS:-} ]]; then
        tr ':' '\n' <<<"$NBS_NAUTILUS_EXT_DIRS"
        return
    fi
    local d
    for d in /usr/lib64/nautilus/extensions-4 /usr/lib/nautilus/extensions-4 \
             /usr/lib/*-linux-gnu*/nautilus/extensions-4; do
        [[ -d $d ]] && printf '%s\n' "$d"
    done
    return 0
}

detect_loader() {
    LOADER_FOUND=0 LOADER_VERSION=""
    local pkg v dir
    for pkg in $(pkg_candidates loader); do
        if v=$(pkg_installed_version "$pkg"); then
            LOADER_FOUND=1 LOADER_VERSION=$v
            return 0
        fi
    done
    while IFS= read -r dir; do
        if [[ -n $dir && -e $dir/libnautilus-python.so ]]; then
            LOADER_FOUND=1
            return 0
        fi
    done < <(loader_ext_dirs)
    return 0
}

# ------------------------------------------------------------- selection ---

select_script() {
    SCRIPT="" STATUS="" REQUIRED_API="" MIN_LOADER=""
    if (( NAUTILUS_MAJOR >= 49 )); then
        REQUIRED_API=4.1 MIN_LOADER=4.1.0
        if (( NAUTILUS_MAJOR == 49 )); then
            SCRIPT=BackSpaceGnome49.py STATUS=legacy
        elif (( NAUTILUS_MAJOR > TESTED_NAUTILUS_MAX )); then
            SCRIPT=BackSpaceGnome50.py STATUS=newer
        elif is_validated_system; then
            SCRIPT=BackSpaceGnome50.py STATUS=tested
        else
            SCRIPT=BackSpaceGnome50.py STATUS=compatible
        fi
    elif (( NAUTILUS_MAJOR >= 47 )); then
        REQUIRED_API=4.0 MIN_LOADER=4.0
        SCRIPT=BackSpaceGnome47.py STATUS=legacy
    elif (( NAUTILUS_MAJOR >= 43 )); then
        REQUIRED_API=4.0 MIN_LOADER=4.0
        SCRIPT=BackSpaceGnome31-46.py STATUS=legacy
    fi
}

# True if version $1 is $2 or one of its updates ("51.2" matches "51").
version_in_series() {
    [[ $1 == "$2" || $1 == "$2".* ]]
}

is_validated_system() {
    local entry id version_id nautilus
    for entry in "${VALIDATED_SYSTEMS[@]}"; do
        read -r id version_id nautilus <<<"$entry"
        [[ $id == "$OS_ID" ]] || continue
        [[ $version_id == "*" || $version_id == "$OS_VERSION_ID" ]] || continue
        version_in_series "$NAUTILUS_VERSION" "$nautilus" && return 0
    done
    return 1
}

# Ubuntu's Nautilus package maps Backspace to the parent folder itself
# (ubuntu_backspace_behaviour.patch adds a "backspaceup" slot action).
nautilus_has_native_backspace() {
    local bin
    bin=$(command -v nautilus) || return 1
    grep -qa "backspaceup" -- "$bin" 2>/dev/null
}

status_text() {
    case $STATUS in
        tested)     echo "Tested" ;;
        compatible) echo "Compatible" ;;
        newer)     echo "Not tested: Nautilus $NAUTILUS_MAJOR is newer than $TESTED_NAUTILUS_MAX" ;;
        legacy)    echo "Legacy, not revalidated" ;;
    esac
}

# ---------------------------------------------------------- dependencies ---

# Fills MISSING (components) and reports each check.
check_dependencies() {
    MISSING=() LOADER_OUTDATED=0
    if [[ -n $PY_VERSION ]]; then ok "Python $PY_VERSION"; else fail "Python 3 not found"; MISSING+=(python); fi
    if [[ -n $GI_VERSION ]]; then ok "PyGObject $GI_VERSION"; else fail "PyGObject (gi) not available"; MISSING+=(gi); fi
    if (( GTK4_OK && GDK4_OK )); then
        ok "GTK 4 and Gdk 4 introspection"
    else
        fail "GTK 4 / Gdk 4 introspection not available"; MISSING+=(gtk)
    fi
    if has_api "$REQUIRED_API"; then
        ok "Nautilus API $REQUIRED_API"
    elif [[ -n $NAUTILUS_APIS ]]; then
        fail "Nautilus API $REQUIRED_API not found (available: $NAUTILUS_APIS)"
        die $EXIT_UNSUPPORTED "No script of this project supports the Nautilus API installed on this system."
    elif [[ -n $GI_VERSION ]]; then
        fail "Nautilus API $REQUIRED_API not found"; MISSING+=(api)
    else
        warn "Nautilus API not checked (PyGObject missing)"; MISSING+=(api)
    fi
    if (( LOADER_FOUND )); then
        if [[ -n $LOADER_VERSION ]] && ! version_ge "$LOADER_VERSION" "$MIN_LOADER"; then
            fail "nautilus-python $LOADER_VERSION is too old for Nautilus $NAUTILUS_MAJOR (needs $MIN_LOADER or newer)"
            LOADER_OUTDATED=1; MISSING+=(loader)
        else
            ok "nautilus-python ${LOADER_VERSION:-(version unknown)}"
        fi
    else
        fail "nautilus-python not installed"; MISSING+=(loader)
    fi
}

install_missing_packages() {
    local component pkg cand packages=() unavailable=()

    if [[ $FAMILY == unknown ]]; then
        err "Unknown distribution ($OS_NAME). Install the missing components with your package manager:"
        printf '      %s\n' "${MISSING[@]}" >&2
        exit $EXIT_UNSUPPORTED
    fi
    if ! command -v "$PKG_TOOL" >/dev/null 2>&1; then
        die $EXIT_UNSUPPORTED "Package manager '$PKG_TOOL' not found. Install the missing components manually."
    fi

    for component in "${MISSING[@]}"; do
        if ! pkg=$(resolve_pkg "$component"); then
            unavailable+=("${pkg:-$component}")
            continue
        fi
        if [[ $component == loader ]]; then
            cand=$(pkg_candidate_version "$pkg" || true)
            if [[ -n $cand ]] && ! version_ge "$cand" "$MIN_LOADER"; then
                err "The repositories offer $pkg $cand, but Nautilus $NAUTILUS_MAJOR needs nautilus-python $MIN_LOADER or newer."
                exit $EXIT_UNSUPPORTED
            fi
            if (( LOADER_OUTDATED )) && [[ -z $cand ]]; then
                unavailable+=("$pkg >= $MIN_LOADER")
                continue
            fi
        fi
        packages+=("$pkg")
    done

    if (( ${#unavailable[@]} )); then
        err "Required packages are not available from the enabled repositories:"
        printf '      %s\n' "${unavailable[@]}" >&2
        case $FAMILY in
            el)     info "On RHEL, Rocky Linux, AlmaLinux and CentOS Stream, nautilus-python is provided by EPEL."
                    info "Enable EPEL yourself (https://docs.fedoraproject.org/en-US/epel/) and run this installer again." ;;
            debian) info "On Ubuntu, python3-nautilus is in the 'universe' component. Enable it if needed and run this installer again." ;;
        esac
        info "This installer never enables repositories automatically."
        exit $EXIT_UNSUPPORTED
    fi

    local -a cmd
    case $PKG_TOOL in
        dnf)     cmd=(dnf install "${packages[@]}") ;;
        apt-get) cmd=(apt-get install "${packages[@]}") ;;
        pacman)  cmd=(pacman -S --needed "${packages[@]}") ;;
        zypper)  cmd=(zypper install "${packages[@]}") ;;
    esac

    step "Missing packages"
    info "Packages: ${packages[*]}"
    info "Command:  sudo ${cmd[*]}"
    if ! command -v sudo >/dev/null 2>&1; then
        err "sudo is not available. Run the command above as an administrator, then run this installer again."
        exit $EXIT_UNSUPPORTED
    fi
    if ! confirm "Install these packages now" y; then
        warn "Packages not installed."
        exit $EXIT_CANCELLED
    fi
    if ! run sudo "${cmd[@]}"; then
        die $EXIT_ERROR "Package installation failed."
    fi

    if (( DRY_RUN )); then
        info "[dry-run] Dependencies would be checked again after installation."
        return 0
    fi
    step "Checking dependencies again"
    probe_python
    detect_loader
    check_dependencies
    if (( ${#MISSING[@]} )); then
        die $EXIT_ERROR "Dependencies are still missing after installation: ${MISSING[*]}"
    fi
}

# --------------------------------------------------------- installations ---

scan_installations() {
    TARGET_STATE=absent EXTRA_PROJECT=() SYSTEM_PROJECT=() FOREIGN=()
    local f kind dir
    local -a files=()
    shopt -s nullglob

    if [[ -e $TARGET ]]; then
        kind=$(classify_file "$TARGET")
        if [[ $kind != project ]]; then
            TARGET_STATE=foreign
        elif [[ $(sha_of "$TARGET") == "$(sha_of "$SRC_DIR/$SCRIPT")" ]]; then
            TARGET_STATE=current
        else
            TARGET_STATE=project
        fi
    fi

    if [[ -d $USER_EXT_DIR ]]; then
        files=("$USER_EXT_DIR"/*.py)
        for f in "${files[@]}"; do
            [[ $f == "$TARGET" ]] && continue
            kind=$(classify_file "$f")
            case $kind in
                project)           EXTRA_PROJECT+=("$f") ;;
                foreign-backspace) FOREIGN+=("$f") ;;
            esac
        done
    fi

    while IFS= read -r dir; do
        [[ -d $dir && $dir != "$USER_EXT_DIR" ]] || continue
        files=("$dir"/*.py)
        for f in "${files[@]}"; do
            kind=$(classify_file "$f")
            case $kind in
                project)           SYSTEM_PROJECT+=("$f") ;;
                foreign-backspace) FOREIGN+=("$f") ;;
            esac
        done
    done < <(system_ext_dirs)
    shopt -u nullglob
}

backup_file() {
    local file=$1 dest="$BACKUP_ROOT/$STAMP"
    run mkdir -p -- "$dest"
    run touch -- "$BACKUP_ROOT/.nautilus-backspace-backups"
    run cp -p -- "$file" "$dest/"
    info "Backup: $dest/$(basename "$file")"
}

restart_nautilus() {
    if ! pgrep -u "$(id -u)" -x nautilus >/dev/null 2>&1; then
        info "Nautilus is not running. Open Files to use Backspace."
        return 0
    fi
    warn "Nautilus must be restarted to load the extension."
    info "Restarting closes all Files windows and may interrupt file operations in progress."
    if confirm "Restart Nautilus now" n; then
        run nautilus -q || true
        did "Stop Nautilus. Open Files again to use Backspace."
    else
        info "Restart it later with: nautilus -q"
    fi
}

# ------------------------------------------------------------------ main ---

main() {
    while (( $# )); do
        case $1 in
            -h|--help)    setup_colors; usage; exit 0 ;;
            -n|--dry-run) DRY_RUN=1 ;;
            *)            setup_colors; err "Unknown option: $1"; usage >&2; exit $EXIT_USAGE ;;
        esac
        shift
    done
    setup_colors

    printf '%s%s%s installer%s\n' "$C_GREEN" "$C_BOLD" "$PROJECT_NAME" "$C_RESET"
    info "$PROJECT_URL"
    (( DRY_RUN )) && warn "Dry run: no files will be changed and no packages installed."

    if [[ $(id -u) -eq 0 ]]; then
        die $EXIT_USAGE "Do not run this installer as root or with sudo. It installs for your user and asks for sudo only to install packages."
    fi

    step "System"
    detect_os
    detect_nautilus
    info "Distribution: $OS_NAME${FAMILY:+ ($FAMILY)}"
    info "GNOME Shell:  ${GNOME_VERSION:-not detected}"
    if [[ -z $NAUTILUS_VERSION ]]; then
        die $EXIT_UNSUPPORTED "Nautilus (GNOME Files) was not found. Install Nautilus first."
    fi
    info "Nautilus:     $NAUTILUS_VERSION"

    select_script
    if [[ -z $SCRIPT ]]; then
        die $EXIT_UNSUPPORTED "Nautilus $NAUTILUS_VERSION is not supported. This project requires Nautilus 43 or newer (GTK 4)."
    fi
    if [[ ! -f $SRC_DIR/$SCRIPT ]]; then
        die $EXIT_ERROR "$SCRIPT not found next to install.sh. Run the installer from the cloned repository or extracted release."
    fi
    info "Script:       $SCRIPT ($(status_text))"

    if nautilus_has_native_backspace; then
        warn "This Nautilus already opens the parent folder with Backspace (Ubuntu patch)."
        info "Ubuntu, and derivatives that keep Ubuntu's Nautilus, usually do not need this extension."
        info "Try Backspace in Files before installing."
        if ! confirm "Install anyway" n; then
            warn "Installation cancelled."
            exit $EXIT_CANCELLED
        fi
    fi

    step "Dependencies"
    probe_python
    detect_loader
    check_dependencies
    if (( ${#MISSING[@]} )); then
        install_missing_packages
    fi

    step "Existing installations"
    scan_installations
    case $TARGET_STATE in
        absent)  info "No previous installation in $USER_EXT_DIR" ;;
        current) ok "$TARGET_NAME is already this version" ;;
        project) info "Previous version found: $TARGET (will be backed up and updated)" ;;
        foreign)
            err "$TARGET exists but does not belong to $PROJECT_NAME."
            info "It was not modified. Rename or remove it yourself, then run this installer again."
            exit $EXIT_ERROR ;;
    esac

    local f
    if (( ${#EXTRA_PROJECT[@]} )); then
        warn "Other copies of this extension are installed and would make Backspace act twice:"
        printf '      %s\n' "${EXTRA_PROJECT[@]}"
        if ! confirm "Move them to the backup folder" y; then
            warn "Installation cancelled to avoid duplicate extensions."
            exit $EXIT_CANCELLED
        fi
    fi
    if (( ${#SYSTEM_PROJECT[@]} )); then
        warn "A system-wide copy of this extension exists. This installer does not modify system files:"
        printf '      %s\n' "${SYSTEM_PROJECT[@]}"
        info "Remove it as administrator, or Backspace may act twice."
    fi
    if (( ${#FOREIGN[@]} )); then
        warn "Other Backspace extensions were found. They will not be modified:"
        printf '      %s\n' "${FOREIGN[@]}"
        info "Two Backspace extensions loaded together may go up two folders at once."
    fi
    if (( ${#SYSTEM_PROJECT[@]} || ${#FOREIGN[@]} )); then
        confirm "Continue anyway" n || { warn "Installation cancelled."; exit $EXIT_CANCELLED; }
    fi

    if [[ $TARGET_STATE == current ]] && (( ${#EXTRA_PROJECT[@]} == 0 )); then
        ok "$PROJECT_NAME is already installed and up to date. Nothing to do."
        exit 0
    fi

    step "Install"
    info "Source: $SRC_DIR/$SCRIPT"
    info "Target: $TARGET"
    case $STATUS in
        legacy)
            warn "$SCRIPT is a legacy script. It has not been revalidated on Nautilus $NAUTILUS_VERSION." ;;
        newer)
            warn "Nautilus $NAUTILUS_VERSION has not been tested with $PROJECT_NAME yet." ;;
        compatible)
            info "Nautilus $NAUTILUS_VERSION and its API are supported. This distribution has not been tested directly." ;;
    esac
    if [[ $TARGET_STATE != current ]] && ! confirm "Install $SCRIPT" y; then
        warn "Installation cancelled."
        exit $EXIT_CANCELLED
    fi

    for f in "${EXTRA_PROJECT[@]}"; do
        backup_file "$f"
        run rm -f -- "$f"
        did "Remove duplicate: $f"
    done

    if [[ $TARGET_STATE != current ]]; then
        [[ $TARGET_STATE == project ]] && backup_file "$TARGET"
        run mkdir -p -- "$USER_EXT_DIR"
        TMP_FILE="$USER_EXT_DIR/.$TARGET_NAME.tmp.$$"
        run cp -- "$SRC_DIR/$SCRIPT" "$TMP_FILE"
        run chmod 0644 -- "$TMP_FILE"
        run mv -f -- "$TMP_FILE" "$TARGET"
        TMP_FILE=""
        if (( ! DRY_RUN )) && [[ $(sha_of "$TARGET") != "$(sha_of "$SRC_DIR/$SCRIPT")" ]]; then
            die $EXIT_ERROR "Verification failed: $TARGET does not match $SCRIPT."
        fi
        did "Install $SCRIPT as $TARGET"
    fi

    restart_nautilus
    (( DRY_RUN )) && ok "Dry run finished. Nothing was changed."
    return 0
}

main "$@"
