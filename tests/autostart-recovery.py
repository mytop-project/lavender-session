#!/usr/bin/env python3
"""Login helpers: missing programs are skipped, unit-backed helpers come back after a crash,
and session restore runs on direct logins only. Synthetic entries and an isolated bus only."""
import os
from pathlib import Path
import subprocess
import tempfile
import time
import unittest

SOURCE = Path(__file__).resolve().parents[1]


def entry(directory, name, fields):
    (directory / f"{name}.desktop").write_text("[Desktop Entry]\nType=Application\n" + fields + "\n")


class AutostartRecovery(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        subprocess.run(["make", "install", f"DESTDIR={self.root}/stage"], cwd=SOURCE, check=True,
                       stdout=subprocess.DEVNULL)
        self.autostart = self.root / "stage/usr/share/mytop-session/mytop-lavender-autostart"
        self.config = self.root / "config"
        self.apps = self.config / "autostart"
        self.apps.mkdir(parents=True)
        self.bin = self.root / "bin"
        self.bin.mkdir()
        busctl = self.bin / "busctl"
        busctl.write_text("#!/bin/sh\necho 'org.freedesktop.Notifications ready'\n"
                          "echo 'org.kde.StatusNotifierWatcher ready'\n")
        busctl.chmod(0o755)

    def tearDown(self):
        self.tmp.cleanup()

    def run_autostart(self, session_pid, **env):
        base = dict(HOME=str(self.root), PATH=f"{self.bin}:/usr/bin:/bin", XDG_CONFIG_HOME=str(self.config),
                    XDG_CONFIG_DIRS=str(self.root / "empty"), XDG_STATE_HOME=str(self.root / "state"),
                    XDG_CURRENT_DESKTOP="Mytop-Lavender:Mytop:KDE", LAVENDER_SESSION_PID=str(session_pid),
                    LAVENDER_POWER_STOCK="1")
        result = subprocess.run([str(self.autostart)], env=base | env, capture_output=True, text=True,
                                timeout=20)
        self.assertEqual(result.returncode, 0, result.stderr)
        return result.stderr

    def wait_for(self, predicate, seconds=10):
        end = time.monotonic() + seconds
        while time.monotonic() < end:
            if predicate():
                return True
            time.sleep(0.05)
        return predicate()

    def lines(self, path):
        return path.read_text().splitlines() if path.exists() else []

    def test_missing_program_is_skipped(self):
        entry(self.apps, "absent", "Exec=rainbow-ci-not-installed --flag")
        entry(self.apps, "absent-path", "Exec=/nonexistent/rainbow-ci-helper")
        entry(self.apps, "absent-env", "Exec=env RAINBOW_CI=1 rainbow-ci-not-installed")
        marker = self.root / "present"
        entry(self.apps, "present", f"Exec=env RAINBOW_CI=1 touch {marker}")
        log = self.run_autostart(os.getpid(), MYTOP_LAVENDER_NESTED="1")
        self.assertIn("Lavender autostart: skipped absent.desktop: rainbow-ci-not-installed is not installed", log)
        self.assertIn("Lavender autostart: skipped absent-path.desktop: /nonexistent/rainbow-ci-helper is not installed", log)
        self.assertIn("Lavender autostart: skipped absent-env.desktop: rainbow-ci-not-installed is not installed", log)
        self.assertIn("Lavender autostart: present.desktop", log)
        skipped = (self.root / "state/lavender-autostart/skipped.log").read_text().splitlines()
        self.assertEqual(sorted(skipped), sorted([
            "skipped absent.desktop: rainbow-ci-not-installed is not installed",
            "skipped absent-path.desktop: /nonexistent/rainbow-ci-helper is not installed",
            "skipped absent-env.desktop: rainbow-ci-not-installed is not installed"]))
        self.assertTrue(self.wait_for(marker.exists))

    def test_unit_backed_helper_is_started_again_after_a_crash(self):
        starts = self.root / "helper-starts"
        once = self.root / "plain-starts"
        # Crashes on its first two starts, then stays up until the test ends.
        entry(self.apps, "rainbow-ci-tray", "X-systemd-skip=true\nExec=sh -c 'echo x >> "
              f"{starts}; [ $(wc -l < {starts}) -ge 3 ] && exec sleep 30; kill -SEGV $$'")
        entry(self.apps, "rainbow-ci-plain", f"Exec=sh -c 'echo x >> {once}; kill -SEGV $$'")
        session = subprocess.Popen(["sleep", "60"])
        try:
            self.run_autostart(session.pid, MYTOP_LAVENDER_NESTED="1")
            self.assertTrue(self.wait_for(lambda: len(self.lines(starts)) >= 3), self.lines(starts))
            self.assertTrue(self.wait_for(lambda: len(self.lines(once)) >= 1))
            time.sleep(1)
            self.assertEqual(len(self.lines(starts)), 3)
            self.assertEqual(len(self.lines(once)), 1, "a plain XDG autostart entry starts once")
            log = self.root / "state/lavender-autostart/rainbow-ci-tray.log"
            self.assertIn("rainbow-ci-tray crashed (signal 11); starting it again", log.read_text())
        finally:
            session.kill()
            session.wait()
            subprocess.run(["pkill", "-f", f"echo x >> {starts}"], check=False)

    def test_restarts_can_be_turned_off(self):
        starts = self.root / "off-starts"
        entry(self.apps, "rainbow-ci-off", f"X-systemd-skip=true\nExec=sh -c 'echo x >> {starts}; kill -SEGV $$'")
        session = subprocess.Popen(["sleep", "60"])
        try:
            self.run_autostart(session.pid, MYTOP_LAVENDER_NESTED="1", LAVENDER_RESTART="0")
            self.assertTrue(self.wait_for(lambda: len(self.lines(starts)) >= 1))
            time.sleep(1)
            self.assertEqual(len(self.lines(starts)), 1)
        finally:
            session.kill()
            session.wait()

    def test_crash_looping_helper_stops_at_the_limit(self):
        starts = self.root / "loop-starts"
        entry(self.apps, "rainbow-ci-loop", f"X-systemd-skip=true\nExec=sh -c 'echo x >> {starts}; exit 1'")
        session = subprocess.Popen(["sleep", "60"])
        try:
            self.run_autostart(session.pid, MYTOP_LAVENDER_NESTED="1")
            log = self.root / "state/lavender-autostart/rainbow-ci-loop.log"
            self.assertTrue(self.wait_for(lambda: "not starting it again" in (log.read_text() if log.exists() else "")))
            self.assertEqual(len(self.lines(starts)), 5)
        finally:
            session.kill()
            session.wait()

    def test_helper_is_not_restarted_after_the_session(self):
        starts = self.root / "late-starts"
        entry(self.apps, "rainbow-ci-late", f"X-systemd-skip=true\nExec=sh -c 'echo x >> {starts}; sleep 1; kill -SEGV $$'")
        session = subprocess.Popen(["sleep", "0.3"])
        self.run_autostart(session.pid, MYTOP_LAVENDER_NESTED="1")
        session.wait()
        log = self.root / "state/lavender-autostart/rainbow-ci-late.log"
        self.assertTrue(self.wait_for(lambda: "after the session ended" in (log.read_text() if log.exists() else "")))
        self.assertEqual(len(self.lines(starts)), 1)

    def test_session_restore_on_direct_logins_only(self):
        marker = self.root / "restored"
        entry(self.apps, "org.kde.plasma-fallback-session-restore",
              f"OnlyShowIn=KDE;\nNoDisplay=true\nExec=touch {marker}")
        nested = self.run_autostart(os.getpid(), MYTOP_LAVENDER_NESTED="1")
        self.assertNotIn("org.kde.plasma-fallback-session-restore.desktop", nested)
        time.sleep(0.3)
        self.assertFalse(marker.exists())
        direct = self.run_autostart(os.getpid(), XDG_RUNTIME_DIR="")
        self.assertIn("Lavender autostart: org.kde.plasma-fallback-session-restore.desktop", direct)
        self.assertTrue(self.wait_for(marker.exists))


if __name__ == "__main__":
    unittest.main()
