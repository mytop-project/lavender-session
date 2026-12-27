#!/usr/bin/env python3
# Run only in an isolated systemd user login with dbus-run-session.
import os
from contextlib import closing
from pathlib import Path
import socket
import subprocess
import tempfile

launcher = Path(__file__).resolve().parent.parent / "mytop-lavender-user-scope"
client, peer = socket.socketpair()
with tempfile.TemporaryDirectory() as prefix, closing(client), closing(peer):
    shell = Path(prefix) / "bin" / "plasmashell"
    shell.parent.mkdir()
    shell.write_text("""#!/bin/sh
set -eu
[ "$DBUS_SESSION_BUS_ADDRESS" = "$TEST_PRIVATE_BUS" ]
[ "$$" = "$TEST_LAUNCH_PID" ]
grep -F "/user@$(id -u).service/" "/proc/$$/cgroup"
sh -c 'grep -F "/user@$(id -u).service/" "/proc/$$/cgroup"'
printf 'fd-preserved' >&3
exit 23
""")
    shell.chmod(0o755)
    env = os.environ | {
        "TEST_LAUNCHER": str(launcher),
        "LAVENDER_PREFIX": prefix,
        "MYTOP_LAVENDER_EXEC": str(shell),
        "MYTOP_LAVENDER_NESTED": "0",
        "MYTOP_LAVENDER_SHELL_PLUGIN": "com.oniimediaworks.lavender.desktop",
        "WAYLAND_SOCKET": "3",
    }
    p = subprocess.run(
        ["dbus-run-session", "--", "sh", "-c",
         'export TEST_LAUNCH_PID=$$ TEST_PRIVATE_BUS=$DBUS_SESSION_BUS_ADDRESS; '
         'exec 3>&"$1"; exec "$TEST_LAUNCHER" "$2"',
         "scope-test", str(client.fileno()), str(shell)],
        env=env, pass_fds=(client.fileno(),), timeout=45,
    )
    assert p.returncode == 23, p.returncode
    peer.settimeout(5)
    assert peer.recv(64) == b"fd-preserved"
