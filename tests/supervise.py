#!/usr/bin/env python3
"""The session supervisor (mytop-lavender-supervise, docs/SUPERVISE.md) with synthetic components."""
import os
from pathlib import Path
import signal
import socket
import subprocess
import tempfile
import time
import unittest

SUPERVISE = Path(__file__).resolve().parents[1] / "mytop-lavender-supervise"


class Supervise(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.dir = Path(self.tmp.name)
        self.starts = self.dir / "starts"

    def tearDown(self):
        self.tmp.cleanup()

    def component(self, body):
        """A component that records each start, then runs BODY with $n set to the start number."""
        path = self.dir / "component"
        path.write_text('#!/bin/sh\necho start >> "$STARTS"\nn=$(wc -l < "$STARTS")\n' + body + "\n")
        path.chmod(0o755)
        return str(path)

    def run_supervised(self, body, *options, timeout=20, **env):
        result = subprocess.run([str(SUPERVISE), *options, "--", self.component(body)],
                                env=dict(os.environ, STARTS=str(self.starts), **env),
                                capture_output=True, text=True, timeout=timeout)
        return result, self.count()

    def count(self):
        return len(self.starts.read_text().splitlines()) if self.starts.exists() else 0

    def test_clean_exit_is_not_restarted(self):
        result, starts = self.run_supervised("exit 0")
        self.assertEqual((result.returncode, starts), (0, 1), result.stderr)

    def test_crash_is_restarted(self):
        result, starts = self.run_supervised('[ "$n" -ge 2 ] && exit 0; kill -SEGV $$', "--name", "test shell")
        self.assertEqual((result.returncode, starts), (0, 2), result.stderr)
        self.assertIn("test shell crashed (signal 11); starting it again", result.stderr)

    def test_failure_status_is_restarted(self):
        result, starts = self.run_supervised('[ "$n" -ge 3 ] && exit 0; exit 4')
        self.assertEqual((result.returncode, starts), (0, 3), result.stderr)

    def test_clean_signal_is_not_restarted(self):
        # SIGINT is left out: a component started in the background by sh ignores it.
        for name in ("TERM", "HUP", "PIPE"):
            self.starts.unlink(missing_ok=True)
            with self.subTest(signal=name):
                result, starts = self.run_supervised(f"kill -{name} $$; sleep 5")
                self.assertEqual(starts, 1, result.stderr)
                self.assertEqual(result.returncode, 128 + getattr(signal, "SIG" + name), result.stderr)

    def test_start_limit(self):
        result, starts = self.run_supervised("exit 3", "--burst", "3", "--interval", "60", "--name", "test shell")
        self.assertEqual((result.returncode, starts), (3, 3), result.stderr)
        self.assertIn("test shell failed (status 3) 3 times within 60 s; not starting it again", result.stderr)

    def test_starts_outside_the_interval_do_not_count(self):
        # Each failure comes more than a second after the start before it, so with a 1 s interval
        # the limit of 2 is never reached; the fourth start exits cleanly.
        result, starts = self.run_supervised('[ "$n" -ge 4 ] && exit 0; sleep 1.2; exit 1',
                                             "--burst", "2", "--interval", "1")
        self.assertEqual((result.returncode, starts), (0, 4), result.stderr)

    def test_no_restart_after_the_session_ended(self):
        gone = subprocess.Popen(["true"])
        gone.wait()
        result, starts = self.run_supervised("kill -SEGV $$", "--while-pid", str(gone.pid))
        self.assertEqual(starts, 1, result.stderr)
        self.assertEqual(result.returncode, 139, result.stderr)
        self.assertIn("after the session ended", result.stderr)

    def test_restart_while_the_session_lives(self):
        result, starts = self.run_supervised('[ "$n" -ge 2 ] && exit 0; kill -SEGV $$',
                                             "--while-pid", str(os.getpid()))
        self.assertEqual((result.returncode, starts), (0, 2), result.stderr)

    def test_term_reaches_the_component(self):
        marker = self.dir / "terminated"
        proc = subprocess.Popen([str(SUPERVISE), "--", self.component(
            f"trap 'touch {marker}; exit 0' TERM; while :; do sleep 0.1; done")],
            env=dict(os.environ, STARTS=str(self.starts)), stderr=subprocess.PIPE, text=True)
        for _ in range(100):
            if self.count():
                break
            time.sleep(0.05)
        time.sleep(0.2)
        proc.send_signal(signal.SIGTERM)
        self.assertEqual(proc.wait(timeout=10), 0, proc.stderr.read())
        self.assertTrue(marker.exists())
        self.assertEqual(self.count(), 1)

    def test_private_socket_goes_to_the_first_start_only(self):
        ours, theirs = socket.socketpair()
        report = self.dir / "report"
        body = f"""
if [ "$n" = 1 ]; then
    [ "${{WAYLAND_SOCKET:-}}" = 3 ] && printf first >&3
    exit 1
fi
if [ -n "${{WAYLAND_SOCKET:-}}" ] || [ -e /proc/$$/fd/3 ]; then echo leaked > {report}; else echo clean > {report}; fi
sleep 1
exit 0
"""
        proc = subprocess.Popen(
            # Move the connection to fd 3 and close the original, as the compositor's spawn does.
            ["sh", "-c", 'eval "exec 3>&$1 $1>&-"; shift; exec "$@"', "fd", str(theirs.fileno()),
             str(SUPERVISE), "--hand-over-socket", "--", self.component(body)],
            env=dict(os.environ, STARTS=str(self.starts), WAYLAND_SOCKET="3"),
            pass_fds=(theirs.fileno(),), stderr=subprocess.PIPE, text=True)
        theirs.close()
        ours.settimeout(5)
        self.assertEqual(ours.recv(16), b"first")
        # The compositor's end must see the connection close while the supervisor still runs.
        self.assertEqual(ours.recv(16), b"")
        self.assertIsNone(proc.poll())
        self.assertEqual(proc.wait(timeout=10), 0, proc.stderr.read())
        ours.close()
        self.assertEqual(report.read_text().strip(), "clean")
        self.assertEqual(self.count(), 2)

    def run_with_channel(self, body, *options):
        """Runs the supervisor with a reconnection channel on fd 5, as Carabiner starts the desktop session."""
        ours, theirs = socket.socketpair(socket.AF_UNIX, socket.SOCK_SEQPACKET)
        proc = subprocess.Popen(
            ["sh", "-c", 'eval "exec 5>&$1 $1>&-"; shift; exec "$@"', "fd", str(theirs.fileno()),
             str(SUPERVISE), "--hand-over-socket", *options, "--", self.component(body)],
            env=dict(os.environ, STARTS=str(self.starts), MYTOP_PRIVATE_RECONNECT_FD="5"),
            pass_fds=(theirs.fileno(),), stderr=subprocess.PIPE, text=True)
        theirs.close()
        return proc, ours

    def test_restart_asks_for_a_new_private_connection(self):
        helper = self.dir / "private-connect"
        # Stands in for Carabiner's mytop-private-connect: asks on the channel, closes it, runs the command.
        helper.write_text('#!/bin/sh\n[ "$MYTOP_PRIVATE_RECONNECT_FD" = 5 ] && printf connect >&5 || exit 9\n'
                          'exec 5>&-\nunset MYTOP_PRIVATE_RECONNECT_FD\n[ "$1" = -- ] && shift\n'
                          'VIA_HELPER=1 exec "$@"\n')
        helper.chmod(0o755)
        report = self.dir / "report"
        body = f"""
channel=no
[ -e /proc/$$/fd/5 ] && channel=yes
echo "$n ${{MYTOP_PRIVATE_RECONNECT_FD:-unset}} $channel ${{VIA_HELPER:-direct}}" >> {report}
[ "$n" = 1 ] && kill -SEGV $$
exit 0
"""
        proc, ours = self.run_with_channel(body, "--private-connect", str(helper))
        ours.settimeout(10)
        self.assertEqual(ours.recv(32), b"connect")
        self.assertEqual(proc.wait(timeout=10), 0, proc.stderr.read())
        ours.close()
        # Neither start holds the channel or sees its name; only the restart went through the helper.
        self.assertEqual(report.read_text().splitlines(), ["1 unset no direct", "2 unset no 1"])

    def test_without_a_helper_the_channel_stays_with_the_supervisor(self):
        report = self.dir / "report"
        body = f"""
channel=no
[ -e /proc/$$/fd/5 ] && channel=yes
echo "$n ${{MYTOP_PRIVATE_RECONNECT_FD:-unset}} $channel" >> {report}
[ "$n" = 1 ] && kill -SEGV $$
exit 0
"""
        proc, ours = self.run_with_channel(body, "--private-connect", str(self.dir / "missing"))
        self.assertEqual(proc.wait(timeout=10), 0, proc.stderr.read())
        ours.close()
        self.assertEqual(report.read_text().splitlines(), ["1 unset no", "2 unset no"])

    def test_usage(self):
        for args in ([], ["--burst", "x", "--", "true"], ["--burst", "0", "--", "true"], ["--unknown"]):
            with self.subTest(args=args):
                self.assertEqual(subprocess.run([str(SUPERVISE), *args], capture_output=True).returncode, 2)


if __name__ == "__main__":
    unittest.main()
