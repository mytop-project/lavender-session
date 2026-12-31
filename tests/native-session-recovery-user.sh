#!/bin/bash
# CI only: the part of native-session-recovery.sh that runs as the test user on a private session bus.
# One table row per check in OUT/rows.txt; screenshots and logs in OUT.
set -uo pipefail

out=$1
rows="$out/rows.txt"
: > "$rows"
me=$(id -u)
row() {
  printf '| %s | %s | %s |\n' "$1" "$2" "$3" >> "$rows"; printf '%s: %s (%s)\n' "$1" "$2" "$3"
  if [ "$2" = fail ]; then processes; fi
}
processes() { # what is running, most frequent commands first
  echo "-- $(ps -u "$me" -o pid= | wc -l) processes of this user; most frequent:"
  ps -u "$me" -o comm= | sort | uniq -c | sort -rn | head -n 12
  echo "-- obexd started in the last 5 s: $( (for _ in 1 2 3 4 5 6 7 8 9 10; do pgrep -u "$me" -x obexd; sleep 0.5; done) | sort -u | wc -l)"
}
flat() { tr '\n|' ' /' | cut -c1-220; }
wait_for() { # seconds, command...
  local seconds=$1; shift
  for _ in $(seq 1 "$((seconds * 2))"); do
    if "$@" > /dev/null 2>&1; then return 0; fi
    sleep 0.5
  done
  return 1
}
shot() { grim "$1" 2>> "$out/grim.log"; }
changed() { compare -metric AE "$1" "$2" null: 2>&1 | awk 'NR == 1 { printf "%d\n", $1 }'; }
alive() { [ -n "$1" ] && kill -0 "$1" 2>/dev/null; }
shell_pid() { pgrep -u "$me" -n -x 'lavender-shell|plasmashell'; }
compositor_pid() { pgrep -u "$me" -n '^mytop-composit'; }
new_shell() { local p; p=$(shell_pid) && [ "$p" != "$1" ]; }
drew() { # check, before.png, after.png: the screen changed by at least 1%
  local pixels; pixels=$(changed "$2" "$3")
  [ "${pixels:-0}" -gt 20736 ]
}
session_logs() { cat "$out"/session-*.log 2>/dev/null; find "$HOME/.local" -name 'lavender-session.log*' -exec cat {} + 2>/dev/null; }
containments() { # the desktop containments Plasma saved, one "[Containments][N] plugin" per line
  local file
  # The Lavender shell package's own layout file (mytop-lavender-shell names it).
  file=$config/mytop-com.oniimediaworks.lavender.desktop-appletsrc
  [ -f "$file" ] || file=
  if [ -z "$file" ]; then
    echo "No *appletsrc under the nested profile or ~/.config; files Plasma wrote:" >&2
    find "$HOME/.local/share/lavender/nested" "$HOME/.config" -type f -name '*rc' 2>/dev/null | head -n 40 >&2
    return 1
  fi
  echo "Desktop layout file: $file" >&2
  grep -n '^\[Containments\]\[[0-9]*\]$\|^plugin=\|^lastScreen=' "$file" | head -n 20 >&2
  awk '/^\[Containments\]\[[0-9]+\]$/ { group = $0; next }
       /^\[/ { group = "" }
       group != "" && /^plugin=/ { print group, substr($0, 8) }' "$file" | sort -u
}
# On Fedora, systemd-coredump takes a crash and the process ends at once. This container has the runner's
# core handler, so KCrash would start DrKonqi and hold the crashed shell open; KDE_DEBUG=1 turns KCrash off.
start_session() { # outputs, log name
  KDE_DEBUG=1 WLR_WL_OUTPUTS=$1 WLR_RENDERER=pixman mytop-session --native-lavender > "$out/session-$2.log" 2>&1 &
  session_pid=$!
  compositor=
  shell=
  if wait_for 300 shell_pid; then shell=$(shell_pid); fi
  compositor=$(compositor_pid || true)
  [ -n "$shell" ] && [ -n "$compositor" ]
}
in_session() { # a program as an ordinary app of the Lavender session, on its public socket
  local socket
  socket=$(find "$XDG_RUNTIME_DIR" -maxdepth 1 -type s -regextype posix-extended -regex '.*/wayland-[0-9]+' \
    ! -name "$WAYLAND_DISPLAY" -printf '%f\n' | head -n1)
  setsid env "WAYLAND_DISPLAY=$socket" "$@" &
}
stop_session() { # end the nested session the way a logout does: SIGTERM to its compositor
  local pid
  for pid in $(pgrep -u "$me" '^mytop-composit'); do kill "$pid" 2>/dev/null; done
  kill "$session_pid" 2>/dev/null
  wait_for 40 bash -c "! pgrep -u $me '^mytop-composit' && ! pgrep -u $me -x 'lavender-shell|plasmashell'"
  pkill -u "$me" -x dolphin 2>/dev/null
  pkill -9 -u "$me" '^mytop-composit' 2>/dev/null
  sleep 2
}

echo "== Headless sway as the test desktop"
printf 'output HEADLESS-1 resolution 1920x1080\ndefault_border none\n' > "$XDG_RUNTIME_DIR/sway.conf"
WLR_BACKENDS=headless WLR_RENDERER=pixman WLR_LIBINPUT_NO_DEVICES=1 \
  sway -c "$XDG_RUNTIME_DIR/sway.conf" > "$out/sway.log" 2>&1 &
socket=
for _ in $(seq 1 50); do
  socket=$(find "$XDG_RUNTIME_DIR" -maxdepth 1 -type s -name 'wayland-*' ! -name '*.lock' -printf '%f\n' | head -n1)
  [ -n "$socket" ] && break
  sleep 0.2
done
if [ -z "$socket" ]; then
  row setup fail "the test desktop (sway) did not start; $(tail -n 3 "$out/sway.log" | flat)"
  exit 1
fi
export WAYLAND_DISPLAY=$socket
wlrctl pointer move 1 1
wtype -k Shift_L
shot "$out/0-empty.png"

# Lavender's nested preview profile. A login helper whose program is not installed, as after an app is removed.
config=$HOME/.local/share/lavender/nested/config
mkdir -p "$config/autostart"
printf '[Desktop Entry]\nType=Application\nName=Removed app\nExec=rainbow-ci-removed-app --tray\n' \
  > "$config/autostart/rainbow-ci-removed-app.desktop"

echo "== Lavender, nested, on two monitors"
if ! start_session 2 two-outputs; then
  row session fail "compositor ${compositor:-not running}, plasmashell ${shell:-not running} after 300 s; $(tail -n 4 "$out/session-two-outputs.log" | flat)"
  exit 1
fi
sleep 30
shot "$out/1-desktop.png"
if alive "$compositor" && alive "$shell" && drew session "$out/0-empty.png" "$out/1-desktop.png"; then
  row session pass "started on two monitors and drew"
else
  row session fail "compositor $(alive "$compositor" && echo running || echo gone), plasmashell $(alive "$shell" && echo running || echo gone); $(tail -n 4 "$out/session-two-outputs.log" | flat)"
  exit 1
fi

# The helper log folder, not the session log: the compositor and the helpers share that file, and its first
# lines can be overwritten.
if grep -qx 'skipped rainbow-ci-removed-app.desktop: rainbow-ci-removed-app is not installed' \
    "$HOME/.local/share/lavender/nested/state/lavender-autostart/skipped.log" 2>/dev/null; then
  row missing-app pass "login helper for a removed app skipped with a log line; session running"
else
  row missing-app fail "no skip line for the removed app's login helper; $(session_logs | grep -c 'Lavender autostart') autostart lines; $(ls "$config/autostart" 2>&1 | flat)"
fi

echo "== Stop cleanly, then start the same profile on one monitor"
sleep 15
stop_session
before=$(containments)
printf '%s\n' "$before" > "$out/containments-two-outputs.txt"
if ! start_session 1 one-output; then
  row topology fail "the session did not start on one monitor after two; $(tail -n 4 "$out/session-one-output.log" | flat)"
  exit 1
fi
sleep 30
shot "$out/3-one-output.png"
after=$(containments)
printf '%s\n' "$after" > "$out/containments-one-output.txt"
lost=$(comm -23 <(printf '%s\n' "$before") <(printf '%s\n' "$after") | grep -c . || true)
if [ -z "$before" ]; then
  row topology fail "no saved desktop layout after the two-monitor session"
elif ! alive "$compositor" || ! alive "$shell" || ! drew topology "$out/0-empty.png" "$out/3-one-output.png"; then
  row topology fail "one monitor after two: compositor $(alive "$compositor" && echo running || echo gone), plasmashell $(alive "$shell" && echo running || echo gone)"
elif [ "$lost" -ne 0 ]; then
  row topology fail "$lost saved desktop containments missing after starting on one monitor (containments-*.txt)"
else
  row topology pass "started and drew on one monitor after two; all $(printf '%s\n' "$before" | grep -c .) saved containments kept"
fi

processes
echo "== An open app, then the shell crashes"
in_session dolphin > "$out/dolphin.log" 2>&1
dolphin=
if wait_for 40 pgrep -u "$me" -x dolphin; then dolphin=$(pgrep -u "$me" -n -x dolphin); fi
sleep 5
first=$shell
kill -SEGV "$first"
if wait_for 60 new_shell "$first"; then
  shell=$(shell_pid)
  sleep 25
  shot "$out/2-after-shell-crash.png"
  if ! alive "$compositor"; then
    row shell-crash fail "the shell came back but the compositor ended"
  elif [ -n "$dolphin" ] && ! alive "$dolphin"; then
    row shell-crash fail "the shell came back but the open app (dolphin) ended"
  elif ! drew shell-crash "$out/0-empty.png" "$out/2-after-shell-crash.png"; then
    row shell-crash fail "the shell came back but the desktop did not draw"
  else
    row shell-crash pass "SIGSEGV to plasmashell: started again (pid $first to $shell), compositor and ${dolphin:+dolphin }still running, desktop drew"
  fi
else
  row shell-crash fail "no new plasmashell 60 s after SIGSEGV; compositor $(alive "$compositor" && echo running || echo gone); $(session_logs | grep '^Lavender: ' | tail -n 3 | flat)"
fi

echo "== More crashes within a minute reach the limit"
# Crash each new shell until one is not started again: with at most 3 starts in 60 s that takes two or
# three more crashes, depending on whether the session's first start is still inside the window.
for _ in 1 2 3; do
  current=$(shell_pid) || break
  kill -SEGV "$current"
  wait_for 30 new_shell "$current" || break
  sleep 3
done
if wait_for 60 bash -c "! kill -0 $compositor 2>/dev/null" &&
    session_logs | grep -Eq 'Lavender shell failed \(status [0-9]+\) 3 times within 60 s; not starting it again'; then
  row start-limit pass "after 3 starts within 60 s the next crash is not started again and the session ends, as plasma-plasmashell.service"
else
  row start-limit fail "compositor $(alive "$compositor" && echo still running || echo gone); $(session_logs | grep '^Lavender: ' | tail -n 4 | flat)"
fi
stop_session

exit 0
