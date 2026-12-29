"""Exercise the installed launcher's shell entry point with isolated command doubles."""
import subprocess
import tempfile
import unittest
from pathlib import Path

launcher = Path(__file__).resolve().parents[1] / "mytop-lavender-launcher"


class Launcher(unittest.TestCase):
    def invoke(self, *args, fuzzel=True, **env):
        with tempfile.TemporaryDirectory() as tmp:
            for name in ["busctl", "krunner"] + (["fuzzel"] if fuzzel else []):
                command = Path(tmp, name)
                command.write_text("""#!/bin/sh
echo "${0##*/} $*" >> "$LOG"
case "$*" in
    *activateLauncherMenuOnOutput*) echo "$REPLY"; exit "$STATUS" ;;
esac
exit 0
""")
                command.chmod(0o755)
            log = Path(tmp, "calls")
            subprocess.run(["/bin/sh", launcher, *args], check=True,
                           env=dict(PATH=tmp, LOG=str(log), STATUS="0", REPLY="b true",
                                    DBUS_SESSION_BUS_ADDRESS="unix:path=/test") | env)
            return log.read_text().splitlines()

    def test_target_failure_keeps_output(self):
        calls = self.invoke("DP-2", STATUS="1")
        self.assertEqual(calls[1:], ["fuzzel --output=DP-2"])

    def test_negative_reply(self):
        self.assertEqual(self.invoke("DP-2", REPLY="b false")[1:], ["fuzzel --output=DP-2"])

    def test_negative_reply_without_fuzzel(self):
        calls = self.invoke("DP-2", REPLY="b false", fuzzel=False)
        self.assertEqual(len(calls), 2)
        self.assertTrue(calls[0].endswith(" activateLauncherMenuOnOutput s DP-2"))
        self.assertTrue(calls[1].endswith(" activateLauncherMenu"))

    def test_target_and_legacy_success(self):
        for reply in ("b true", ""):
            calls = self.invoke("DP-2", REPLY=reply)
            self.assertEqual(len(calls), 1)
            self.assertIn("--address=unix:path=/test", calls[0])
            self.assertTrue(calls[0].endswith("activateLauncherMenuOnOutput s DP-2"))

    def test_private_without_address(self):
        self.assertEqual(self.invoke(DBUS_SESSION_BUS_ADDRESS="", LAVENDER_PRIVATE_BUS="1"), ["fuzzel "])

    def test_untargeted(self):
        self.assertTrue(self.invoke()[0].endswith(" activateLauncherMenu"))

    def test_legacy_without_fuzzel(self):
        self.assertTrue(self.invoke("DP-2", STATUS="1", fuzzel=False)[1].endswith(" activateLauncherMenu"))


if __name__ == "__main__":
    unittest.main()
