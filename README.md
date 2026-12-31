# Lavender session

Session files for **Lavender (Preview)** and **Lilac (Preview)**, the Linux desktop and
mobile UI of Onii Rainbow, installed beside stock KDE Plasma. Lavender is a gradual
fork of Plasma: stock libraries are consumed as installed and our forks are swapped in
one package at a time under `/usr/lib/lavender`.

This repository builds the RPM `lavender-session`. It was split out of the OniiDroid
repository (`desktop-linux/`) on 2026-12-03. OniiDroid keeps only Android code and is
desktop agnostic. The shared session launcher (`mytop-session`) and the sway and LXQt
sessions now live in the Carabiner repository (`session/`); the container launcher is
in `mytop-containers` (`desktop/`) and the Windowcast launcher in `windowcast`
(`packaging/linux/`).

Licensing note: `LICENSE` is GPL-3.0-or-later, copied from the OniiDroid repository so
the split changes nothing. The final licence is Mech's pending decision.

## What lives where

| Here (`lavender-session`) | In Carabiner `session/` and the other libraries |
| --- | --- |
| `mytop-native-lavender.desktop` (login entry), `mytop-preview.svg` | `mytop-session` (shared launcher, see below) |
| `mytop-lavender-env`, `-shell`, `-launcher`, `-lock`, `-autostart`, `-supervise` | `mytop-containers/desktop/`, `windowcast/packaging/linux/` |
| `mytop-lavender-portals.conf`, `lavender-share/`, `lavender-config/` | sway, waybar and LXQt files, `mytop-portals.conf` |
| `lavender-wallpaper.svg` | |

## Interface with the shared launcher

`mytop-session --native-lavender` and `--native-lilac` (package `mytop-session-common`,
built from Carabiner) stay the entry points. They look for these files in
`/usr/share/mytop-session` and stop with "Reinstall the Lavender session package" if
they are missing:

- `mytop-lavender-env` (sourced; defines `lavender_prefix`, `lavender_require_prefix`,
  `lavender_profile_root`, `lavender_enter_environment`, `lavender_kxkbrc`)
- `mytop-lavender-shell`, `mytop-lavender-launcher`, `mytop-lavender-lock`,
  `mytop-lavender-autostart` (executed)

Keep those names and paths stable. Known debt: `mytop-session` still contains the
`--native-lavender` dispatch (about 150 lines of mode-specific branches). Moving that
into a sourced file owned by this repository needs a live session to test and has not
been done.

## Recovery during a session

Carabiner ends the login when `mytop-lavender-shell` exits, and it owns display layouts and window
places. This repository owns what runs inside: `mytop-lavender-supervise` (interface:
[docs/SUPERVISE.md](docs/SUPERVISE.md)) starts the shell again after a crash with the limits of
stock Plasma's `plasma-plasmashell.service` (3 starts in 60 s), so open apps survive a shell crash
such as one on a monitor change; a clean exit still ends the session. Login helpers that stock
Plasma runs as systemd units (`X-systemd-skip=true`) come back after a crash with systemd's default
limit, helpers whose program is not installed are skipped with a log line, and KDE's own session
restore brings back the apps open at the last logout on direct logins. A restarted shell connects
through the compositor's public socket, so the task manager's window list stays empty until the
next login; see the known limit in docs/SUPERVISE.md. `.github/workflows/checks.yml` runs
`make check` and a disposable nested session that crashes the shell, reaches the limit, removes an
app and changes the monitor count.

## Install

    make install DESTDIR=... PREFIX=/usr LAVENDER_PREFIX=/usr/lib/lavender

`make install` needs absolute `PREFIX`, `BINDIR`, `DATADIR` and `LAVENDER_PREFIX`. It
installs only Lavender files; nothing at a path that stock Plasma owns. `make check`
runs `sh -n` on the scripts and a Python 3 staged-install regression at a non-default prefix.
The installed `mytop-lavender-diagnose --build-only` checks the actual configured shell and
sibling helpers without collecting session logs or requiring RPM. It reports package versions
when RPM, dpkg or pacman knows the package, and otherwise reports that the version is not
recorded. This is not a certification that a complete desktop can start on that distribution.

