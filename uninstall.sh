#!/usr/bin/env bash
# Nautilus BackSpace uninstaller
# Created by linuxitos. MIT License, Copyright (c) 2023 Fernando Merino.
# https://github.com/jesusferm/Nautilus-BackSpace
#
# Removes only the files that belong to Nautilus BackSpace from the current
# user's Nautilus extension folder. Packages, system files and other
# extensions are never touched.
set -euo pipefail

readonly PROJECT_NAME="Nautilus BackSpace"
readonly PROJECT_URL="https://github.com/jesusferm/Nautilus-BackSpace"
readonly MARKER_RE='^# nautilus-backspace-script:'

# Keep identical to install.sh (checked by tests).
readonly KNOWN_HASHES=(
    "5ae33f6b828ed83b8a6b44c428d1c7791a90923d63a535337c7bffbc902a841b BackSpaceGnome31-46.py"
    "d712519279c8f5e97bb1496d3ecfb14f9f860a057020fd053f9e013feb0d283d BackSpaceGnome47.py"
    "819d75a38497d2801cdd608342de1f04d177f5db67648953b6a63b94c9adf775 BackSpaceGnome49.py"
    "5a1563edec8c6206966f1d6ed725dc5888506059888ede5a769de6f5565ed782 BackSpaceGnome49.py"
    "93d2b4dd6c0380ad36a56d6fa4952c387382217893afeb261cacaa99fd8e3366 BackSpaceGnome50.py"
    "67e0c9d6811f046c5def91bb53b97400bcc262aa8def898ed74ec2429f310cb1 BackSpaceGnome50.py"
    "4db358fceff8959c559429d6db1e3fdd30faa2d4eec6f14837726aca05d890a0 BackSpaceGnome50-filechooser-experimental"
)

readonly EXIT_ERROR=1 EXIT_USAGE=2 EXIT_CANCELLED=4

DATA_HOME="${XDG_DATA_HOME:-$HOME/.local/share}"
USER_EXT_DIR="$DATA_HOME/nautilus-python/extensions"
STATE_DIR="$DATA_HOME/nautilus-backspace"
BACKUP_ROOT="$STATE_DIR/backups"
BACKUP_MARKER="$BACKUP_ROOT/.nautilus-backspace-backups"
STAMP="$(date +%Y%m%d-%H%M%S)-$$"
DRY_RUN=0
REMOVE_BACKUPS=0

setup_colors() {
    C_GREEN="" C_BOLD="" C_YELLOW="" C_RED="" C_DIM="" C_RESET=""
    if [[ -z "${NO_COLOR:-}" && -t 1 && "${TERM:-dumb}" != "dumb" ]]; then
        case "${COLORTERM:-}" in
            truecolor|24bit) C_GREEN=$'\e[38;2;51;199;72m' ;;   # #33c748
            *)               C_GREEN=$'\e[38;5;71m' ;;
        esac
        C_BOLD=$'\e[1m' C_YELLOW=$'\e[33m' C_RED=$'\e[31m' C_DIM=$'\e[2m' C_RESET=$'\e[0m'
    fi
}

step()  { printf '\n%s%s==> %s%s\n' "$C_GREEN" "$C_BOLD" "$*" "$C_RESET"; }
info()  { printf '    %s\n' "$*"; }
ok()    { printf '%s[ OK ]%s %s\n' "$C_GREEN" "$C_RESET" "$*"; }
warn()  { printf '%s[WARN]%s %s\n' "$C_YELLOW" "$C_RESET" "$*"; }
err()   { printf '%s[ERROR]%s %s\n' "$C_RED" "$C_RESET" "$*" >&2; }
die()   { local code=$1; shift; err "$*"; exit "$code"; }
# Success message for an action, worded conditionally in dry-run mode.
did()   { if (( DRY_RUN )); then info "Would: $*"; else ok "$*"; fi; }

usage() {
    cat <<EOF
$PROJECT_NAME uninstaller

Usage: ./uninstall.sh [--dry-run] [--remove-backups] [--help]

Removes the files of $PROJECT_NAME from:
  $USER_EXT_DIR

A file is removed only when it belongs to this project: it carries the
project marker or matches a version published by this project. A backup copy
is kept in $BACKUP_ROOT before removal. Other extensions, packages and system
files are never touched.

Options:
  -n, --dry-run        Show what would be done. Changes nothing.
      --remove-backups Also delete the backup folder created by the installer.
  -h, --help           Show this help.

Environment:
  NO_COLOR=1           Disable colored output.

Exit status: 0 success or nothing to remove, 1 error, 2 usage error,
4 cancelled by the user.
EOF
}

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

run() {
    if (( DRY_RUN )); then
        printf '%s[dry-run]%s' "$C_DIM" "$C_RESET"
        printf ' %q' "$@"
        printf '\n'
    else
        "$@"
    fi
}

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

# Prints a description and succeeds only for files of this project.
describe_project_file() {
    local file=$1 name
    if name=$(known_hash_name "$(sha_of "$file")"); then
        printf '%s\n' "$name"
    elif grep -qE "$MARKER_RE" -- "$file" 2>/dev/null; then
        name=$(sed -n 's/^# nautilus-backspace-script: *//p' "$file" | head -n1)
        printf '%s, locally modified\n' "${name:-unknown version}"
    else
        return 1
    fi
}

