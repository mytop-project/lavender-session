# Lavender and Lilac desktop gaps, ranked

Written 2026-12-16 on `develop`. Goal: Lavender (desktop) and Lilac (mobile
shell) reach day-to-day parity with KDE Plasma. Pythia owns gaming mode and is
out of scope. The container and VM manager (environment create flow,
engine-contract, mytop-containers, the native runtime repository) belongs to
another lane; anything that needs it is listed under "Not this lane".

Evidence is source reading of `develop` in carabiner, lavender-session and
lavender-workspace, plus `lavender-workspace/docs/kwin-dependency-audit.md`
(early December, gaps G1 to G11) and the 2026-12-16 X13 feedback. Nothing here
was run on hardware by this lane. Status words: **missing** (absent from
source), **partial** (exists, known holes), **done** (merged on develop, device
acceptance may still be open).

Ranking is by daily laptop pain: what an ordinary person hits in the first hour
and every day after.

## Ranked gaps

| Rank | Gap | Status | Why it hurts | Smallest next piece | Audit ID |
| --- | --- | --- | --- | --- | --- |
| **P** | **Tablet mode like KDE's** (priority set by Mech 2026-12-17; worked next, ahead of rank 4 onward). Breakdown below | partial | Detachable and 2-in-1 laptops are unusable without it | See "Tablet mode track" | G3, G8, G9 |
| **D** | **Desktop-wide dark mode** (Mech 2026-12-17: one system setting that the shell, apps and toolkits follow, KDE-style). Pieces: Lavender Settings colour-scheme switch writing `kdeglobals` and running the look-and-feel tool; `org.freedesktop.portal.Settings` `color-scheme` served by the KDE portal so GTK, Firefox and libadwaita apps follow; Environment Manager and Lilac read the same value; optional day/night schedule tied to Night Light | not started; needs a read of what lavender-settings and the portal config already do | Apps and the Environment Manager look wrong against a dark shell | after tablet mode | G11 |
| 1 | Touchpad and mouse settings: tap-to-click, natural scroll, pointer speed and profile, scroll and click method, disable while typing, left-handed | **done in unstable 109.1** (file-driven); hardware check open | The first thing anyone changes on a laptop | Carabiner reads `~/.config/mytop/input` and applies it per device (spec: carabiner `docs/input-config.md`) | G11 |
| 2 | Screen blanking (DPMS) for idle, lid close and the power key | **done in unstable 114.1**: `org_kde_kwin_dpms`, wake on input, docked lid-close panel switch-off. Power key still goes through Power Devil; hardware check open | Panel stays lit on battery after the lock | Serve `org_kde_kwin_dpms` per output; wake on input | G10 |
| 3 | `org.freedesktop.ScreenSaver` and idle lock | **done in unstable 114.1**: Inhibit/UnInhibit/Lock/ActiveChanged, forwarded to Power Devil's policy agent | Video players cannot keep the screen awake; apps cannot lock | Session-bus service owned by Carabiner, fed by the idle and lock state | G5 |
| 4 | Input settings UI: Mouse and Touchpad pages in Lavender Settings | missing, needs rank 1 | A config file is not a laptop feature | A settings page that writes the rank 1 file | G11 |
| 5 | Screenshots: Print key, Spectacle, portal Screenshot | **partly done in unstable 143**: Print saves the display under the pointer to `~/Pictures/Screenshots` through a private capture helper. Spectacle and `org.kde.KWin.ScreenShot2`, region and window capture, and the portal Screenshot are still open |
| 6 | Hardware keys verified end to end: brightness, volume, mute, mic mute, media, Fn row, power key | partial. Global shortcut host exists; nobody verified XF86 keys reach Power Devil and the OSD | Every laptop has them | Key trace on the X13, then fix what drops | G2 |
| 7 | Night Light | **partly done in unstable 142.1**: kwinrc settings, gamma ramps, `org.kde.KWin.NightLight`, `reconfigure`. Uses fixed night hours until the Night Time service schedule (sunrise and sunset) is wired in |
| 8 | Touchpad gestures: three and four finger workspace and overview swipes, pinch | **partly done in unstable 118.1**: pinch/hold/swipe forwarded to apps, three-finger swipe switches workspace. Four-finger overview waits on rank 10 | Muscle memory from Plasma and macOS | libinput gesture events routed to workspace switch and the window chooser | |
| 9 | Window snapping and quick tiling: edge snap, Meta+arrows, drag to edge | **partly done in unstable 118.1**: Super+Left/Right half tiles, Super+Down restore or minimize. Drag-to-edge snap open | Daily window management | Compositor-side half and quarter tiling | |
| 10 | Overview, thumbnails, show desktop | **show desktop done in unstable 138.1** (`org.kde.KWin.showDesktop`, the panel button). Overview and thumbnails open |
| 11 | Popup roles for OSD, tooltips and notification placement | partial. Applet popups placed; other roles degrade | Volume and brightness OSD placement | Extend `plasma_shell.c` roles | G6 |
| 12 | Multi-output and fractional-scale device acceptance | open. Popup fix confirmed on the X13 only | Docks and external monitors | Acceptance run, then fixes | G1 |
| 13 | Screen sharing portal (ScreenCast) enabled | partial. Strict backend drafted, disabled until outline, PipeWire and lock cases are checked | Video calls | Verification runs | G7 |
| 14 | Lavender-styled lock screen | partial. Swaylock works | Looks unfinished | Themed locker | |
| 15 | Lilac: on-screen keyboard typing through input-method v1 | partial. Design in carabiner `docs/input-method-v1-design.md` | Touch use needs text entry | Follow the design | G8 |
| 16 | Lilac: home and task-switcher edge gestures beyond the tablet chooser, lock-screen overlay for calls and alarms | partial | Phone use | Edge-gesture feed, overlay policy | G9 |
| 17 | Lilac: mobile window listeners and envmanager port off KWin calls | missing | Lilac shell state | Patches in lilac-workspace | G4 |

