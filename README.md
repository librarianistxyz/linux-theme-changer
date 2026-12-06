# DOCK-THEMES

A lightweight GTK 3 **All Apps** popup launcher and whole-desktop **3-color palette theme engine** for Xubuntu / XFCE and Plank.

## Components

| File | Description |
| --- | --- |
| `all_apps_popup.py` | Categorized **All Apps** popup launcher with search, collapsible categories, Plank-style hover zoom, slide-up animation, and an **Apply to PC** button for the active palette. Running it again toggles (closes) an already open popup via `/tmp/all_apps_popup.pid`. |
| `theme_switcher.py` | Visual GTK 3 **Color Store** palette browser with live search and one-click whole-PC theming. |
| `apply_pc_theme.py` | CLI and library module that applies a 3-color `[name, background, foreground, accent]` palette across GTK 3 (`~/.config/gtk-3.0/gtk.css`), XFCE Panel & Whisker Menu, Plank (`~/.local/share/plank/themes/Win11Glass/dock.theme`), and XFCE Terminal (`~/.config/xfce4/terminal/terminalrc`), saving state to `~/.config/color_store_active.json`. |
| `color_palettes.json` | Collection of 56 curated 3-color palettes (`[Name, Background, Foreground, Accent]`). |

## Requirements

- Python 3 with PyGObject (`gi`, GTK `3.0`)
- XFCE desktop (`xfconf-query`, `xfce4-panel`)
- Plank dock (`plank.service` user unit)

## Usage

### All Apps Popup
```bash
/home/librarianist/DOCK-THEMES/all_apps_popup.py
```
- Press `Super` or click the **All Apps** dock icon to toggle the popup.
- Type to filter installed applications, switch categories from the dropdown, or click **Apply to PC** to apply the active palette system-wide.

### Visual Theme Switcher
```bash
/home/librarianist/DOCK-THEMES/theme_switcher.py
```
- Search palettes by name and click any card to apply it to the whole desktop.

### CLI Theme Applier
```bash
# Apply default palette (Silt Luxury)
./apply_pc_theme.py

# Apply a palette by name (partial, case-insensitive match supported)
./apply_pc_theme.py "Obsidian Gold"

# Apply a random palette
./apply_pc_theme.py --random
```

> **Note:** Desktop wallpapers are never modified by `apply_pc_theme.py`.

## Desktop Integration

- **Application launchers:** `~/.local/share/applications/all-apps.desktop` and `~/.local/share/applications/color-store-theme.desktop`
- **Plank dock item:** `~/.config/plank/dock1/launchers/all-apps.dockitem`
- **XFCE Super key shortcuts:**
  ```bash
  xfconf-query -c xfce4-keyboard-shortcuts -p /commands/custom/Super_L -s "/home/librarianist/DOCK-THEMES/all_apps_popup.py"
  xfconf-query -c xfce4-keyboard-shortcuts -p /commands/custom/Super_R -s "/home/librarianist/DOCK-THEMES/all_apps_popup.py"
  ```
