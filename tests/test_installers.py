#!/usr/bin/env python3
"""Automated tests for install.sh and uninstall.sh.

Every test runs the real scripts inside a temporary directory with:
  * HOME, XDG_DATA_HOME and XDG_DATA_DIRS pointing into the temporary tree;
  * an isolated PATH holding only basic utilities and simulated commands
    (nautilus, gnome-shell, python3, sudo, rpm, dnf, dpkg-query, apt-cache,
    apt-get, pacman, zypper, pgrep).

The real sudo, package managers and Nautilus are therefore unreachable, and
the active Nautilus installation of the machine is never touched.

Run from anywhere:
    python3 tests/test_installers.py
"""
import hashlib
import os
import pty
import select
import shutil
import subprocess
import sys
import tempfile
import textwrap
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
INSTALL = REPO / "install.sh"
UNINSTALL = REPO / "uninstall.sh"
BASH = shutil.which("bash")

REAL_TOOLS = (
    "bash", "sed", "grep", "awk", "sort", "head", "tail", "cut", "tr",
    "sha256sum", "cp", "mv", "rm", "mkdir", "touch", "chmod", "date", "cat",
    "dirname", "basename", "id", "rmdir", "ls", "env", "readlink",
)

# SHA-256 of experimental/BackSpaceGnome50-filechooser.py, the test build that
# was distributed for the file chooser validation (phase G2, never committed).
EXPERIMENTAL_G2_SHA256 = "4db358fceff8959c559429d6db1e3fdd30faa2d4eec6f14837726aca05d890a0"
EXPERIMENTAL_MARKER = "# nautilus-backspace-script: BackSpaceGnome50-filechooser-experimental\n"

FOREIGN_BACKSPACE = textwrap.dedent("""\
    # Some other Backspace extension
    from gi.repository import Gdk
    def on_key(keyval):
        return keyval == Gdk.KEY_BackSpace
""")
OTHER_EXTENSION = "# open-vscode.py\nprint('unrelated extension')\n"

STUBS = {
    "nautilus": r'''
        case "${1:-}" in
          --version) echo "--version" >> "$FAKE/nautilus-version.log"
                     echo "** Message: Connecting to Tracker3" >&2
                     [ -f "$FAKE/nautilus_version" ] && echo "GNOME nautilus $(cat "$FAKE/nautilus_version")" ;;
          -q) echo "-q" >> "$FAKE/nautilus.log" ;;
        esac''',
    "gnome-shell": r'''
        [ -f "$FAKE/gnome_version" ] && echo "GNOME Shell $(cat "$FAKE/gnome_version")"''',
    "python3": r'''
        [ -f "$FAKE/probe" ] && cat "$FAKE/probe"; exit 0''',
    "pgrep": r'''
        [ -f "$FAKE/running" ]''',
    "sudo": r'''
        echo "$*" >> "$FAKE/sudo.log"; exec "$@"''',
    "rpm": r'''
        pkg="${@: -1}"
        if [ -f "$FAKE/installed/$pkg" ]; then cat "$FAKE/installed/$pkg"; else echo "package $pkg is not installed"; exit 1; fi''',
    "dpkg-query": r'''
        pkg="${@: -1}"
        [ -f "$FAKE/installed/$pkg" ] || exit 1
        echo "installed $(cat "$FAKE/installed/$pkg")"''',
    "pacman": r'''
        case "$1" in
          -Q) [ -f "$FAKE/installed/$2" ] || exit 1; echo "$2 $(cat "$FAKE/installed/$2")" ;;
          -Si) [ -f "$FAKE/available/$2" ] || exit 1; echo "Version         : $(cat "$FAKE/available/$2")" ;;
          -S) shift; [ "$1" = --needed ] && shift; fake_install "$@" ;;
        esac''',
    "dnf": r'''
        case "$*" in
          *repoquery*) pkg="${@: -1}"; [ -f "$FAKE/available/$pkg" ] && cat "$FAKE/available/$pkg"; exit 0 ;;
          install*) shift; fake_install "$@" ;;
        esac''',
    "apt-cache": r'''
        pkg="${@: -1}"
        echo "$pkg:"
        if [ -f "$FAKE/available/$pkg" ]; then echo "  Candidate: $(cat "$FAKE/available/$pkg")"; else echo "  Candidate: (none)"; fi''',
    "apt-get": r'''
        [ "$1" = install ] && { shift; fake_install "$@"; }''',
    "zypper": r'''
        case "$*" in
          *info*) pkg="${@: -1}"; [ -f "$FAKE/available/$pkg" ] && echo "Version        : $(cat "$FAKE/available/$pkg")"; exit 0 ;;
          install*) shift; fake_install "$@" ;;
        esac''',
}

STUB_HEADER = r'''#!/usr/bin/env bash
fake_install() {
  [ -f "$FAKE/install_fails" ] && exit 1
  for p in "$@"; do
    echo "$p" >> "$FAKE/installed.log"
    [ -f "$FAKE/available/$p" ] && cp "$FAKE/available/$p" "$FAKE/installed/$p"
  done
  [ -f "$FAKE/probe.after" ] && mv "$FAKE/probe.after" "$FAKE/probe"
  exit 0
}
'''

FULL_PROBE = {"python": "3.14.3", "gi": "3.58.1", "gtk4": "ok", "gdk4": "ok",
              "nautilus": "4.1"}


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def git_blob(rev_path):
    return subprocess.run(["git", "-C", str(REPO), "show", rev_path],
                          capture_output=True, check=True).stdout


def os_release(**fields):
    return "".join(f'{k}="{v}"\n' for k, v in fields.items())


FEDORA45 = os_release(ID="fedora", VERSION_ID="45", PRETTY_NAME="Fedora Linux 45")


