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
| 1 | Touchpad and mouse settings: tap-to-click, natural scroll, pointer speed and profile, scroll and click method, disable while typing, left-handed | **done in unstable 109.1** (file-driven); hardware check open | The first thing anyone changes on a laptop | Carabiner reads `~/.config/mytop/input` and applies it per device (spec: carabiner `docs/input-config.md`) | G11 |
| 2 | Screen blanking (DPMS) for idle, lid close and the power key | **done in unstable 114.1**: `org_kde_kwin_dpms`, wake on input, docked lid-close panel switch-off. Power key still goes through Power Devil; hardware check open | Panel stays lit on battery after the lock | Serve `org_kde_kwin_dpms` per output; wake on input | G10 |
| 3 | `org.freedesktop.ScreenSaver` and idle lock | **done in unstable 114.1**: Inhibit/UnInhibit/Lock/ActiveChanged, forwarded to Power Devil's policy agent | Video players cannot keep the screen awake; apps cannot lock | Session-bus service owned by Carabiner, fed by the idle and lock state | G5 |
| 4 | Input settings UI: Mouse and Touchpad pages in Lavender Settings | missing, needs rank 1 | A config file is not a laptop feature | A settings page that writes the rank 1 file | G11 |
| 5 | Screenshots: Print key, Spectacle, portal Screenshot | missing. `org.kde.KWin.ScreenShot2` is absent | Basic everyday tool | Screenshot service on the private capture path | G7 |
| 6 | Hardware keys verified end to end: brightness, volume, mute, mic mute, media, Fn row, power key | partial. Global shortcut host exists; nobody verified XF86 keys reach Power Devil and the OSD | Every laptop has them | Key trace on the X13, then fix what drops | G2 |
| 7 | Night Light | missing. No gamma control or KNightTime sink | Comfort, expected on laptops | Carabiner color-temperature sink plus the `org.kde.KWin.NightLight` facade | G10 |
| 8 | Touchpad gestures: three and four finger workspace and overview swipes, pinch | **partly done in unstable 118.1**: pinch/hold/swipe forwarded to apps, three-finger swipe switches workspace. Four-finger overview waits on rank 10 | Muscle memory from Plasma and macOS | libinput gesture events routed to workspace switch and the window chooser | |
| 9 | Window snapping and quick tiling: edge snap, Meta+arrows, drag to edge | **partly done in unstable 118.1**: Super+Left/Right half tiles, Super+Down restore or minimize. Drag-to-edge snap open | Daily window management | Compositor-side half and quarter tiling | |
| 10 | Overview, thumbnails, show desktop | partial. Alt+Tab list exists; no overview, no thumbnails | Plasma's Present Windows habit | Show desktop through the task model, then overview | G4 |
| 11 | Popup roles for OSD, tooltips and notification placement | partial. Applet popups placed; other roles degrade | Volume and brightness OSD placement | Extend `plasma_shell.c` roles | G6 |
| 12 | Multi-output and fractional-scale device acceptance | open. Popup fix confirmed on the X13 only | Docks and external monitors | Acceptance run, then fixes | G1 |
| 13 | Screen sharing portal (ScreenCast) enabled | partial. Strict backend drafted, disabled until outline, PipeWire and lock cases are checked | Video calls | Verification runs | G7 |
| 14 | Lavender-styled lock screen | partial. Swaylock works | Looks unfinished | Themed locker | |
| 15 | Lilac: on-screen keyboard typing through input-method v1 | partial. Design in carabiner `docs/input-method-v1-design.md` | Touch use needs text entry | Follow the design | G8 |
| 16 | Lilac: home and task-switcher edge gestures beyond the tablet chooser, lock-screen overlay for calls and alarms | partial | Phone use | Edge-gesture feed, overlay policy | G9 |
| 17 | Lilac: mobile window listeners and envmanager port off KWin calls | missing | Lilac shell state | Patches in lilac-workspace | G4 |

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
