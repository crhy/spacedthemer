# spacedthemer

Per-workspace wallpaper and conky for [Spaced Linux](https://github.com/crhy/spaced) (Devuan, MATE, Compiz cube). The full plan is in [issue #1](https://github.com/crhy/spacedthemer/issues/1); this repo currently ships the first slice: the `spaced-workspaces` daemon, its config, the installers and the two sample conkys from the issue.

## Install

```sh
./install.sh            # install to ~/.local/bin, enable at login, start now
./install.sh --no-start # install only
./uninstall.sh          # remove (--purge also deletes the config)
```

Spaced Linux does not ship conky, so the installer offers to run `sudo apt install conky-all`. Without it, wallpapers still switch and conkys are skipped.

## What the daemon does

* **Detection.** Compiz on Spaced uses one wide desktop split into a grid of cube faces, so `_NET_CURRENT_DESKTOP` stays 0. The daemon works out the face from `_NET_DESKTOP_VIEWPORT` and `_NET_DESKTOP_GEOMETRY` via libX11, and also handles real desktops (Marco). It reads X property-change events instead of polling, so it uses no CPU while idle.
* **Debounce.** Spinning past several faces quickly only applies the face you stop on.
* **Wallpaper.** Sets `org.mate.background picture-filename` (the same key Appearance Preferences uses). A wallpaper can also be a folder, which picks a random image each visit.
* **Conky.** Starts and stops only the conkys it launched itself. Conkys under `[all]` start once and are never restarted; a conky that crashes restarts the next time you enter its workspace.
* **Startup delay.** Waits `startup_delay` seconds after login so Spaced's theme monitor finishes first.

## Config

`~/.config/spaced-workspaces/config.ini`, created by `spaced-workspaces init`:

```ini
[general]
startup_delay = 3
debounce = 0.4

[all]
; conky = ~/.config/spaced-workspaces/conky/system.conkyrc

[default]
wallpaper = /usr/share/backgrounds/spaced/SpacedBack.jpg

[workspace 1]
; wallpaper = ~/Pictures/work.jpg
; wallpaper_options = zoom
; conky = ~/.config/spaced-workspaces/conky/clock.conkyrc
; on_enter = notify-send "Workspace 1"
```

Edit it by hand, then `spaced-workspaces reload`.

## Command line

```
spaced-workspaces current        # "workspace 2 of 4" (--json for scripts)
spaced-workspaces watch          # print face changes live
spaced-workspaces status | reload | stop
spaced-workspaces init [--force] # write/reset config.ini
spaced-workspaces run [--no-delay]
```

## Tests

```sh
python3 -m unittest discover -s tests
```

The suite uses a throwaway Xvfb (`tests/xharness.py`) and fake conky/gsettings binaries; no real desktop or conky install needed.

## Not yet shipped (later slices, in order)

1. Settings window (`spaced-workspaces-settings`, GTK).
2. Desktop icons per workspace (folder parking, private icons, hide, built-in icons).
3. Icon theme and mouse pointer per workspace.
4. Fonts per workspace (interface, title bar, monospace).
5. Apps menu (Brisk) icon per workspace.