#!/bin/sh
# Remove spaced-workspaces. Your config in ~/.config/spaced-workspaces is kept
# unless you pass --purge.
set -u
BIN="$HOME/.local/bin"
CONF="${XDG_CONFIG_HOME:-$HOME/.config}"

"$BIN/spaced-workspaces" stop >/dev/null 2>&1 || true
sleep 1
# Put every workspace's parked desktop icons back on the Desktop first.
"$BIN/spaced-workspaces" desktop-restore 2>/dev/null || true
rm -f "$BIN/spaced-workspaces" "$BIN/spaced-workspaces-settings" \
      "${XDG_DATA_HOME:-$HOME/.local/share}/applications/spaced-workspaces-settings.desktop" \
      "$CONF/autostart/spaced-workspaces.desktop"
rm -rf "${XDG_CACHE_HOME:-$HOME/.cache}/spaced-workspaces"
if [ "${1:-}" = "--purge" ]; then
    rm -rf "$CONF/spaced-workspaces"
    # Only remove the icon store if it is empty (desktop-restore emptied it).
    rmdir "${XDG_DATA_HOME:-$HOME/.local/share}/spaced-workspaces/desktops" \
          "${XDG_DATA_HOME:-$HOME/.local/share}/spaced-workspaces" 2>/dev/null || true
    echo "Removed spaced-workspaces and its configuration."
else
    echo "Removed spaced-workspaces. Config kept in $CONF/spaced-workspaces (use --purge to delete)."
fi