class Sandbox:
    def __init__(self, root):
        self.root = Path(root)
        self.home = self.root / "home"
        self.data = self.home / ".local" / "share"
        self.ext = self.data / "nautilus-python" / "extensions"
        self.backups = self.data / "nautilus-backspace" / "backups"
        self.sysdata = self.root / "sysdata"
        self.sysext = self.sysdata / "nautilus-python" / "extensions"
        self.libext = self.root / "lib-nautilus-ext"
        self.fake = self.root / "fake"
        self.bin = self.root / "bin"
        self.stubs = self.root / "stubs"
        for d in (self.home, self.sysdata, self.libext, self.fake / "installed",
                  self.fake / "available", self.bin, self.stubs):
            d.mkdir(parents=True, exist_ok=True)
        for tool in REAL_TOOLS:
            real = shutil.which(tool)
            if real:
                (self.bin / tool).symlink_to(real)
        for name, body in STUBS.items():
            stub = self.stubs / name
            stub.write_text(STUB_HEADER + textwrap.dedent(body) + "\n")
            stub.chmod(0o755)
        self.osr = self.root / "os-release"

    def configure(self, osr=FEDORA45, nautilus="51.2", gnome="51.2",
                  probe=None, installed=None, available=None, running=False,
                  loader_so=False, native_backspace=False):
        self.osr.write_text(osr)
        if native_backspace:   # Ubuntu's patched Nautilus has a "backspaceup" action
            with (self.stubs / "nautilus").open("a") as stub:
                stub.write("# slot.backspaceup\n")
        self._write("nautilus_version", nautilus)
        if nautilus is not None:   # package database entry for "nautilus"
            (self.fake / "installed" / "nautilus").write_text(nautilus + "\n")
        self._write("gnome_version", gnome)
        self.set_probe(FULL_PROBE if probe is None else probe)
        for pkg, ver in (installed if installed is not None
                         else {"nautilus-python": "4.1.0"}).items():
            (self.fake / "installed" / pkg).write_text(ver + "\n")
        for pkg, ver in (available or {}).items():
            (self.fake / "available" / pkg).write_text(ver + "\n")
        if running:
            (self.fake / "running").touch()
        if loader_so:
            (self.libext / "libnautilus-python.so").touch()

    def _write(self, name, value):
        path = self.fake / name
        if value is None:
            path.unlink(missing_ok=True)
        else:
            path.write_text(value + "\n")

    def set_probe(self, probe, name="probe"):
        (self.fake / name).write_text(
            "".join(f"{k}={v}\n" for k, v in probe.items()))

    def env(self, **extra):
        env = {
            "HOME": str(self.home),
            "XDG_DATA_HOME": str(self.data),
            "XDG_DATA_DIRS": str(self.sysdata),
            "PATH": f"{self.stubs}:{self.bin}",
            "FAKE": str(self.fake),
            "NBS_OS_RELEASE": str(self.osr),
            "NBS_NAUTILUS_EXT_DIRS": str(self.libext),
            "LANG": "C.UTF-8",
            "TERM": "xterm-256color",
        }
        env.update(extra)
        return env

    def run(self, script, *args, stdin="", **extra_env):
        return subprocess.run([BASH, str(script), *args], input=stdin,
                              capture_output=True, text=True,
                              env=self.env(**extra_env), timeout=60)

    def snapshot(self):
        """Hashes of every file outside the simulated tool state."""
        out = {}
        for path in sorted(self.root.rglob("*")):
            rel = path.relative_to(self.root)
            if rel.parts[0] in ("fake", "bin", "stubs"):
                continue
            out[str(rel)] = sha(path) if path.is_file() else "<dir>"
        return out

    def log(self, name):
        path = self.fake / name
        return path.read_text() if path.exists() else ""

    def backup_files(self):
        if not self.backups.exists():
            return []
        return sorted(p for p in self.backups.rglob("*.py"))


