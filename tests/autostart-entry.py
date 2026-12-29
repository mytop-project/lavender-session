"""Only the main Desktop Entry group supplies login actions."""
from pathlib import Path
import subprocess
import tempfile
import time

shell = Path(__file__).resolve().parents[1] / "mytop-lavender-shell"
with tempfile.TemporaryDirectory() as tmp:
    home = Path(tmp)
    apps = home / "autostart"
    apps.mkdir()
    (home / "bin").mkdir()
    plasma = home / "bin/plasmashell"
    plasma.symlink_to("/usr/bin/true")
    # No real desktop or notification daemon is needed on the isolated bus.
    busctl = home / "bin/busctl"
    busctl.write_text("#!/bin/sh\necho 'org.freedesktop.Notifications ready'\necho 'org.kde.StatusNotifierWatcher ready'\n")
    busctl.chmod(0o755)
    secondary = "\n[Desktop Action Extra]\nName=Extra\nExec=touch wrong\n"
    for name, fields in {
        "ordinary": "Exec=touch ordinary",
        "missing": "Actions=Extra;" + secondary,
        "valid": "Exec=touch valid\nActions=Extra;" + secondary + "TryExec=/absent-command\n",
        "hidden": "Hidden=true\nExec=touch hidden",
    }.items():
        (apps / (name + ".desktop")).write_text("[Desktop Entry]\nType=Application\n" + fields + "\n")
    env = dict(HOME=tmp, PATH=f"{home}/bin:/usr/bin:/bin", MYTOP_LAVENDER_EXEC=str(plasma),
               LAVENDER_PREFIX=tmp, MYTOP_LAVENDER_NESTED="1", XDG_CONFIG_HOME=tmp,
               XDG_CONFIG_DIRS=f"{home}/empty", XDG_STATE_HOME=tmp, XDG_CURRENT_DESKTOP="KDE",
               WAYLAND_DISPLAY="test-display", XDG_SESSION_TYPE="wayland",
               XDG_SESSION_DESKTOP="lavender", XDG_MENU_PREFIX="kf6-")
    subprocess.run(["make", "install", f"DESTDIR={tmp}"], cwd=shell.parent, check=True, stdout=subprocess.DEVNULL)
    shell = home / "usr/share/mytop-session/mytop-lavender-shell"
    result = subprocess.run(["dbus-run-session", "--", shell], env=env, cwd=tmp,
                            capture_output=True, text=True, timeout=10)
    assert result.returncode == 0, result.stderr
    started = {line.split()[-1] for line in result.stderr.splitlines()
               if line.startswith("Lavender autostart: ")}
    assert started == {"ordinary.desktop", "valid.desktop"}, result.stderr
    for _ in range(100):
        if (home / "ordinary").exists() and (home / "valid").exists():
            break
        time.sleep(0.02)
    for marker in ("ordinary", "valid"):
        assert (home / marker).exists(), marker
    for marker in ("wrong", "hidden"):
        assert not (home / marker).exists(), marker
