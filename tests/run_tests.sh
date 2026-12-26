#!/usr/bin/env bash
# Runs every automated test of Nautilus BackSpace.
# None of them installs anything or touches the active Nautilus installation.
# Exit status is non-zero if any check fails, also when piped (pipefail).
set -uo pipefail

cd "$(dirname "${BASH_SOURCE[0]}")/.." || exit 1
export PYTHONDONTWRITEBYTECODE=1
failed=0

check() {
    local name=$1; shift
    printf '\n=== %s\n' "$name"
    if "$@"; then
        printf '=== %s: PASS\n' "$name"
    else
        printf '=== %s: FAIL\n' "$name"
        failed=1
    fi
}

check "bash -n install.sh"   bash -n install.sh
check "bash -n uninstall.sh" bash -n uninstall.sh
check "py_compile BackSpaceGnome50.py" python3 -c \
    'import ast, sys; ast.parse(open("BackSpaceGnome50.py").read())'

if command -v shellcheck >/dev/null 2>&1; then
    check "shellcheck" shellcheck install.sh uninstall.sh tests/run_tests.sh
else
    printf '\n=== shellcheck: SKIPPED (not installed)\n'
fi

check "extension tests" python3 tests/test_backspace.py
check "file chooser tests" python3 tests/test_filechooser.py
check "installer tests" python3 tests/test_installers.py

if (( failed )); then
    printf '\nRESULT: FAIL\n'
    exit 1
fi
printf '\nRESULT: PASS\n'
