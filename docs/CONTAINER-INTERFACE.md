# Installing Lavender as a container's default desktop (proposal, not built)

Status: design note. Nothing here is implemented. It records what OniiDroid needs from
this repository so the work can be done later without a second split.

Context: OniiDroid is technically desktop agnostic (the sway and LXQt sessions are kept),
but Lavender is the default desktop it installs into the selected container when
Lavender is available.

## Contract (proposed)

1. **Package.** The container image gets `lavender-session` (this repository, built by
   Carabiner) plus `lavender-workspace`. `lavender-session` requires
   `mytop-session-common`, so the shared launcher comes with it.
2. **Availability probe.** OniiDroid treats Lavender as available when
   `/usr/share/wayland-sessions/mytop-native-lavender.desktop` exists in the container
   and its `TryExec` target (`/usr/lib/lavender/bin/plasmashell`) is executable.
   A container without it keeps the previously selected desktop.
3. **Selection.** The default desktop is a single setting owned by OniiDroid's
   container configuration (value `lavender`, `sway` or `lxqt`). The launcher the
   container runs is `mytop-session --native-lavender`; this repository adds no
   selector of its own.
4. **Isolation.** Lavender keeps its private prefix, D-Bus session and configuration
   roots (see the README). Inside a container these stay under the container user's
   home. FibreWall confinement is decided by the container, not by the session files.

## Open questions

- Where the setting lives (container manifest or user config) and who writes it.
- Whether the installer is `mytop-containers` or an OniiDroid component.
- How a container without Wayland access to Carabiner starts Lavender. Nested mode is
  the only path exercised so far, and only in the `lavender-f45` test bed.