## Tablet mode track (priority)

Goal: recreate what KDE's tablet mode does, then tie it into Lilac. KDE's
behaviour, from `kwin/src/tabletmodemanager.cpp` and its consumers: tablet mode
is *available* when libinput reports a tablet-mode switch, or a touch device
exists with no pointer device; it is *engaged* when the switch is on; a setting
overrides it (auto, on, off). Consumers read `org.kde.KWin.TabletModeManager`:
KScreen (rotation and auto-rotate), the portal setting `org.kde.TabletMode`
(Breeze and Kirigami touch sizing), and the on-screen keyboard.

| Step | Piece | Status |
| --- | --- | --- |
| T1 | Detect available and engaged (switch events, touch and pointer devices, 500 ms debounce) and publish them over `mytop_form_factor_v1` | done (G3) |
| T2 | `org.kde.KWin.TabletModeManager` answered on the session bus so KScreen and the portal work unmodified | done in the KWin facade; X13 acceptance open |
| T3 | Touch window policy: new windows open maximized on the touch profile, tablet window chooser from the left edge | done; the docked profile is only ever requested, never detected |
| T4 | User override auto, on or off, persisted, with a toggle in Lavender Settings and the tray | **override persisted in unstable 120.2** (`~/.config/mytop/tablet-mode`). The settings and tray toggle are open |
| T5 | Dock detection | **done in unstable 133.1**: tablet mode with an external display is the docked profile; the tablet switch already follows keyboard detach |
| T6 | Auto-rotate from the accelerometer (iio-sensor-proxy) with a rotation lock | **done in unstable 128.1**; lock file `~/.config/mytop/rotation-lock`; needs the X13 or a convertible to verify |
| T7 | On-screen keyboard that appears when a text field gains focus and hides on blur (G8) | partial, input-method v1 design only |
| T8 | Touch edge gestures: bottom edge home, top edge notifications, right edge overview (G9; left edge chooser is done) | partial |
| T9 | Internal keyboard and touchpad ignored while engaged | to verify; libinput does this for devices that group with the switch |
| T10 | Touch-sized Plasma shell in tablet mode (panel, task manager, system tray) | to verify on the X13 once T2 is accepted; needs Lavender shell patches if Breeze does not follow the portal setting |

### Lilac tie-in

Lilac is Lavender's mobile shell and reads the same signal: the touch profile is
the Lilac profile. Plan: Carabiner stays the one source of truth (T1 to T6);
Lilac's environment settings stop calling KWin effects and scripts and send one
`set_profile` request instead (`plasma-mobile` `envmanager`, audit G3 item 3);
the Lilac task switcher and home gestures use the T8 edge feed.

**Decided (Mech, 2026-12-17):** follow KDE's behaviour. Lavender stays the desktop shell in
tablet mode, with touch sizing and the on-screen keyboard. There is no session hand-off to Lilac.

## Done and not repeated here

Output management and the display arrangement file (G1), the global shortcut
host (G2), form factor and tablet mode (G3), applet popup placement, the Alt+Tab
list and the tablet window chooser (G9 first slice), session lock and sleep veil.

## Not this lane

Needs the container and VM manager, so skipped: environment creation and
enrollment, virtualization controls in Settings, Distrobox launch (tracker #994),
engine-contract, mytop-containers, the native runtime repository.

## Rules for working this list

Work in rank order, one small piece at a time, on `develop`. Shared code goes in
a shared library with a checked-in API spec. Format and file specs live next to
the code that reads them. Builds and tests run in CI only.

## Priority order from the owner (2026-12-17)

1. Display management and scaling. Design: tracker `coordination/design/lavender/display-management-and-scaling.md`.
2. Power. Design: tracker `coordination/design/lavender/power-management.md`.
3. Then the rest of this list (dark mode, input settings, and so on).

Design notes and shared context live in the tracker repo, not here. This file stays the gap list.
