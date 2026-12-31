#!/usr/bin/env python3
"""Real staged non-default-prefix install; no host writes or session start."""
import os
from pathlib import Path
import subprocess
import tempfile
import unittest

SOURCE = Path(__file__).resolve().parent.parent

def run(args, **kwargs):
    return subprocess.run(args, text=True, capture_output=True, check=True, **kwargs)

def script(path, body):
    path.write_text("#!/bin/sh\nset -eu\n" + body + "\n")
    path.chmod(0o755)

class PortableInstall(unittest.TestCase):
    def test_installed_helpers_and_distribution_neutral_build_report(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            prefix = root / "prefix"
            lavender = root / "private-lavender"
            data = root / "session-files"
            run(["make", "install", f"PREFIX={prefix}", f"LAVENDER_PREFIX={lavender}",
                 f"SESSION_DATADIR={data}"], cwd=SOURCE)
            diagnose = data / "mytop-lavender-diagnose"
            shell = lavender / "bin" / "lavender-shell"
            shell.parent.mkdir(parents=True)
            report = run([str(diagnose), "--build-only"]).stdout
            self.assertIn("Lavender shell", report)
            self.assertIn(f"MISSING ({shell})", report)
            marker = root / "autostart"
            script(shell, 'for i in 1 2 3 4 5; do [ -f "$TEST_MARKER" ] && exit 0; sleep 0.1; done; exit 42')
            script(data / "mytop-lavender-autostart", 'test -z "${WAYLAND_SOCKET:-}"; : > "$TEST_MARKER"')
            script(data / "mytop-lavender-user-scope", 'exec "$@"')
            mocks = root / "bin"
            mocks.mkdir()
            script(mocks / "rpm", "exit 1")
            script(mocks / "dpkg-query", 'case "$3" in lavender-session) printf "install ok installed|2.0-test";; lavender-workspace) printf "deinstall ok config-files|1";; *) exit 1;; esac')
            script(mocks / "pacman", 'case "$2" in onii-carabiner) printf "onii-carabiner 3.0-test";; *) exit 1;; esac')
            env = os.environ | {"PATH": str(mocks) + ":" + os.environ["PATH"]}
            report = run([str(diagnose), "--build-only"], env=env).stdout
            self.assertIn(f"present ({shell})", report)
            self.assertIn("2.0-test (dpkg)", report)
            self.assertIn("onii-carabiner 3.0-test (pacman)", report)
            self.assertNotIn("1 (dpkg)", report)
            self.assertNotIn("== Crashes", report)
            env.update({"TEST_MARKER": str(marker), "LAVENDER_PREFIX": str(lavender),
                        "MYTOP_LAVENDER_EXEC": str(shell), "MYTOP_LAVENDER_NESTED": "0",
                        "MYTOP_LAVENDER_SHELL_PLUGIN": "com.oniimediaworks.lavender.desktop",
                        "XDG_CONFIG_HOME": str(root / "empty"), "WAYLAND_SOCKET": "3"})
            run([str(data / "mytop-lavender-shell")], env=env, timeout=5)
            self.assertTrue(marker.is_file())

if __name__ == "__main__":
    unittest.main()
