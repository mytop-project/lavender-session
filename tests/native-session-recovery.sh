#!/bin/bash
# CI only (.github/workflows/checks.yml): a disposable native Lavender session that checks session recovery.
#
#   native-session-recovery.sh SOURCE_DIR CARABINER_PACKAGING_DIR OUT_DIR   (root, in a fedora:45 container)
#
# Installs onii-lavender-desktop from the published Onii Rainbow Unstable repository (stock Plasma first, at the
# versions Carabiner pins), lays this checkout's session files over the packaged ones with make install, and runs
# native-session-recovery-user.sh as an ordinary user on a private session bus. Lavender runs nested in a headless
# sway with software rendering, as Carabiner's session check does: this proves recovery behaviour, not how the
# desktop renders on hardware, and not the direct-login path (logind, DRM), which is openQA's.
set -euo pipefail

src=$(cd "$1" && pwd)
packaging=$(cd "$2" && pwd)
out=$(mkdir -p "$3" && cd "$3" && pwd)
here=$(cd "$(dirname "$0")" && pwd)

# shellcheck source=/dev/null
. "$packaging/lavender-lockstep.env"
dnf() { command dnf --disablerepo=fedora-cisco-openh264 --setopt=retries=10 "$@"; }
sed 's/^enabled=0$/enabled=1/' "$packaging/onii-rainbow-unstable.repo" > /etc/yum.repos.d/onii-rainbow-unstable.repo
summary_fail() {
  printf '| install | fail | %s |\n' "$1" > "$out/rows.txt"
  { echo "### Lavender session recovery (nested in headless sway, Fedora 45)"; echo; echo "| Check | Result | Detail |";
    echo "|---|---|---|"; cat "$out/rows.txt"; } | tee "$out/summary.md"
  [ -z "${GITHUB_STEP_SUMMARY:-}" ] || cat "$out/summary.md" >> "$GITHUB_STEP_SUMMARY"
  exit 1
}

echo "== Install Lavender from the published Unstable repository"
if ! {
  dnf -y install make sway grim ImageMagick procps-ng dbus-daemon dbus-tools systemd util-linux wlrctl wtype \
    "plasma-workspace-$LAVENDER_DESKTOP_PLASMA" "plasma-desktop-$LAVENDER_DESKTOP_PLASMA" \
    "qt6-qtbase-$LAVENDER_DESKTOP_QT_SERIES.*" "qt6-qtwayland-$LAVENDER_DESKTOP_QT_SERIES.*" &&
  dnf -y install onii-lavender-desktop dolphin
} > "$out/install.log" 2>&1; then
  tail -n 40 "$out/install.log"
  summary_fail "dnf could not install onii-lavender-desktop from the Unstable repository (install.log)"
fi
rpm -q onii-lavender-desktop onii-carabiner lavender-session | tee "$out/packages.txt"
# Whether the published package already carries the supervisor (before this checkout's files go over it).
if rpm -ql lavender-session | grep -qx /usr/share/mytop-session/mytop-lavender-supervise; then
  echo "(published lavender-session includes mytop-lavender-supervise)" | tee -a "$out/packages.txt"
fi

echo "== This commit's session files over the packaged ones"
if ! make -C "$src" install PREFIX=/usr LAVENDER_PREFIX=/usr/lib/lavender > "$out/overlay.log" 2>&1 ||
    ! test -x /usr/share/mytop-session/mytop-lavender-supervise; then
  cat "$out/overlay.log"
  summary_fail "make install of this commit failed (overlay.log)"
fi
echo "${SOURCE_SHA:-this checkout}" > "$out/source.txt"

useradd -m lavender-ci
uid=$(id -u lavender-ci)
install -d -m 700 -o lavender-ci -g lavender-ci "/run/user/$uid"
chmod 777 "$out"
set +e
runuser -u lavender-ci -- env -i HOME=/home/lavender-ci USER=lavender-ci LOGNAME=lavender-ci SHELL=/bin/bash \
  PATH=/usr/local/bin:/usr/bin:/bin XDG_RUNTIME_DIR="/run/user/$uid" LANG=C.UTF-8 \
  dbus-run-session -- bash "$here/native-session-recovery-user.sh" "$out" > "$out/user.log" 2>&1
status=$?
set -e
pkill -u lavender-ci 2>/dev/null || true
sleep 3
pkill -9 -u lavender-ci 2>/dev/null || true
cat "$out/user.log"
{
  echo "### Lavender session recovery (nested in headless sway, Fedora 45)"
  echo
  echo "Packages: $(tr '\n' ' ' < "$out/packages.txt"); session files from $(cat "$out/source.txt")"
  echo
  echo "| Check | Result | Detail |"
  echo "|---|---|---|"
  cat "$out/rows.txt" 2>/dev/null
  echo
  echo "Software rendering, nested in headless sway on a GPU-less runner. Not a hardware or direct-login check."
} | tee "$out/summary.md"
[ -z "${GITHUB_STEP_SUMMARY:-}" ] || cat "$out/summary.md" >> "$GITHUB_STEP_SUMMARY"
if [ "$status" -ne 0 ] || grep -q '| fail |' "$out/rows.txt" 2>/dev/null; then exit 1; fi