Packaging is in the Carabiner repository (`packaging/mytop-desktop.spec`, subpackage
`lavender-session`), which builds this repository next to the compositor and the shared
session launcher.

## Container interface (proposal, not built)

OniiDroid (the Android app) selects a container; Lavender is the default desktop it installs into that
container when available. See [docs/CONTAINER-INTERFACE.md](docs/CONTAINER-INTERFACE.md).

## Lavender and Lilac previews

When the Fedora 45 Unstable package is published, install
`lavender-session` from the Mytop desktop RPM repository to add the
preview login entry. It uses the shared native session package, Lavender's own
`lavender-workspace` packages and the host's stock Plasma. The existing
`mytop-desktop-session` package provides the LXQt login entry.

Lavender installs beside stock KDE Plasma. See "Lavender beside stock Plasma"
below for what is private to Lavender and what is shared.

Select **Lavender (Preview)** in the display manager or run
`mytop-session --native-lavender` from a Linux TTY with the Lavender workspace packages,
Qt Wayland and the native compositor dependencies installed. The Mytop compositor starts
`plasmashell` on its own Wayland display. For a nested preview, use
`WLR_BACKENDS=wayland` from a Wayland session. The nested shell has a private
D-Bus session. The Lavender workspace packages give the Mytop desktop its own
panel and widget configuration while applications keep their usual settings.

The Lavender login entry and new taskbar launchers use the Lavender preview
icon. New layouts use the packaged wallpaper. The session starts without the
upstream Plasma splash and uses a Lavender-colored lock screen. The patched
shell's About page names Lavender, Onii Rainbow, and Onii Mediaworks and
credits KDE Plasma. Existing layouts keep their chosen wallpaper and launcher
settings. The greeter decides whether to render session icons.

With the matching Lilac workspace RPMs installed, select **Lilac
(Preview)** in the display manager or run `mytop-session --native-lilac` from
a Linux TTY. Its login entry and About window use the packaged neutral icon.
Lilac is the Linux mobile UI in Onii Rainbow. Its stock-shell fallback
keeps a separate configuration from Lavender. The compositor supervises
Plasma Shell, so the launcher disables the shell's own crash respawn. Press
**Super+Shift+E** to end the preview session with a current compositor.
For a preview started in a terminal, Ctrl+C in that terminal also exits.

Plasma's desktop and panels use layer shell. The stock task manager and
virtual desktop widgets expect KDE Wayland protocols. The Mytop patches
connect them to the compositor's private window and workspace interfaces.
The patched Mobile task switcher opens a window list on the current
workspace. The Mytop compositor provides session lock and desktop shortcuts.

The login automatically enables the private Wayland connection for tasks and
workspaces when the compositor supports it and the selected `plasmashell`
ships its matching `lavender-adapters-v1` marker beside it. Set
`MYTOP_LAVENDER_ADAPTERS=0` to disable the adapters or set it to `1` to use an
older patched build that has no marker. Stock Plasma starts on the regular
Wayland connection by default.
With the patched desktop shell, **Super+D** opens the panel menu.
If the shell cannot open a launcher, the shortcut uses Fuzzel when installed and passes the requested display.
KRunner is the fallback when Fuzzel is unavailable and the session bus is known.
**Super+Enter** opens Konsole when installed and falls back to Foot.
**Alt+Space** opens KRunner when it is installed and the compositor
supports the runner shortcut.
Volume and mute keys control the default PipeWire output when WirePlumber
and a compositor with audio shortcut support are available.