is_foreign_backspace() {
    grep -qE "KEY_BackSpace|[\"']BackSpace[\"']" -- "$1" 2>/dev/null
}

system_ext_dirs() {
    local dirs entry
    IFS=: read -r -a dirs <<<"${XDG_DATA_DIRS:-/usr/local/share:/usr/share}"
    for entry in "${dirs[@]}"; do
        [[ -n $entry ]] && printf '%s\n' "$entry/nautilus-python/extensions"
    done
}

restart_nautilus() {
    if ! pgrep -u "$(id -u)" -x nautilus >/dev/null 2>&1; then
        return 0
    fi
    warn "Nautilus keeps the extension loaded until it is restarted."
    info "Restarting closes all Files windows and may interrupt file operations in progress."
    if confirm "Restart Nautilus now" n; then
        run nautilus -q || true
        did "Stop Nautilus. Open Files again."
    else
        info "Restart it later with: nautilus -q"
    fi
}

remove_backups() {
    step "Backups"
    if [[ ! -d $BACKUP_ROOT ]]; then
        info "No backup folder found."
        return 0
    fi
    # Only delete a folder created by the installer.
    if [[ ! -e $BACKUP_MARKER || $BACKUP_ROOT != */nautilus-backspace/backups ]]; then
        err "$BACKUP_ROOT was not created by this project's installer. Not removed."
        return 1
    fi
    info "Backup folder: $BACKUP_ROOT"
    if confirm "Delete the backup folder" n; then
        run rm -rf -- "$BACKUP_ROOT"
        if (( ! DRY_RUN )); then
            rmdir -- "$STATE_DIR" 2>/dev/null || true
        fi
        did "Delete backups."
    else
        info "Backups kept."
    fi
}

main() {
    while (( $# )); do
        case $1 in
            -h|--help)        setup_colors; usage; exit 0 ;;
            -n|--dry-run)     DRY_RUN=1 ;;
            --remove-backups) REMOVE_BACKUPS=1 ;;
            *)                setup_colors; err "Unknown option: $1"; usage >&2; exit $EXIT_USAGE ;;
        esac
        shift
    done
    setup_colors

    printf '%s%s%s uninstaller%s\n' "$C_GREEN" "$C_BOLD" "$PROJECT_NAME" "$C_RESET"
    info "$PROJECT_URL"
    (( DRY_RUN )) && warn "Dry run: nothing will be changed."

    if [[ $(id -u) -eq 0 ]]; then
        die $EXIT_USAGE "Do not run this uninstaller as root or with sudo. It only removes files from your user folder."
    fi

    step "Searching"
    local -a ours=() labels=() system=() foreign=() files=()
    local f label dir
    shopt -s nullglob
    if [[ -d $USER_EXT_DIR ]]; then
        files=("$USER_EXT_DIR"/*.py)
        for f in "${files[@]}"; do
            if label=$(describe_project_file "$f"); then
                ours+=("$f"); labels+=("$label")
            elif is_foreign_backspace "$f"; then
                foreign+=("$f")
            fi
        done
    fi
    while IFS= read -r dir; do
        [[ -d $dir && $dir != "$USER_EXT_DIR" ]] || continue
        files=("$dir"/*.py)
        for f in "${files[@]}"; do
            if describe_project_file "$f" >/dev/null; then
                system+=("$f")
            fi
        done
    done < <(system_ext_dirs)
    shopt -u nullglob

    if (( ${#foreign[@]} )); then
        info "Other Backspace extensions found. They do not belong to this project and will not be touched:"
        printf '      %s\n' "${foreign[@]}"
    fi
    if (( ${#system[@]} )); then
        warn "System-wide copies found. This uninstaller does not modify system files:"
        printf '      %s\n' "${system[@]}"
        info "Remove them as administrator if you installed them manually."
    fi

    local removed=0 i
    if (( ${#ours[@]} == 0 )); then
        ok "No $PROJECT_NAME files found in $USER_EXT_DIR. Nothing to remove."
    else
        step "Remove"
        for i in "${!ours[@]}"; do
            info "${ours[$i]}  (${labels[$i]})"
        done
        info "A backup copy will be kept in $BACKUP_ROOT/$STAMP"
        if ! confirm "Remove these files" y; then
            warn "Uninstall cancelled. Nothing was removed."
            exit $EXIT_CANCELLED
        fi
        run mkdir -p -- "$BACKUP_ROOT/$STAMP"
        run touch -- "$BACKUP_MARKER"
        for f in "${ours[@]}"; do
            run cp -p -- "$f" "$BACKUP_ROOT/$STAMP/"
            run rm -f -- "$f"
            did "Remove $f"
            removed=1
        done
    fi

    local status=0
    if (( REMOVE_BACKUPS )); then
        remove_backups || status=$EXIT_ERROR
    fi

    if (( removed )); then
        restart_nautilus
    fi
    (( DRY_RUN )) && ok "Dry run finished. Nothing was changed."
    return $status
}

main "$@"
