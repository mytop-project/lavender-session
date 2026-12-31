#!/usr/bin/env python3
"""The shell's own name (tracker #1036): the wrapper starts lavender-shell, still accepts the plasmashell
alias, refuses anything else, and carries the shortcut group over once. Synthetic files only."""
import os
from pathlib import Path
import subprocess
import tempfile
import unittest

SOURCE = Path(__file__).resolve().parents[1]

SHORTCUTS = """[ActivityManager]
switch-to-activity=none,none,Switch to activity

[plasmashell]
_k_friendly_name=Plasma
activate application launcher=Alt+F1\\tMeta,Meta\\tAlt+F1,Activate Application Launcher
manage activities=Meta+Q,Meta+Q,Show Activity Switcher
"""


class ShellIdentity(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        data = self.root / "session"
        subprocess.run(["make", "install", f"DESTDIR={self.root}/stage", f"SESSION_DATADIR={data}"], cwd=SOURCE,
                       check=True, stdout=subprocess.DEVNULL)
        self.wrapper = self.root / "stage" / str(data).lstrip("/") / "mytop-lavender-shell"
        self.prefix = self.root / "prefix"
        (self.prefix / "bin").mkdir(parents=True)
        self.config = self.root / "config"
        self.config.mkdir()

    def tearDown(self):
        self.tmp.cleanup()

    def run_wrapper(self, program):
        shell = self.prefix / "bin" / program
        if not shell.exists():
            shell.write_text("#!/bin/sh\necho \"started $0\"\n")
            shell.chmod(0o755)
        env = dict(PATH=os.environ["PATH"], HOME=str(self.root), LAVENDER_PREFIX=str(self.prefix),
                   MYTOP_LAVENDER_EXEC=str(shell), MYTOP_LAVENDER_NESTED="0", LAVENDER_RESTART="0",
                   MYTOP_LAVENDER_SHELL_PLUGIN="org.kde.plasma.mobileshell", XDG_CONFIG_HOME=str(self.config))
        return subprocess.run([str(self.wrapper)], env=env, capture_output=True, text=True, timeout=10)

    def test_new_name_and_alias_start(self):
        for program in ("lavender-shell", "plasmashell"):
            with self.subTest(program=program):
                result = self.run_wrapper(program)
                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertIn(f"started {self.prefix}/bin/{program}", result.stdout)

    def test_other_programs_are_refused(self):
        result = self.run_wrapper("not-the-shell")
        self.assertEqual(result.returncode, 1)
        self.assertIn("Lavender starts only its own shell.", result.stderr)

    def test_shortcuts_carried_over_once(self):
        shortcuts = self.config / "kglobalshortcutsrc"
        shortcuts.write_text(SHORTCUTS)
        for _ in range(2):
            self.assertEqual(self.run_wrapper("lavender-shell").returncode, 0)
        text = shortcuts.read_text()
        self.assertTrue(text.startswith(SHORTCUTS), "the existing groups stay as they were")
        self.assertEqual(text.count("[lavender-shell]"), 1)
        group = text.split("[lavender-shell]\n", 1)[1]
        self.assertIn("_k_friendly_name=Lavender Shell\n", group)
        self.assertIn("activate application launcher=Alt+F1\\tMeta,Meta\\tAlt+F1,Activate Application Launcher\n", group)
        self.assertIn("manage activities=Meta+Q,Meta+Q,Show Activity Switcher\n", group)
        self.assertNotIn("switch-to-activity", group)

    def test_no_shortcuts_file_is_left_alone(self):
        self.assertEqual(self.run_wrapper("lavender-shell").returncode, 0)
        self.assertFalse((self.config / "kglobalshortcutsrc").exists())


if __name__ == "__main__":
    unittest.main()