The adapter patches are based on KDE Plasma Workspace and Plasma Mobile
6.6.7. Configure the patched Workspace with
`-DMYTOP_EXT_WORKSPACE=ON` and
`-DMYTOP_WLR_PROTOCOLS_DIR=/path/to/wlr-protocols/unstable`. The first
option needs wayland-protocols 1.42 or newer. The second path must contain
`wlr-foreign-toplevel-management-unstable-v1.xml`. Use the patched
Workspace task-manager library with the patched Mobile shell. The
Mobile task button opens a window list on the current workspace when
the adapters are enabled.

The preview uses `xdg-desktop-portal-gtk` for file pickers and other
supported desktop dialogs. Screen capture and remote desktop portals are
unavailable in this preview. Windowcast's compositor-granted window sharing
uses its own integration.

## Lavender beside stock Plasma

Lavender never replaces a stock Plasma file. Each Lavender piece is its own
package under `/usr/lib/lavender` (a package-owned directory in the atomic
`/usr` tree, so it deploys and rolls back with the image; `/opt` is not part
of it), installed at the same relative path as the stock file it stands in
for:

| Package | Lavender files under `/usr/lib/lavender` | KDE original (untouched) |
| --- | --- | --- |
| `lavender-shell` | `bin/plasmashell` (started by absolute path), QML `com.oniimediaworks.rainbow.shell` | `/usr/bin/plasmashell` |
| `lavender-libkworkspace` | `librainbow-workspace.so.1`, QML `com.oniimediaworks.rainbow.workspace`, `.sessions` | `libkworkspace6`, `org.kde.kworkspace`, `org.kde.plasma.private.sessions` |
| `lavender-libtaskmanager` | `librainbow-taskmanager.so.1`, QML `com.oniimediaworks.rainbow.taskmanager` | `libtaskmanager`, `org.kde.taskmanager` |
| `lavender-kicker-plugin` | QML `com.oniimediaworks.rainbow.kicker` | `org.kde.plasma.private.kicker` |
| `lavender-desktop` (repo lavender-desktop) | shell package `com.oniimediaworks.lavender.desktop`, applets `com.oniimediaworks.lavender.*` | `org.kde.plasma.desktop`, `org.kde.plasma.kickoff` and others |

