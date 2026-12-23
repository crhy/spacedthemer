#!/bin/sh
# Install spaced-workspaces for the current user (no root needed, except for
# installing conky if it is missing).
#
#   ./install.sh            install, enable at login, start now
#   ./install.sh --no-start install only
set -eu

HERE="$(cd "$(dirname "$0")" && pwd)"
BIN="$HOME/.local/bin"
APPS="${XDG_DATA_HOME:-$HOME/.local/share}/applications"
CONF="${XDG_CONFIG_HOME:-$HOME/.config}"
CFGDIR="$CONF/spaced-workspaces"
AUTOSTART="$CONF/autostart/spaced-workspaces.desktop"
START=1
[ "${1:-}" = "--no-start" ] && START=0

echo "Installing spaced-workspaces..."

# Keep a copy of whatever version is being replaced.
if [ -e "$BIN/spaced-workspaces" ]; then
    OLD="${XDG_DATA_HOME:-$HOME/.local/share}/spaced-workspaces/backup/$(date +%Y%m%d-%H%M%S)"
    mkdir -p "$OLD"
    cp -p "$BIN/spaced-workspaces" "$BIN/spaced-workspaces-settings" "$CFGDIR/config.ini" "$OLD/" 2>/dev/null || true
    echo "Your current version and config are saved in $OLD"
fi

mkdir -p "$BIN" "$APPS" "$CFGDIR/conky" "$(dirname "$AUTOSTART")"
install -m 755 "$HERE/spaced-workspaces" "$BIN/spaced-workspaces"
install -m 755 "$HERE/spaced-workspaces-settings" "$BIN/spaced-workspaces-settings"

for f in "$HERE"/conky/*.conkyrc; do
    dest="$CFGDIR/conky/$(basename "$f")"
    [ -e "$dest" ] || install -m 644 "$f" "$dest"
done

sed "s#@BIN@#$BIN#g" "$HERE/spaced-workspaces-settings.desktop" > "$APPS/spaced-workspaces-settings.desktop"

cat > "$AUTOSTART" <<EOF
[Desktop Entry]
Type=Application
Name=Spaced Workspaces
Comment=Per-workspace wallpaper, conky, icons and pointer
Exec=$BIN/spaced-workspaces run
Icon=preferences-desktop-wallpaper
X-MATE-Autostart-Delay=2
X-GNOME-Autostart-enabled=true
NoDisplay=false
EOF

"$BIN/spaced-workspaces" init >/dev/null

if ! command -v conky >/dev/null 2>&1; then
    echo
    echo "Conky is not installed (Spaced Linux does not ship it by default)."
    printf "Install it now with 'sudo apt install conky-all'? [Y/n] "
    read -r ans || ans=n
    case "$ans" in
        n|N) echo "Skipped. Wallpapers will still switch; conkys need: sudo apt install conky-all" ;;
        *) sudo apt-get install -y conky-all || echo "conky install failed; install it later with: sudo apt install conky-all" ;;
    esac
fi

if ! command -v mpv >/dev/null 2>&1; then
    echo
    echo "mpv is not installed. It is only needed for live video wallpapers:"
    echo "  sudo apt install mpv"
fi

if [ "$START" = 1 ] && [ -n "${DISPLAY:-}" ]; then
    "$BIN/spaced-workspaces" stop >/dev/null 2>&1 || true
    sleep 1
    nohup "$BIN/spaced-workspaces" run --no-delay >/dev/null 2>&1 &
    echo "Started. Spin the cube (Ctrl+Alt+Left/Right) to try it."
fi

echo
echo "Done."
echo "  Settings:  menu > Preferences > Spaced Workspaces"
echo "             or run: $BIN/spaced-workspaces-settings"
echo "  Config:    $CFGDIR/config.ini"
echo "  Log:       ${XDG_CACHE_HOME:-$HOME/.cache}/spaced-workspaces/spaced-workspaces.log"
