PREFIX ?= /usr
BINDIR ?= $(PREFIX)/bin
DATADIR ?= $(PREFIX)/share
SESSIONDIR ?= $(DATADIR)/wayland-sessions
# Lavender's own Plasma files and session settings. Stock Plasma owns nothing here.
LAVENDER_PREFIX ?= /usr/lib/lavender
# The shared launcher is installed by mytop-session-common from the Carabiner repository.
SESSION_EXEC ?= $(BINDIR)/mytop-session
SESSION_DATADIR ?= $(DATADIR)/mytop-session

.PHONY: install check
install:
	@case "$(LAVENDER_PREFIX)" in /*) ;; *) echo 'LAVENDER_PREFIX must be absolute for the Lavender session.' >&2; exit 1;; esac
	@case "$(BINDIR)" in /*) ;; *) echo 'BINDIR must be absolute for desktop launchers.' >&2; exit 1;; esac
	@case "$(DATADIR)" in /*) ;; *) echo 'DATADIR must be absolute for session assets.' >&2; exit 1;; esac
	@case "$(SESSIONDIR)" in /*) ;; *) echo 'SESSIONDIR must be absolute for display manager entries.' >&2; exit 1;; esac
	@case "$(SESSION_DATADIR)" in /*) ;; *) echo 'SESSION_DATADIR must be absolute.' >&2; exit 1;; esac
	install -d "$(DESTDIR)$(SESSION_DATADIR)" "$(DESTDIR)$(SESSIONDIR)"
	install -D -m 644 mytop-lavender-portals.conf "$(DESTDIR)$(LAVENDER_PREFIX)/share/xdg-desktop-portal/mytop-lavender-portals.conf"
	lavender_path=$$(printf '%s' "$(LAVENDER_PREFIX)" | sed 's/[&|]/\\&/g'); \
		sed "s|@LAVENDER_PREFIX@|$$lavender_path|g" mytop-lavender-env > "$(DESTDIR)$(SESSION_DATADIR)/mytop-lavender-env"
	chmod 644 "$(DESTDIR)$(SESSION_DATADIR)/mytop-lavender-env"
	install -m 755 mytop-lavender-shell mytop-lavender-supervise mytop-lavender-user-scope mytop-lavender-launcher mytop-lavender-lock mytop-lavender-autostart mytop-lavender-power-check mytop-lavender-diagnose mytop-lavender-bus-run "$(DESTDIR)$(SESSION_DATADIR)/"
	install -D -m 644 lavender-share/dbus-1/services/org.kde.KSplash.service "$(DESTDIR)$(LAVENDER_PREFIX)/share/dbus-1/services/org.kde.KSplash.service"
	install -D -m 644 lavender-config/plasma-welcomerc "$(DESTDIR)$(LAVENDER_PREFIX)/etc/xdg/plasma-welcomerc"
	set -e; session_path=$$(printf '%s' "$(SESSION_EXEC)" | sed 's/[&|]/\\&/g'); \
	lavender_path=$$(printf '%s' "$(LAVENDER_PREFIX)" | sed 's/[&|]/\\&/g'); \
	sed -e "s|@MYTOP_SESSION_EXEC@|$$session_path|g" -e "s|@LAVENDER_PREFIX@|$$lavender_path|g" mytop-native-lavender.desktop > "$(DESTDIR)$(SESSIONDIR)/mytop-native-lavender.desktop"; \
	chmod 644 "$(DESTDIR)$(SESSIONDIR)/mytop-native-lavender.desktop"
	install -D -m 644 mytop-preview.svg "$(DESTDIR)$(DATADIR)/icons/hicolor/scalable/apps/mytop-preview.svg"
	install -m 644 lavender-wallpaper.svg "$(DESTDIR)$(SESSION_DATADIR)/"
	install -D -m 644 systemd/lavender-session.target "$(DESTDIR)$(PREFIX)/lib/systemd/user/lavender-session.target"
	install -D -m 644 systemd/10-lavender-session.conf "$(DESTDIR)$(PREFIX)/lib/systemd/user/drkonqi-coredump-launcher@.service.d/10-lavender-session.conf"

check:
	@for f in mytop-lavender-shell mytop-lavender-supervise mytop-lavender-user-scope mytop-lavender-launcher mytop-lavender-lock mytop-lavender-autostart mytop-lavender-env mytop-lavender-power-check mytop-lavender-diagnose mytop-lavender-bus-run; do /bin/sh -n "$$f" || exit 1; done
	python3 tests/portable-install.py
	python3 tests/autostart-entry.py
	python3 tests/launcher-routing.py
	python3 tests/supervise.py
	python3 tests/autostart-recovery.py
	python3 tests/shell-identity.py