Rule (tracker #1013): no Lavender file has a KDE name, "even if they're the same code with only a
single line changed" (Mech). KDE and Lavender coexist on one install: KDE processes never load a
Lavender library, module or applet, and Lavender's own processes find Lavender's through RUNPATH
and their own QML and plugin paths. Everything not in the table (Plasma Workspace's other parts,
libplasma, Plasma Desktop's other applets, KWin, KDE Frameworks, Qt, KDE applications) is consumed
from the host unchanged.

`mytop-session --native-lavender` sources `mytop-lavender-env` and, for this
session only:

- adds `/usr/lib/lavender/lib64/qt6/qml` to `QML_IMPORT_PATH` and
  `QML2_IMPORT_PATH` and `/usr/lib/lavender/lib64/qt6/plugins` to
  `QT_PLUGIN_PATH`, for Lavender's own processes (the names there are unique, so
  nothing is replaced); `PATH` and `LD_LIBRARY_PATH` are not changed;
- prepends `/usr/lib/lavender/share` to `XDG_DATA_DIRS` and
  `/usr/lib/lavender/etc/xdg` to `XDG_CONFIG_DIRS`, keeping the host's
  directories and Flatpak exports after them so installed applications still
  appear;
- runs the compositor and shell on the user's login session bus (tracker
  #1004), through `mytop-lavender-bus-run`. That wrapper refuses to start while
  another desktop of this user holds the bus or the graphical session (one desktop
  at a time, like two Plasma sessions; it tells that desktop why), reports bus
  names that another session already owns (it never stops them), publishes only
  the XDG roots and directory lists to bus-activated services while the session
  runs, and puts the host's values back when it ends. A nested preview,
  `LAVENDER_PRIVATE_BUS=1` or a login with no user bus still uses a private bus
  (`dbus-run-session`);
- starts the native desktop shell (not Lilac, nested previews, the compositor or
  locker) in a user-manager scope when a user-owned login bus is available, so
  direct application children can join delegated container scopes. The shell
  retains its selected session bus and Wayland descriptor. Without a user
  manager the private-bus fallback still starts, with a diagnostic and limited
  container integration;
- points `XDG_CONFIG_HOME`, `XDG_DATA_HOME`, `XDG_STATE_HOME` and
  `XDG_CACHE_HOME` at `~/.local/share/lavender/session/{config,data,state,cache}`
  (`nested` instead of `session` for a nested preview, and a `-mobile` suffix
  for Lilac). Stock Plasma's `~/.config/plasma*`, `kdeglobals`, `kwinrc`,
  KScreen data and caches are not read or written;
- links the shared stores into that root (below).

Shared with KDE (tracker #1013, section D), linked to the host's own: KDE Connect
(`~/.config/kdeconnect`: one identity and one set of pairings), KWallet
(`~/.local/share/kwalletd`), keyrings, Flatpak user installs, Trash, user fonts, user app
launchers (`~/.local/share/applications`), the container stores, and the state of the two KDE
services a full KDE install starts with `graphical-session.target` (KUnifiedPush's push identity
`~/.config/KDE/kunifiedpush-distributor.conf`, Baloo's index `~/.local/share/baloo` and
`~/.config/baloofilerc`), and the lock screen's settings (`~/.config/kscreenlockerrc`: greeter theme,
wallpaper, timeouts), so they act the same in both desktops instead of keeping a second identity
or a second index. A private copy Lavender made
earlier is moved aside to `NAME.lavender-DATE`, never deleted. A nested preview does not share
KDE Connect, the wallet, keyrings, KUnifiedPush or Baloo, and does not start `kdeconnectd`.

A stock Plasma session of the same user does not see any of this: the
variables exist only in the process tree that `mytop-session` starts, the
login entry is the only file in `/usr/share/wayland-sessions`, and the
Lavender packages have no autostart entry, D-Bus service, systemd unit or
`ldconfig` registration.

Shared with stock Plasma, read-only:

- The keyboard layout. If Lavender has no `kxkbrc` yet, the layout, variant
  and options are read once from the host's `kxkbrc`, which is never opened for
  writing. Copy the file into `~/.local/share/lavender/session/config` to stop
  reading it.
- Mytop's own settings in `~/.config/mytop` (`lock-before-sleep`,
  `windowcast-launchers`, `enable-screencast`). They are not Plasma state.
- System-wide files: `/etc/xdg`, `/usr/share` and the stock Plasma packages.

Trade-offs of the login bus (private-bus sessions, nested previews, behave as
before):

- Services that are one per user (portals, notification daemon, kded,
  kglobalacceld) are shared with the login bus. A stock session that is still
  running owns those names, so Lavender logs the owner and starts without that
  feature instead of stopping it. Log out of the other desktop first.
- Services the bus starts on demand do not inherit Lavender's environment. The
  wrapper publishes the XDG roots, `XDG_DATA_DIRS` and `XDG_CONFIG_DIRS` while
  Lavender runs and restores the host's values at exit (also after SIGTERM).
  After a crash or power loss the values stay published until the next
  Lavender login or until the user manager stops. Library and QML paths are never
  published; paths left by older builds are cleaned at the next Lavender login.
- The Lavender-only service file in `<prefix>/share/dbus-1/services`
  (`org.kde.KSplash`, a no-op) is not seen by the login bus, so the stock
  splash service may start.
- The system bus, logind, PipeWire and PolicyKit are shared, so audio,
  power, networking and authentication keep working.
- Applications that keep their settings under `XDG_CONFIG_HOME` start with
  empty settings inside Lavender. Applications that use their own dotfiles in
  `HOME` keep theirs. There is no
  setting to share a directory; edit the roots in `mytop-lavender-env` for that.
- The experimental ScreenCast launch files still need the user bus and stay
  off in Lavender.

