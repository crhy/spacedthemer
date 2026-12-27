# Spaced Workspaces

Created and maintained by [@Logansfury](https://github.com/Logansfury), with [@crhy](https://github.com/crhy) for [Spaced Linux](https://github.com/crhy/spaced), which ships it as the package `spaced-themer`. Both use the files in this repository. Licence: [rhY License 1.0](LICENSE).

Give each workspace its own wallpaper (picture, slideshow or live video), conky widgets, desktop icons, icon theme, mouse pointer, fonts, apps menu icon and panel. Built for **Spaced Linux 11.26** (Devuan Ceres, MATE, Compiz).

## Install

```sh
tar xzf spaced-workspaces-1.7.0.tar.gz
cd spaced-workspaces
./install.sh
```

The installer puts the app in `~/.local/bin`, adds **Spaced Workspaces** to the menu (Preferences), turns on start at login, and starts it now. Spaced Linux doesn't ship conky, so the installer offers to run `sudo apt install conky-all`.

Out of the box it uses four of Spaced's own backgrounds, one per cube face. It also puts a system monitor on workspace 1 and a large clock on workspace 2. Change any of this in the settings window.

## How it works on Spaced Linux

* **Detection.** Compiz does not use real "desktops". Spaced sets up one wide desktop split into a 4×1 grid of viewports (the cube faces), so `_NET_CURRENT_DESKTOP` is always 0. The app works out the face from `_NET_DESKTOP_VIEWPORT` and `_NET_DESKTOP_GEOMETRY`. It also handles real desktops, so it still works under Marco or if you change the cube size. It gets X property-change events through libX11 instead of polling, so it uses no CPU while idle.
* **Debounce.** If you spin the cube past several faces quickly, only the face you stop on gets applied.
* **Wallpaper.** It sets `org.mate.background picture-filename`, the same key Appearance Preferences and Spaced's theme switcher use. Caja draws the change right away. A wallpaper can also be a **folder**, in which case it picks a random image each time you enter the workspace.
* **Conky.** It only starts and stops conkys that it launched itself, and never touches any you run by hand. Conkys listed under **Every workspace** start once and are never restarted. A conky that crashes is restarted the next time you enter its workspace.
* **Theme monitor.** It waits `startup_delay` seconds after login, so Spaced's `spaced-theme-monitor` can finish restoring your saved wallpaper first. When it stops, it puts back the wallpaper you had before.

## Slideshow and live video wallpaper

The **Wallpaper** section of each workspace page has three tabs. A ✓ marks the one in use; a video wins over a slideshow, and a slideshow over the picture.

* **Slideshow**: add pictures or folders and choose how many seconds each is shown, in order or at random.
* **Live video**: choose a video to loop as the wallpaper, or a folder to play all its videos in random order. This needs mpv (`sudo apt install mpv`).

The **Every workspace** page sets a video for all workspaces that don't have their own, how videos fit the screen, whether each monitor plays the video or it spans all of them, and whether its sound plays (off by default).

* The video plays above Caja's desktop, so it **covers the desktop icons**. Clicks still go through to the desktop. Conkys, the panel and windows stay in front.
* It only plays on the workspaces that use it. If two workspaces use the same video, it carries on without restarting.
* Playing on each monitor uses one mpv per monitor.

Every install saves the version it replaces, with your config, in `~/.local/share/spaced-workspaces/backup/`.

## Desktop icons per workspace

**Desktop files from a folder.** On a workspace's page, click **Choose files folder…** under *Desktop icons* and select a folder of your own files and shortcuts, for example `~/Desktops/Work`. The files and launchers in that folder become the desktop icons on that workspace. This is not for icon themes; see the next section for those.

* Caja can only draw `~/Desktop`, so while you are on that workspace the folder's items are moved onto the desktop. The folder looks empty until you leave, and then they go back into it.
* Anything you add to the desktop while on that workspace ends up in the folder.
* Several workspaces can share one folder.
* The folder must be inside your home folder. It can't be your home folder itself or the Desktop.

**Workspaces without a folder** show your normal desktop. You can instead give each of them its own private icons: on the **Every workspace** page, tick **Workspaces without a chosen folder each get their own private desktop icons**, or set `per_workspace_desktop = true`. Private icons are kept in `~/.local/share/spaced-workspaces/desktops/workspace-N/`. When you first turn this on, your current icons go to workspace 1.

Items listed under **Always keep on every workspace** never move. By default that's the installer launcher.

**Nothing is ever deleted or overwritten.** If two names clash, one gets a `(2)` added. Clearing every folder and unticking the box, or uninstalling, puts everything back: folder items return to their folders and your normal desktop comes back. `spaced-workspaces desktop-restore` does the same by hand.

**Which icons show:** each workspace can also **Hide all icons**. This moves the icons away while you're on that workspace; Caja's desktop stays running. Each workspace can also choose which of Caja's built-in icons appear: Computer, Home folder, Trash, Mounted drives and Network.

## Icon theme per workspace

Pick an icon theme for each workspace from the **Icon theme** list (both MATE's setting and GNOME's copy are changed, so Flatpak and GTK4 apps follow too), or click **Browse…** to select a theme folder (it opens in `/usr/share/icons`). The mouse pointer has the same **Browse…** button. A theme stored somewhere unusual gets linked into `~/.local/share/icons` so the desktop can find it. Spaced comes with many, for example Spaced-Icons-Win7, Spaced-Icons-MacOS and Spaced-Icons-WinXP. `spaced-workspaces icon-themes` lists them.

Icon and pointer theme changes make every open program reload its images, so they are applied about 1.5 seconds after the cube stops turning, and skipped if you only pass through a workspace. You can change the wait with `theme_delay` in `[general]`.

## Fonts per workspace

Each workspace page has a **Fonts** section with three rows. Tick a row to change that font on this workspace, then click the font button to pick one. The picker has a search box, a live preview, a size control and a **Select** button.

| Row | What it changes | Spaced 11.26 normal |
|---|---|---|
| Interface font | Menus, panel, apps, documents and desktop icon labels | Roboto 10 |
| Title bar font | Window titles (Compiz and Marco). If you leave it unticked, it uses the bold version of the interface font. | Roboto Bold 10 |
| Monospace font | Terminal and code. The picker only lists fixed-width fonts. | DejaVu Sans Mono 10 |

Unticked rows keep your normal font. Spaced Workspaces sets both the MATE and GNOME copies of each font, plus Caja's desktop font, the same places Spaced 11.26 uses. Like theme changes, font changes are applied a moment after you arrive on a workspace. `spaced-workspaces fonts` lists your installed fonts.

## Apps menu icon per workspace

Spaced 11.26 uses **Brisk Menu** as the apps menu on every panel layout. Spaced ships a patched Brisk whose `menu-icon` setting takes an icon name or a picture file; upstream Brisk's `icon-name`/`icon-symbolic` settings are supported too. Near the bottom of each workspace page, the **Apps menu button** section lets you change it:

* **Choose icon…** opens a picker with previews of icons from your current icon theme. If the workspace uses a different icon theme, make sure the icon exists there too, or use a picture file. It starts with logo and menu-style icons; type in the search box to find any icon. Click **Select** to use one.
* **Use image file…** uses your own picture (png, svg or jpg). Spaced's Brisk opens the file directly. (With upstream Brisk, which only takes icon names, the picture is copied into `~/.local/share/icons/hicolor/` under a unique name instead.)
* **Monochrome (symbolic) style** uses the icon's flat version, like Spaced's default. If an icon has no flat version, it is shown in full colour.
* **Button text** sets the label next to the icon (Brisk shows "Menu" when it's empty). The dropdown next to it shows or hides the label.

Brisk updates the button straight away, so this changes the moment you arrive on a workspace.

## Panel per workspace

Each workspace page has a **Panel** section, just below **Wallpaper**, with two tabs. Tick the box at the top of a tab to use it on this workspace; an unticked tab keeps your normal panel.

**General**

* **Orientation** puts the panel at the bottom, top, left or right.
* **Size** is the panel's thickness in pixels. Click − or +, or type a number. MATE won't go above a quarter of the screen or below what the panel's contents need.
* **Expand** fills the whole screen edge. Unticked, the panel is only as long as it needs to be, centred on that edge.
* **Autohide** hides the panel until the pointer touches its edge.
* **Show hide buttons** adds buttons at the panel's ends that slide it away. **Arrows on hide buttons** draws arrows on them.

**Background**

* **None (use system theme)** uses your theme's own panel.
* **Solid color** uses the color you pick. **Transparency** goes from 0% (solid) to 100% (fully see-through). It applies to the solid color only; for a see-through picture, use a png that is itself transparent.
* **Background Image** uses a picture. Type part of its name to search your Pictures folder, the system backgrounds and panel images from installed themes, or click **Browse…**. If the picture goes missing, your normal background is used.

If you have several panels, choose which one under **Panel to change**; each workspace can change one. It starts on the panel with the apps menu. `spaced-workspaces panels` lists them.

Your panel is left alone until you reach a workspace that changes it, and goes back to normal when you leave. Make changes to your normal panel (including switching Spaced's panel layout) on a workspace that doesn't change the panel, or they will be undone when you leave.

## Mouse pointer per workspace

Choose a pointer theme for each workspace, and a **Pointer size** on the row below it. Pick a size from the list or type any size from 8 to 256 px. Sizes the chosen theme actually contains are marked ✓; other sizes are scaled from the nearest one, so they can look a little soft. Size works on its own too: you can keep your normal pointer and just make it bigger on one workspace. `spaced-workspaces cursors` lists the installed themes. Spaced's own theme is `Spaced-Cursors`, and you can add more with `sudo apt install dmz-cursor-theme` or by putting themes in `~/.icons`.

* GTK apps switch to the new pointer immediately. That covers Caja, the panel, window borders, Firefox and most MATE apps.
* The bare desktop background switches too.
* Some non-GTK programs (Qt apps, xterm, some games) load their pointer when they start. They keep the old one until you restart them.

## Your normal settings

Anything a workspace page leaves unset uses your normal setting, meaning what you had before Spaced Workspaces started. Stopping the app puts all your normal settings back. If it crashes or you log out, your normal settings are saved and recovered the next time it starts.

## Settings window

Each workspace has a page with:

* a wallpaper picker with preview, and a placement setting
* a slideshow and a live video wallpaper
* a conky list (add, edit, remove)
* desktop icon options
* an icon theme, and a mouse pointer theme and size
* interface, title bar and monospace fonts
* the apps menu button icon and text
* panel position, size, hiding and background
* an optional command to run when you enter the workspace

The **Every workspace** page has the shared conkys and the per-workspace desktop switch. The **Fallback** page covers anything a workspace page leaves unset. **Apply** saves your changes and reloads the running app instantly.

## Command line

```
spaced-workspaces current        # "workspace 2 of 4" (add --json for scripts)
spaced-workspaces watch          # print changes live; handy for testing
spaced-workspaces status | reload | stop
spaced-workspaces cursors        # list installed mouse pointer themes
spaced-workspaces icon-themes    # list installed icon themes
spaced-workspaces fonts          # list installed font families
spaced-workspaces panels         # list your panels, the main one first
spaced-workspaces desktop-restore  # put all parked desktop icons back on the Desktop
spaced-workspaces run -v         # run in the foreground with verbose logging
spaced-workspaces init --force   # reset config.ini to the commented example
```

## Config file

The config file is `~/.config/spaced-workspaces/config.ini`. Edit it by hand, then run `spaced-workspaces reload`. Run `spaced-workspaces init --force` to see every option with comments.

```ini
[all]
conky = ~/.config/spaced-workspaces/conky/clock.conkyrc

[default]
wallpaper = /usr/share/backgrounds/spaced/SpacedBack.jpg

[workspace 1]
wallpaper = ~/Pictures/work.jpg
wallpaper_options = zoom
conky = ~/.config/spaced-workspaces/conky/system.conkyrc
    ~/.conky/calendar.conkyrc

[workspace 2]
desktop_folder = ~/Desktops/Work   ; this folder's items are the desktop icons here
icon_theme = Spaced-Icons-Win7
font = Ubuntu 11                   ; title bars get Ubuntu Bold 11 automatically
menu_icon = distributor-logo-debian ; or a picture: ~/Pictures/start.png
menu_icon_symbolic = false
menu_label = Start
monospace_font = Ubuntu Mono 12
desktop_special = trash, home      ; only these built-in icons here
cursor_theme = DMZ-White
cursor_size = 48

[workspace 3]
# bottom, top, left or right
panel_orientation = left
panel_size = 48
panel_expand = true
panel_autohide = false
panel_hide_buttons = false
panel_hide_arrows = true
# none, color, or image (then also set panel_image = a picture file)
panel_background = color
panel_color = #2e3440
# 0 = solid, 100 = fully see-through
panel_transparency = 30
wallpaper = ~/Pictures/Wallpapers/        ; folder = random each visit
desktop_icons = hide
on_enter = notify-send "Workspace $SPACED_WORKSPACE"
```

## Conky tips for Compiz

* Use `own_window_type = 'normal'` with `own_window_hints = 'undecorated,below,skip_taskbar,skip_pager'` and `own_window_argb_visual = true`. The bundled samples are set up this way.
* A conky that belongs to one workspace should **not** be `sticky`. That way it turns away with its cube face.
* A conky under **Every workspace** **should** include `sticky`, or it will stay on the face where it started.

## Notes

* If you pick a new theme in Spaced's Appearance, it sets that theme's wallpaper. That lasts until your next workspace switch, when your per-workspace wallpaper comes back.
* If you have turned off Caja's desktop, set `wallpaper_command` in `[general]`. For example: `feh --no-fehbg --bg-fill {file}`.
* The log is in `~/.cache/spaced-workspaces/` (`spaced-workspaces.log`, `conky.log` and `video.log`).
* To uninstall, run `./uninstall.sh`. It puts every workspace's desktop icons back on the Desktop first. Add `--purge` to also delete your config.
* To change your normal pointer or icon settings, use the **Fallback** page rather than MATE's own settings. Spaced Workspaces sets these again every time you switch workspaces.

## Changes in the Spaced copy

* Turning it off, or a crash, gives back your files and settings. A theme or wallpaper you picked while it was running is kept.
* Your own conkys are left alone. `killall_conky = true` brings back closing all of them on every switch.
* A typing mistake in `config.ini` no longer stops a running program, and the settings window sets a damaged file aside instead of overwriting it.
* With nothing to look after it sleeps for a minute at a time instead of waking every second.
* The line in `/tmp/startup-status.log` is gone. Any user can put a link there under that name, and the program would write through it.
* The settings window uses the look of the other Spaced apps when it finds it, and follows your GTK theme elsewhere.