class Base(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory(prefix="nbs-test-")
        self.sb = Sandbox(self._tmp.name)

    def tearDown(self):
        self._tmp.cleanup()

    def assertExit(self, proc, code):
        self.assertEqual(proc.returncode, code,
                         f"exit {proc.returncode}\nSTDOUT:\n{proc.stdout}\nSTDERR:\n{proc.stderr}")

    def put(self, directory, name, content):
        directory.mkdir(parents=True, exist_ok=True)
        path = directory / name
        if isinstance(content, bytes):
            path.write_bytes(content)
        else:
            path.write_text(content)
        return path


class StaticChecks(unittest.TestCase):

    def test_bash_syntax(self):
        for script in (INSTALL, UNINSTALL):
            with self.subTest(script=script.name):
                subprocess.run([BASH, "-n", str(script)], check=True)

    def _hashes(self, script):
        lines, inside = [], False
        for line in script.read_text().splitlines():
            if line.startswith("readonly KNOWN_HASHES=("):
                inside = True
            elif inside and line.strip() == ")":
                break
            elif inside:
                lines.append(line.strip().strip('"'))
        return lines

    def test_known_hashes_identical_in_both_scripts(self):
        self.assertEqual(self._hashes(INSTALL), self._hashes(UNINSTALL))

    def test_known_hashes_match_published_files(self):
        table = {entry.split(" ", 1)[0]: entry.split(" ", 1)[1]
                 for entry in self._hashes(INSTALL)}
        for name in ("BackSpaceGnome31-46.py", "BackSpaceGnome47.py",
                     "BackSpaceGnome49.py", "BackSpaceGnome50.py"):
            with self.subTest(file=name):
                self.assertEqual(table.get(sha(REPO / name)), name)
        # The 2022 BackSpace.py has the same content as BackSpaceGnome31-46.py.
        first = hashlib.sha256(git_blob("dea570f:BackSpace.py")).hexdigest()
        self.assertEqual(table.get(first), "BackSpaceGnome31-46.py")
        # The first published BackSpaceGnome50.py (b4eefad) is still recognised.
        first50 = hashlib.sha256(git_blob("b4eefad:BackSpaceGnome50.py")).hexdigest()
        self.assertEqual(table.get(first50), "BackSpaceGnome50.py")
        # The experimental file chooser build handed out for testing (phase G2).
        self.assertEqual(table.get(EXPERIMENTAL_G2_SHA256),
                         "BackSpaceGnome50-filechooser-experimental")
        # First GNOME 49 release (b445bdf) is still recognised.
        old49 = hashlib.sha256(git_blob("b445bdf:BackSpaceGnome49.py")).hexdigest()
        self.assertEqual(table.get(old49), "BackSpaceGnome49.py")
        # An empty file must never be treated as ours.
        self.assertNotIn(hashlib.sha256(b"").hexdigest(), table)

    def test_legacy_scripts_unchanged(self):
        for name in ("BackSpaceGnome31-46.py", "BackSpaceGnome47.py",
                     "BackSpaceGnome49.py"):
            with self.subTest(file=name):
                self.assertEqual((REPO / name).read_bytes(),
                                 git_blob(f"HEAD:{name}"))


class InstallTests(Base):

    def test_help(self):
        proc = self.sb.run(INSTALL, "--help")
        self.assertExit(proc, 0)
        self.assertIn("--dry-run", proc.stdout)

    def test_unknown_option(self):
        self.sb.configure()
        self.assertExit(self.sb.run(INSTALL, "--bogus"), 2)

    def test_fresh_install_fedora45(self):
        self.sb.configure()
        proc = self.sb.run(INSTALL, stdin="y\n")
        self.assertExit(proc, 0)
        # The sandbox default (Fedora 45, Nautilus 51.2) is a validated environment.
        self.assertIn("BackSpaceGnome50.py (Tested)", proc.stdout)
        self.assertNotIn("has not completed functional testing", proc.stdout)
        self.assertEqual(sha(self.sb.ext / "BackspaceBack.py"),
                         sha(REPO / "BackSpaceGnome50.py"))
        self.assertEqual(sorted(p.name for p in self.sb.ext.iterdir()),
                         ["BackspaceBack.py"])
        self.assertEqual(self.sb.log("sudo.log"), "")

    def test_reinstall_is_idempotent(self):
        self.sb.configure()
        self.assertExit(self.sb.run(INSTALL, stdin="y\n"), 0)
        before = self.sb.snapshot()
        proc = self.sb.run(INSTALL, stdin="")
        self.assertExit(proc, 0)
        self.assertIn("up to date", proc.stdout)
        self.assertEqual(self.sb.snapshot(), before)
        self.assertEqual(self.sb.backup_files(), [])

    def test_cancel_install(self):
        self.sb.configure()
        proc = self.sb.run(INSTALL, stdin="n\n")
        self.assertExit(proc, 4)
        self.assertFalse((self.sb.ext / "BackspaceBack.py").exists())

    def test_eof_means_no(self):
        self.sb.configure()
        self.assertExit(self.sb.run(INSTALL, stdin=""), 4)
        self.assertFalse((self.sb.ext / "BackspaceBack.py").exists())

    def test_update_from_legacy_creates_backup(self):
        self.sb.configure()
        old = git_blob("b445bdf:BackSpaceGnome49.py")
        self.put(self.sb.ext, "BackspaceBack.py", old)
        proc = self.sb.run(INSTALL, stdin="y\n")
        self.assertExit(proc, 0)
        self.assertEqual(sha(self.sb.ext / "BackspaceBack.py"),
                         sha(REPO / "BackSpaceGnome50.py"))
        backups = self.sb.backup_files()
        self.assertEqual(len(backups), 1)
        self.assertEqual(backups[0].read_bytes(), old)
        self.assertNotIn(self.sb.ext, backups[0].parents)
        self.assertTrue((self.sb.backups / ".nautilus-backspace-backups").exists())

    def test_foreign_target_is_never_overwritten(self):
        self.sb.configure()
        foreign = self.put(self.sb.ext, "BackspaceBack.py",
                           "# riclc BackspaceBack\napp.set_accels_for_action('win.up', ['BackSpace'])\n")
        before = sha(foreign)
        proc = self.sb.run(INSTALL, stdin="y\ny\ny\n")
        self.assertExit(proc, 1)
        self.assertIn("does not belong", proc.stderr)
        self.assertEqual(sha(foreign), before)
        self.assertEqual(self.sb.backup_files(), [])

    def test_modified_marker_file_is_updated_with_backup(self):
        self.sb.configure()
        text = (REPO / "BackSpaceGnome50.py").read_text() + "# local edit\n"
        self.put(self.sb.ext, "BackspaceBack.py", text)
        self.assertExit(self.sb.run(INSTALL, stdin="y\n"), 0)
        self.assertEqual(self.sb.backup_files()[0].read_text(), text)

    def test_update_from_experimental_copy(self):
        # Experimental copies carry the project marker, so they are replaced
        # (with a backup) instead of being treated as a third-party file.
        self.sb.configure()
        experimental = "#!/usr/bin/env python\n" + EXPERIMENTAL_MARKER + "print('experimental')\n"
        self.put(self.sb.ext, "BackspaceBack.py", experimental)
        proc = self.sb.run(INSTALL, stdin="y\n")
        self.assertExit(proc, 0)
        self.assertIn("Previous version found", proc.stdout)
        self.assertEqual(sha(self.sb.ext / "BackspaceBack.py"), sha(REPO / "BackSpaceGnome50.py"))
        self.assertEqual(self.sb.backup_files()[0].read_text(), experimental)

    def test_experimental_copy_under_another_name_is_a_duplicate(self):
        self.sb.configure()
        dup = self.put(self.sb.ext, "BackSpaceGnome50-filechooser.py",
                       "#!/usr/bin/env python\n" + EXPERIMENTAL_MARKER)
        self.assertExit(self.sb.run(INSTALL, stdin="y\ny\n"), 0)
        self.assertFalse(dup.exists())
        self.assertTrue((self.sb.ext / "BackspaceBack.py").exists())

    def test_duplicate_project_copy_is_moved_to_backup(self):
        self.sb.configure()
        dup = self.put(self.sb.ext, "BackSpaceGnome49.py",
                       (REPO / "BackSpaceGnome49.py").read_bytes())
        other = self.put(self.sb.ext, "open-vscode.py", OTHER_EXTENSION)
        proc = self.sb.run(INSTALL, stdin="y\ny\n")
        self.assertExit(proc, 0)
        self.assertFalse(dup.exists())
        self.assertTrue(other.exists())
        self.assertEqual([p.name for p in self.sb.backup_files()],
                         ["BackSpaceGnome49.py"])

    def test_duplicate_declined_cancels(self):
        self.sb.configure()
        dup = self.put(self.sb.ext, "BackSpaceGnome49.py",
                       (REPO / "BackSpaceGnome49.py").read_bytes())
        before = self.sb.snapshot()
        self.assertExit(self.sb.run(INSTALL, stdin="n\n"), 4)
        self.assertTrue(dup.exists())
        self.assertEqual(self.sb.snapshot(), before)

    def test_duplicate_only_with_current_target(self):
        self.sb.configure()
        self.assertExit(self.sb.run(INSTALL, stdin="y\n"), 0)
        dup = self.put(self.sb.ext, "BackSpaceGnome47.py",
                       (REPO / "BackSpaceGnome47.py").read_bytes())
        self.assertExit(self.sb.run(INSTALL, stdin="y\n"), 0)
        self.assertFalse(dup.exists())

    def test_foreign_backspace_extension_is_reported_not_touched(self):
        self.sb.configure()
        foreign = self.put(self.sb.ext, "backspace-nav.py", FOREIGN_BACKSPACE)
        proc = self.sb.run(INSTALL, stdin="n\n")
        self.assertExit(proc, 4)
        self.assertIn("backspace-nav.py", proc.stdout)
        self.assertEqual(foreign.read_text(), FOREIGN_BACKSPACE)
        proc = self.sb.run(INSTALL, stdin="y\ny\n")
        self.assertExit(proc, 0)
        self.assertEqual(foreign.read_text(), FOREIGN_BACKSPACE)
        self.assertTrue((self.sb.ext / "BackspaceBack.py").exists())

    def test_system_copy_is_reported_not_touched(self):
        self.sb.configure()
        sysfile = self.put(self.sb.sysext, "BackspaceBack.py",
                           (REPO / "BackSpaceGnome47.py").read_bytes())
        proc = self.sb.run(INSTALL, stdin="y\ny\n")
        self.assertExit(proc, 0)
        self.assertIn("system-wide copy", proc.stdout)
        self.assertTrue(sysfile.exists())

    def test_dry_run_changes_nothing(self):
        self.sb.configure(installed={}, available={"nautilus-python": "4.1.0"})
        self.put(self.sb.ext, "BackspaceBack.py",
                 git_blob("b445bdf:BackSpaceGnome49.py"))
        self.put(self.sb.ext, "BackSpaceGnome47.py",
                 (REPO / "BackSpaceGnome47.py").read_bytes())
        before = self.sb.snapshot()
        proc = self.sb.run(INSTALL, "--dry-run", stdin="", )
        self.assertExit(proc, 0)
        self.assertIn("[dry-run]", proc.stdout)
        self.assertIn("sudo dnf install nautilus-python", proc.stdout)
        self.assertEqual(self.sb.snapshot(), before)
        self.assertEqual(self.sb.log("sudo.log"), "")
        self.assertEqual(self.sb.log("installed.log"), "")
        self.assertFalse(self.sb.backups.exists())

    def test_dry_run_fresh_creates_no_directories(self):
        self.sb.configure(running=True)
        before = self.sb.snapshot()
        self.assertExit(self.sb.run(INSTALL, "-n"), 0)
        self.assertEqual(self.sb.snapshot(), before)
        self.assertFalse(self.sb.ext.exists())
        self.assertEqual(self.sb.log("nautilus.log"), "")

    def test_installs_missing_packages_after_confirmation(self):
        self.sb.configure(installed={}, available={"nautilus-python": "4.1.0"})
        proc = self.sb.run(INSTALL, stdin="y\ny\n")
        self.assertExit(proc, 0)
        self.assertEqual(self.sb.log("sudo.log").strip(), "dnf install nautilus-python")
        self.assertIn("Checking dependencies again", proc.stdout)
        self.assertTrue((self.sb.ext / "BackspaceBack.py").exists())

    def test_package_installation_declined(self):
        self.sb.configure(installed={}, available={"nautilus-python": "4.1.0"})
        proc = self.sb.run(INSTALL, stdin="n\n")
        self.assertExit(proc, 4)
        self.assertEqual(self.sb.log("sudo.log"), "")
        self.assertFalse(self.sb.ext.exists())

    def test_dependencies_verified_after_installation(self):
        probe = dict(FULL_PROBE, gtk4="missing")
        self.sb.configure(probe=probe, available={"gtk4": "4.24.2"})
        proc = self.sb.run(INSTALL, stdin="y\ny\n")   # probe stays broken
        self.assertExit(proc, 1)
        self.assertIn("still missing", proc.stderr)
        self.assertFalse(self.sb.ext.exists())

    def test_dependencies_fixed_by_installation(self):
        probe = dict(FULL_PROBE, gtk4="missing")
        self.sb.configure(probe=probe, available={"gtk4": "4.24.2"})
        self.sb.set_probe(FULL_PROBE, name="probe.after")
        proc = self.sb.run(INSTALL, stdin="y\ny\n")
        self.assertExit(proc, 0)
        self.assertIn("dnf install gtk4", self.sb.log("sudo.log"))

    def test_package_manager_failure(self):
        self.sb.configure(installed={}, available={"nautilus-python": "4.1.0"})
        (self.sb.fake / "install_fails").touch()
        proc = self.sb.run(INSTALL, stdin="y\n")
        self.assertExit(proc, 1)
        self.assertIn("Package installation failed", proc.stderr)

    def test_refuses_root(self):
        unshare = shutil.which("unshare")
        if not unshare:
            self.skipTest("unshare not available")
        check = subprocess.run([unshare, "-r", "true"], capture_output=True)
        if check.returncode != 0:
            self.skipTest("user namespaces not available")
        self.sb.configure()
        for script in (INSTALL, UNINSTALL):
            with self.subTest(script=script.name):
                proc = subprocess.run([unshare, "-r", BASH, str(script)],
                                      input="y\n", capture_output=True, text=True,
                                      env=self.sb.env(), timeout=60)
                self.assertExit(proc, 2)
                self.assertIn("root", proc.stderr)
        self.assertFalse(self.sb.ext.exists())

    def test_restart_only_after_confirmation(self):
        self.sb.configure(running=True)
        self.assertExit(self.sb.run(INSTALL, stdin="y\nn\n"), 0)
        self.assertEqual(self.sb.log("nautilus.log"), "")
        self.sb.run(UNINSTALL, stdin="y\nn\n")
        self.assertExit(self.sb.run(INSTALL, stdin="y\ny\n"), 0)
        self.assertEqual(self.sb.log("nautilus.log").strip(), "-q")

    def test_missing_sources(self):
        self.sb.configure()
        copy = Path(self._tmp.name) / "release"
        copy.mkdir()
        shutil.copy(INSTALL, copy / "install.sh")
        proc = self.sb.run(copy / "install.sh", stdin="y\n")
        self.assertExit(proc, 1)
        self.assertIn("not found next to install.sh", proc.stderr)


class SelectionTests(Base):

    CASES = [
        # (os-release, nautilus, api, loader pkg, loader version, script, status)
        (os_release(ID="ubuntu", ID_LIKE="debian", VERSION_ID="24.04"), "46.4", "4.0",
         "python3-nautilus", "4.0", "BackSpaceGnome31-46.py", "Legacy"),
        (os_release(ID="opensuse-leap", ID_LIKE="suse opensuse", VERSION_ID="15.6"), "45.2.1", "4.0",
         "python3-nautilus", "4.0", "BackSpaceGnome31-46.py", "Legacy"),
        (os_release(ID="debian", VERSION_ID="13"), "48.3", "4.0",
         "python3-nautilus", "4.0.1", "BackSpaceGnome47.py", "Legacy"),
        (os_release(ID="rocky", ID_LIKE="rhel centos fedora", VERSION_ID="10.3"), "47.6", "4.0",
         "nautilus-python", "4.0.1", "BackSpaceGnome47.py", "Legacy"),
        (os_release(ID="fedora", VERSION_ID="43"), "49.6", "4.1",
         "nautilus-python", "4.1.0", "BackSpaceGnome49.py", "Legacy"),
        (os_release(ID="ubuntu", ID_LIKE="debian", VERSION_ID="26.04"), "50.2.2", "4.1",
         "python3-nautilus", "4.1.0", "BackSpaceGnome50.py", "Compatible"),
        (os_release(ID="arch"), "51.2", "4.1",
         "nautilus-python", "4.2.0", "BackSpaceGnome50.py", "Compatible"),
        (os_release(ID="endeavouros", ID_LIKE="arch"), "51.2", "4.1",
         "nautilus-python", "4.2.0", "BackSpaceGnome50.py", "Tested"),
        (os_release(ID="opensuse-tumbleweed", ID_LIKE="opensuse suse", VERSION_ID="20261220"), "51.2", "4.1",
         "python313-nautilus", "4.2.0", "BackSpaceGnome50.py", "Tested"),
        (FEDORA45, "52.0", "4.1",
         "nautilus-python", "4.2.0", "BackSpaceGnome50.py", "Not tested: Nautilus 52"),
    ]

    def test_script_selection(self):
        for osr, naut, api, pkg, ver, script, status in self.CASES:
            with self.subTest(nautilus=naut, os=osr.splitlines()[0]):
                self.tearDown()
                self.setUp()
                self.sb.configure(osr=osr, nautilus=naut,
                                  probe=dict(FULL_PROBE, nautilus=api, python="3.13.5"),
                                  installed={pkg: ver})
                proc = self.sb.run(INSTALL, stdin="y\n")
                self.assertExit(proc, 0)
                self.assertIn(f"{script} ({status}", proc.stdout)
                self.assertEqual(sha(self.sb.ext / "BackspaceBack.py"), sha(REPO / script))
                if status == "Legacy":
                    self.assertIn("legacy script", proc.stdout)

    def test_legacy_requires_confirmation(self):
        self.sb.configure(osr=os_release(ID="debian", VERSION_ID="13"), nautilus="48.3",
                          probe=dict(FULL_PROBE, nautilus="4.0"),
                          installed={"python3-nautilus": "4.0.1"})
        self.assertExit(self.sb.run(INSTALL, stdin="n\n"), 4)
        self.assertFalse(self.sb.ext.exists())

    def test_nautilus_too_old(self):
        self.sb.configure(nautilus="40.2")
        proc = self.sb.run(INSTALL, stdin="y\n")
        self.assertExit(proc, 3)
        self.assertIn("Nautilus 43 or newer", proc.stderr)

    def test_nautilus_missing(self):
        self.sb.configure(nautilus=None)
        (self.sb.stubs / "nautilus").unlink()
        proc = self.sb.run(INSTALL, stdin="y\n")
        self.assertExit(proc, 3)
        self.assertIn("Nautilus (GNOME Files) was not found", proc.stderr)

    def test_unknown_api_version(self):
        self.sb.configure(nautilus="53.0", probe=dict(FULL_PROBE, nautilus="4.2"))
        proc = self.sb.run(INSTALL, stdin="y\n")
        self.assertExit(proc, 3)
        self.assertIn("No script of this project supports", proc.stderr)

    def test_ubuntu_2510_old_loader_is_blocked(self):
        self.sb.configure(osr=os_release(ID="ubuntu", ID_LIKE="debian", VERSION_ID="25.10"),
                          nautilus="49.0", installed={"python3-nautilus": "4.0.1-3"},
                          available={"python3-nautilus": "4.0.1-3"})
        proc = self.sb.run(INSTALL, stdin="y\ny\n")
        self.assertExit(proc, 3)
        self.assertIn("needs nautilus-python 4.1.0", proc.stderr)
        self.assertEqual(self.sb.log("sudo.log"), "")

    def test_fedora43_old_loader_upgraded_from_updates(self):
        self.sb.configure(osr=os_release(ID="fedora", VERSION_ID="43"), nautilus="49.6",
                          installed={"nautilus-python": "4.0.1"},
                          available={"nautilus-python": "4.1.0"})
        proc = self.sb.run(INSTALL, "--dry-run")
        self.assertExit(proc, 0)
        self.assertIn("sudo dnf install nautilus-python", proc.stdout)

    def test_el_without_epel(self):
        self.sb.configure(osr=os_release(ID="almalinux", ID_LIKE="rhel centos fedora",
                                         VERSION_ID="10.3"),
                          nautilus="47.6", probe=dict(FULL_PROBE, nautilus="4.0"),
                          installed={})
        proc = self.sb.run(INSTALL, stdin="y\n")
        self.assertExit(proc, 3)
        self.assertIn("EPEL", proc.stdout)
        self.assertIn("never enables repositories", proc.stdout)
        self.assertEqual(self.sb.log("sudo.log"), "")

    def test_unknown_distribution_with_dependencies(self):
        self.sb.configure(osr=os_release(ID="somethingelse"), installed={}, loader_so=True)
        proc = self.sb.run(INSTALL, stdin="y\n")
        self.assertExit(proc, 0)
        self.assertIn("(unknown)", proc.stdout)

    def test_version_from_package_database(self):
        # "nautilus --version" can write to the user's data folder; it is
        # only a fallback for distributions without a known package manager.
        self.sb.configure()
        self.assertExit(self.sb.run(INSTALL, "--dry-run"), 0)
        self.assertEqual(self.sb.log("nautilus-version.log"), "")

    def test_version_fallback_on_unknown_distribution(self):
        self.sb.configure(osr=os_release(ID="somethingelse"), installed={}, loader_so=True)
        proc = self.sb.run(INSTALL, "--dry-run")
        self.assertExit(proc, 0)
        self.assertIn("Nautilus:     51.2", proc.stdout)
        self.assertIn("--version", self.sb.log("nautilus-version.log"))

    def test_dry_run_messages_are_conditional(self):
        self.sb.configure(running=True)
        proc = self.sb.run(INSTALL, "--dry-run")
        self.assertExit(proc, 0)
        self.assertIn("Would: Install BackSpaceGnome50.py", proc.stdout)
        self.assertNotIn("[ OK ] Install", proc.stdout)
        self.assertNotIn("Nautilus stopped", proc.stdout)

    def test_unknown_distribution_missing_dependencies(self):
        self.sb.configure(osr=os_release(ID="somethingelse"), installed={})
        proc = self.sb.run(INSTALL, stdin="y\n")
        self.assertExit(proc, 3)
        self.assertIn("Unknown distribution", proc.stderr)


class ValidationStatusTests(Base):
    """"Tested" applies only to the environment validated in Fedora 45 VM."""

    WARNING = "has not completed functional testing"   # removed message
    COMPATIBLE_NOTE = "This distribution has not been tested directly."
    TUMBLEWEED = os_release(ID="opensuse-tumbleweed", ID_LIKE="opensuse suse",
                            VERSION_ID="20261220")
    ENDEAVOUROS = os_release(ID="endeavouros", ID_LIKE="arch")

    def status_of(self, osr, nautilus, installed=None):
        self.sb.configure(osr=osr, nautilus=nautilus, installed=installed)
        proc = self.sb.run(INSTALL, "--dry-run")
        self.assertExit(proc, 0)
        return proc.stdout

    def assert_only_dry_run_warning(self, out):
        # The dry-run banner is the only expected [WARN] line.
        self.assertEqual(out.count("[WARN]"), 1, out)

    VALIDATED_NAUTILUS = ("51.1", "51.2")

    def test_validated_environments_are_tested(self):
        for nautilus in self.VALIDATED_NAUTILUS:
            with self.subTest(nautilus=nautilus):
                self.tearDown()
                self.setUp()
                out = self.status_of(FEDORA45, nautilus)
                self.assertIn("BackSpaceGnome50.py (Tested)", out)
                self.assertNotIn(self.WARNING, out)

    def test_validated_environments_real_install(self):
        for nautilus in self.VALIDATED_NAUTILUS:
            with self.subTest(nautilus=nautilus):
                self.tearDown()
                self.setUp()
                self.sb.configure(osr=FEDORA45, nautilus=nautilus)
                proc = self.sb.run(INSTALL, stdin="y\n")
                self.assertExit(proc, 0)
                self.assertIn("(Tested)", proc.stdout)
                self.assertNotIn(self.WARNING, proc.stdout)
                self.assertEqual(sha(self.sb.ext / "BackspaceBack.py"),
                                 sha(REPO / "BackSpaceGnome50.py"))

    def test_package_release_suffix_matches(self):
        # rpm reports "51.2"; Nautilus 51.2-3.fc45 must normalise to it.
        self.sb.configure(osr=FEDORA45, nautilus="51.2-3.fc45")
        proc = self.sb.run(INSTALL, "--dry-run")
        self.assertExit(proc, 0)
        self.assertIn("Nautilus:     51.2\n", proc.stdout)
        self.assertIn("BackSpaceGnome50.py (Tested)", proc.stdout)

    def test_updates_of_a_tested_version_stay_tested(self):
        for nautilus in ("51.1.1", "51.2.1"):
            with self.subTest(nautilus=nautilus):
                self.tearDown()
                self.setUp()
                self.assertIn("BackSpaceGnome50.py (Tested)", self.status_of(FEDORA45, nautilus))

    def test_rolling_releases_match_major_version(self):
        cases = [
            ("Tumbleweed 51.2", self.TUMBLEWEED, "51.2", {"python314-nautilus": "4.2.0"}),
            ("Tumbleweed 51.4, other snapshot", self.TUMBLEWEED.replace("20261220", "20270115"),
             "51.4", {"python314-nautilus": "4.2.0"}),
            ("EndeavourOS 51.2", self.ENDEAVOUROS, "51.2", None),
            ("EndeavourOS 51.3", self.ENDEAVOUROS, "51.3", None),
        ]
        for label, osr, nautilus, installed in cases:
            with self.subTest(case=label):
                self.tearDown()
                self.setUp()
                out = self.status_of(osr, nautilus, installed)
                self.assertIn("BackSpaceGnome50.py (Tested)", out)
                self.assert_only_dry_run_warning(out)

    def test_rolling_release_newer_major_is_not_tested(self):
        out = self.status_of(self.ENDEAVOUROS, "52.0")
        self.assertIn("BackSpaceGnome50.py (Not tested: Nautilus 52", out)
        self.assertIn("has not been tested with", out)

    def test_compatible_systems_get_no_warning(self):
        cases = [
            ("Fedora 45, later Nautilus update", FEDORA45, "51.3"),
            ("Fedora 45, Nautilus 51.0.1", FEDORA45, "51.0.1"),
            ("Fedora 44", os_release(ID="fedora", VERSION_ID="44"), "50.4"),
            ("Fedora derivative", os_release(ID="nobara", ID_LIKE="fedora", VERSION_ID="45"), "51.2"),
            ("Arch Linux", os_release(ID="arch"), "51.2"),
            ("Manjaro", os_release(ID="manjaro", ID_LIKE="arch"), "51.2"),
        ]
        for label, osr, nautilus in cases:
            with self.subTest(case=label):
                self.tearDown()
                self.setUp()
                out = self.status_of(osr, nautilus)
                self.assertIn("BackSpaceGnome50.py (Compatible)", out)
                self.assertIn(self.COMPATIBLE_NOTE, out)
                self.assertNotIn("(Tested)", out)
                self.assertNotIn(self.WARNING, out)
                self.assert_only_dry_run_warning(out)

    def test_legacy_still_warns(self):
        self.sb.configure(osr=os_release(ID="debian", VERSION_ID="13"), nautilus="48.3",
                          probe=dict(FULL_PROBE, nautilus="4.0"),
                          installed={"python3-nautilus": "4.0.1"})
        out = self.sb.run(INSTALL, "--dry-run").stdout
        self.assertIn("(Legacy, not revalidated)", out)
        self.assertIn("is a legacy script", out)


class NativeBackspaceTests(Base):
    """Ubuntu's patched Nautilus already maps Backspace to the parent folder."""

    UBUNTU = os_release(ID="ubuntu", ID_LIKE="debian", VERSION_ID="26.04")
    MESSAGE = "already opens the parent folder with Backspace"

    def configure_ubuntu(self, native=True):
        self.sb.configure(osr=self.UBUNTU, nautilus="50.2.2",
                          installed={"python3-nautilus": "4.1.0"},
                          native_backspace=native)

    def test_declining_installs_nothing(self):
        self.configure_ubuntu()
        proc = self.sb.run(INSTALL, stdin="n\n")
        self.assertExit(proc, 4)
        self.assertIn(self.MESSAGE, proc.stdout)
        self.assertIn("usually do not need this extension", proc.stdout)
        self.assertFalse(self.sb.ext.exists())
        self.assertEqual(self.sb.log("sudo.log"), "")

    def test_eof_means_no(self):
        self.configure_ubuntu()
        self.assertExit(self.sb.run(INSTALL, stdin=""), 4)
        self.assertFalse(self.sb.ext.exists())

    def test_install_anyway(self):
        self.configure_ubuntu()
        proc = self.sb.run(INSTALL, stdin="y\ny\n")
        self.assertExit(proc, 0)
        self.assertTrue((self.sb.ext / "BackspaceBack.py").exists())

    def test_not_shown_without_the_patch(self):
        self.configure_ubuntu(native=False)
        self.assertNotIn(self.MESSAGE, self.sb.run(INSTALL, "--dry-run").stdout)
        self.tearDown()
        self.setUp()
        self.sb.configure()
        self.assertNotIn(self.MESSAGE, self.sb.run(INSTALL, "--dry-run").stdout)


class PackageNameTests(Base):
    """Package names per family, checked in dry-run mode."""

    def check(self, osr, nautilus, probe, available, expected_cmd):
        self.sb.configure(osr=osr, nautilus=nautilus, probe=probe, installed={},
                          available=available)
        proc = self.sb.run(INSTALL, "--dry-run")
        self.assertExit(proc, 0)
        self.assertIn(expected_cmd, proc.stdout)

    def test_debian_sid(self):
        self.check(os_release(ID="debian", VERSION_ID=""), "51.0.1",
                   dict(FULL_PROBE, nautilus=""),
                   {"python3-nautilus": "4.1.0-2", "gir1.2-nautilus-4.1": "51.0.1-3"},
                   "sudo apt-get install gir1.2-nautilus-4.1 python3-nautilus")

    def test_linux_mint(self):
        self.check(os_release(ID="linuxmint", ID_LIKE="ubuntu debian", VERSION_ID="22.1"),
                   "46.4", dict(FULL_PROBE, nautilus="4.0"),
                   {"python3-nautilus": "4.0-1build4"},
                   "sudo apt-get install python3-nautilus")

    def test_arch(self):
        self.check(os_release(ID="arch"), "51.2", dict(FULL_PROBE, gi=""),
                   {"python-gobject": "3.58.2-1", "nautilus-python": "4.2.0-1"},
                   "sudo pacman -S --needed python-gobject nautilus-python")

    def test_manjaro(self):
        self.check(os_release(ID="manjaro", ID_LIKE="arch"), "51.2", FULL_PROBE,
                   {"nautilus-python": "4.2.0-1"},
                   "sudo pacman -S --needed nautilus-python")

    def test_tumbleweed_uses_python_flavor(self):
        self.check(os_release(ID="opensuse-tumbleweed", ID_LIKE="opensuse suse"), "51.2",
                   dict(FULL_PROBE, python="3.13.11"),
                   {"python313-nautilus": "4.2.0", "python314-nautilus": "4.2.0"},
                   "sudo zypper install python313-nautilus")

    def test_leap16(self):
        self.check(os_release(ID="opensuse-leap", ID_LIKE="suse opensuse", VERSION_ID="16.0"),
                   "48.3", dict(FULL_PROBE, python="3.13.5", nautilus=""),
                   {"typelib-1_0-Nautilus-4_0": "48.3", "python313-nautilus": "4.0.1"},
                   "sudo zypper install typelib-1_0-Nautilus-4_0 python313-nautilus")

    def test_fedora_full_stack(self):
        self.check(FEDORA45, "51.2", {"python": "3.15.3", "gi": ""},
                   {"python3-gobject-base": "3.58.1", "gtk4": "4.24.2",
                    "nautilus-extensions": "51.2", "nautilus-python": "4.1.0"},
                   "sudo dnf install python3-gobject-base gtk4 nautilus-extensions nautilus-python")


class ColorTests(Base):

    def run_tty(self, **env):
        self.sb.configure()
        pid, fd = pty.fork()
        if pid == 0:
            os.execve(BASH, [BASH, str(INSTALL), "--dry-run"], self.sb.env(**env))
        chunks = []
        while True:
            try:
                ready, _, _ = select.select([fd], [], [], 30)
                if not ready:
                    break
                data = os.read(fd, 4096)
            except OSError:
                break
            if not data:
                break
            chunks.append(data)
        os.waitpid(pid, 0)
        return b"".join(chunks).decode(errors="replace")

    def test_green_truecolor_on_tty(self):
        out = self.run_tty(COLORTERM="truecolor")
        self.assertIn("\x1b[38;2;51;199;72m", out)

    def test_no_color(self):
        out = self.run_tty(COLORTERM="truecolor", NO_COLOR="1")
        self.assertNotIn("\x1b[", out)

    def test_no_color_when_piped(self):
        self.sb.configure()
        self.assertNotIn("\x1b[", self.sb.run(INSTALL, "--dry-run").stdout)


class UninstallTests(Base):

    def install(self):
        self.sb.configure()
        self.assertExit(self.sb.run(INSTALL, stdin="y\n"), 0)

    def test_help(self):
        proc = self.sb.run(UNINSTALL, "--help")
        self.assertExit(proc, 0)
        self.assertIn("--remove-backups", proc.stdout)

    def test_unknown_option(self):
        self.assertExit(self.sb.run(UNINSTALL, "--force"), 2)

    def test_nothing_installed(self):
        self.sb.configure()
        proc = self.sb.run(UNINSTALL)
        self.assertExit(proc, 0)
        self.assertIn("Nothing to remove", proc.stdout)

    def test_uninstall_after_install_keeps_other_files(self):
        self.install()
        other = self.put(self.sb.ext, "open-vscode.py", OTHER_EXTENSION)
        foreign = self.put(self.sb.ext, "backspace-nav.py", FOREIGN_BACKSPACE)
        proc = self.sb.run(UNINSTALL, stdin="y\n")
        self.assertExit(proc, 0)
        self.assertFalse((self.sb.ext / "BackspaceBack.py").exists())
        self.assertEqual(other.read_text(), OTHER_EXTENSION)
        self.assertEqual(foreign.read_text(), FOREIGN_BACKSPACE)
        self.assertEqual([p.name for p in self.sb.backup_files()], ["BackspaceBack.py"])
        # Second run: idempotent.
        proc = self.sb.run(UNINSTALL)
        self.assertExit(proc, 0)
        self.assertIn("Nothing to remove", proc.stdout)

    def test_removes_experimental_copy(self):
        self.sb.configure()
        copy = self.put(self.sb.ext, "BackspaceBack.py",
                        "#!/usr/bin/env python\n" + EXPERIMENTAL_MARKER)
        proc = self.sb.run(UNINSTALL, stdin="y\n")
        self.assertExit(proc, 0)
        self.assertIn("BackSpaceGnome50-filechooser-experimental", proc.stdout)
        self.assertFalse(copy.exists())
        self.assertEqual(len(self.sb.backup_files()), 1)

    def test_removes_legacy_and_modified_copies(self):
        self.sb.configure()
        self.put(self.sb.ext, "BackSpaceGnome31-46.py", (REPO / "BackSpaceGnome31-46.py").read_bytes())
        self.put(self.sb.ext, "BackspaceBack.py", git_blob("b445bdf:BackSpaceGnome49.py"))
        self.put(self.sb.ext, "mine.py", (REPO / "BackSpaceGnome50.py").read_text() + "# edit\n")
        proc = self.sb.run(UNINSTALL, stdin="y\n")
        self.assertExit(proc, 0)
        self.assertIn("locally modified", proc.stdout)
        self.assertEqual(list(self.sb.ext.glob("*.py")), [])
        self.assertEqual(len(self.sb.backup_files()), 3)

    def test_foreign_files_never_removed(self):
        self.sb.configure()
        foreign = self.put(self.sb.ext, "BackspaceBack.py",
                           "app.set_accels_for_action('win.up', ['BackSpace'])\n")
        legacy_like = self.put(self.sb.ext, "BackSpaceGnome49.py",
                               (REPO / "BackSpaceGnome49.py").read_text() + "\n# tweak\n")
        before = self.sb.snapshot()
        proc = self.sb.run(UNINSTALL, "--remove-backups", stdin="y\ny\ny\n")
        self.assertExit(proc, 0)
        self.assertTrue(foreign.exists())
        self.assertTrue(legacy_like.exists())
        self.assertEqual(self.sb.snapshot(), before)

    def test_dry_run_changes_nothing(self):
        self.install()
        self.sb.run(INSTALL)  # no-op
        before = self.sb.snapshot()
        proc = self.sb.run(UNINSTALL, "--dry-run", "--remove-backups")
        self.assertExit(proc, 0)
        self.assertIn("[dry-run]", proc.stdout)
        self.assertEqual(self.sb.snapshot(), before)

    def test_cancel(self):
        self.install()
        before = self.sb.snapshot()
        self.assertExit(self.sb.run(UNINSTALL, stdin="n\n"), 4)
        self.assertEqual(self.sb.snapshot(), before)

    def test_remove_backups(self):
        self.sb.configure()
        self.put(self.sb.ext, "BackspaceBack.py", git_blob("b445bdf:BackSpaceGnome49.py"))
        self.assertExit(self.sb.run(INSTALL, stdin="y\n"), 0)
        self.assertTrue(self.sb.backups.exists())
        proc = self.sb.run(UNINSTALL, "--remove-backups", stdin="y\ny\n")
        self.assertExit(proc, 0)
        self.assertFalse(self.sb.backups.exists())
        self.assertFalse(self.sb.backups.parent.exists())

    def test_remove_backups_refuses_unknown_folder(self):
        self.sb.configure()
        stray = self.put(self.sb.backups, "notes.txt", "user data")
        proc = self.sb.run(UNINSTALL, "--remove-backups", stdin="y\n")
        self.assertExit(proc, 1)
        self.assertTrue(stray.exists())

    def test_system_copy_reported_not_removed(self):
        self.sb.configure()
        sysfile = self.put(self.sb.sysext, "BackspaceBack.py",
                           (REPO / "BackSpaceGnome50.py").read_bytes())
        proc = self.sb.run(UNINSTALL, stdin="y\n")
        self.assertExit(proc, 0)
        self.assertIn("System-wide copies", proc.stdout)
        self.assertTrue(sysfile.exists())

    def test_restart_prompt(self):
        self.install()
        (self.sb.fake / "running").touch()
        self.assertExit(self.sb.run(UNINSTALL, stdin="y\ny\n"), 0)
        self.assertEqual(self.sb.log("nautilus.log").strip(), "-q")


if __name__ == "__main__":
    result = unittest.main(exit=False, verbosity=2).result
    sys.exit(0 if result.wasSuccessful() else 1)
