# mytop-lavender-supervise: interface

The one place Lavender restarts a session component after a failure. Both users in this
repository call it: `mytop-lavender-shell` (the desktop shell) and `mytop-lavender-autostart`
(login helpers that stock Plasma runs as systemd user units). Compare a change against this
page before changing the script, and change this page with it.

Installed as `$(SESSION_DATADIR)/mytop-lavender-supervise` (normally
`/usr/share/mytop-session/`), next to the other session helpers. POSIX `sh`; needs `/proc`.

## Synopsis

    mytop-lavender-supervise [--name NAME] [--burst N] [--interval SECONDS] [--delay SECONDS]
                             [--while-pid PID] [--hand-over-socket] [--private-connect HELPER]
                             -- COMMAND [ARG...]

| Option | Default | Meaning |
| --- | --- | --- |
| `--name NAME` | `component` | Name used in log lines. |
| `--burst N` | `5` | At most N starts (the first one included) within `--interval`. N ≥ 1. |
| `--interval SECONDS` | `10` | Window for `--burst`, whole seconds. |
| `--delay SECONDS` | `0.1` | Pause before a restart (`sleep` syntax; falls back to 1 s). |
| `--while-pid PID` | none | Restart only while this process lives. Identified by PID and start time, so a reused PID or a zombie does not count. |
| `--hand-over-socket` | off | Only the first start keeps the compositor's private Wayland connection (`WAYLAND_SOCKET`, fd 3 or 4). After that start begins, the supervisor closes its own copy and unsets the variable, so the compositor sees that connection close when the first start ends, and later starts use `WAYLAND_DISPLAY`. |
| `--private-connect HELPER` | none | With `--hand-over-socket` and Carabiner's reconnection channel (`MYTOP_PRIVATE_RECONNECT_FD`, fd 5–9), each start after the first runs as `HELPER -- COMMAND`, with the channel, so it gets a new private connection (Carabiner's `mytop-private-connect`). A missing or non-executable HELPER: later starts use `WAYLAND_DISPLAY` as before. |

Defaults are systemd's: `StartLimitBurst=5`, `StartLimitIntervalSec=10s`, `RestartSec=100ms`.

## Behaviour

COMMAND runs as a child. When it ends:

| How it ended | What happens | Supervisor exit status |
| --- | --- | --- |
| Status 0 | Not restarted | 0 |
| SIGHUP, SIGINT, SIGPIPE or SIGTERM (status 129, 130, 141, 143) | Not restarted (systemd's clean signals) | same status |
| Any other status or signal, `--while-pid` process gone | Not restarted | the component's status |
| Any other status or signal, N starts already within the interval | Not restarted; logs `NAME failed (status S) N times within I s; not starting it again` | the component's status |
| Any other status or signal otherwise | Logs `NAME crashed (signal G); starting it again` or `NAME exited with status S; starting it again`, waits `--delay`, starts it again | (keeps running) |

SIGHUP, SIGINT and SIGTERM sent to the supervisor are passed to the running component; the
supervisor then exits with the component's status and starts nothing more.

Log lines go to standard error and start with `Lavender: `.

The reconnection channel stays with the supervisor alone: it unsets `MYTOP_PRIVATE_RECONNECT_FD` at start, every
start gets the descriptor closed, and only HELPER gets it, for one request. So no program the shell starts can ask
for the shell's connection.

Exit status 2: usage error (unknown option, missing COMMAND, non-numeric or zero `--burst`).

## Callers and their limits

| Caller | Limits | Matches |
| --- | --- | --- |
| `mytop-lavender-shell` | `--burst 3 --interval 60 --delay 0.1 --while-pid $PPID --hand-over-socket --private-connect <libexec>/mytop-private-connect` (next to `mytop-compositor`, or `$MYTOP_PRIVATE_CONNECT`) | plasma-workspace `plasma-plasmashell.service` (`Restart=on-failure`, `StartLimitBurst=3`, `StartLimitIntervalSec=60s`) |
| `mytop-lavender-autostart`, entries with `X-systemd-skip=true` | `--burst 5 --interval 10 --delay 0.1 --while-pid $LAVENDER_SESSION_PID` | the helpers' own systemd units (`Restart=on-failure`, systemd's default start limit) |

## Turning it off

`LAVENDER_RESTART=0` in the session's environment makes both callers start their components once,
without the supervisor (the behaviour before it existed): the session ends when the shell exits,
and a crashed helper stays down.

## The shell's private connection after a restart

Carabiner first handed the shell its private connection once per login, so a shell started again
came back on the public socket without the globals Carabiner offers only to the private client (the
task manager's window list, workspace list, shell lock request, clipboard watching). Since tracker
#1031/#1040 Carabiner also gives the desktop session a reconnection channel; a restart through
`--private-connect` gets a new private connection, at most 3 within 60 s and only while no private
client is connected. With an older Carabiner (no `MYTOP_PRIVATE_RECONNECT_FD`) the old limit stays.
