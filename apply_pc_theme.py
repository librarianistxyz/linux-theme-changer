#!/usr/bin/env python3
"""Apply any 3-color palette from color_palettes.json to the entire Xubuntu/XFCE desktop."""

import os
import sys
import json
import random
import subprocess

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
PALETTES_FILE = os.path.join(BASE_DIR, "color_palettes.json")
ACTIVE_FILE = os.path.expanduser("~/.config/color_store_active.json")

GTK_CSS_PATH = os.path.expanduser("~/.config/gtk-3.0/gtk.css")
PLANK_THEME_PATH = os.path.expanduser("~/.local/share/plank/themes/Win11Glass/dock.theme")
TERMINAL_RC_PATH = os.path.expanduser("~/.config/xfce4/terminal/terminalrc")
# Wallpapers are permanently whitelisted and never modified by theme changes.


def hex_to_rgb(h):
    h = h.lstrip("#")
    return tuple(int(h[i : i + 2], 16) for i in (0, 2, 4))


def rgb_to_hex(r, g, b):
    return f"#{max(0, min(255, r)):02X}{max(0, min(255, g)):02X}{max(0, min(255, b)):02X}"


def luminance(hex_col):
    r, g, b = hex_to_rgb(hex_col)
    return (0.299 * r + 0.587 * g + 0.114 * b) / 255.0


def shift_color(hex_col, delta):
    r, g, b = hex_to_rgb(hex_col)
    return rgb_to_hex(r + delta, g + delta, b + delta)


def safe_text(bg, fg):
    if abs(luminance(bg) - luminance(fg)) < 0.25:
        return "#1A1410" if luminance(bg) > 0.5 else "#F7F4EE"
    return fg


def load_palettes():
    with open(PALETTES_FILE, "r", encoding="utf-8") as f:
        return json.load(f)


def apply_gtk_css(bg, text_col, accent):
    r_bg, g_bg, b_bg = hex_to_rgb(bg)
    r_acc, g_acc, b_acc = hex_to_rgb(accent)
    r_txt, g_txt, b_txt = hex_to_rgb(text_col)
    acc_text = "#FFFFFF" if luminance(accent) < 0.58 else "#1A1410"

    css = f"""/* Color Store Whole-PC Theme: Global GTK3 + XFCE */
@define-color theme_bg_color {bg};
@define-color theme_base_color {shift_color(bg, 10 if luminance(bg) > 0.5 else 12)};
@define-color theme_fg_color {text_col};
@define-color theme_text_color {text_col};
@define-color theme_selected_bg_color {accent};
@define-color theme_selected_fg_color {acc_text};
@define-color borders rgba({r_txt}, {g_txt}, {b_txt}, 0.20);

/* Global Windows, Dialogs, Thunar, Views */
window,
dialog,
messagedialog,
.background,
.thunar,
.thunar paned,
.thunar toolbar,
.thunar statusbar {{
    background-color: {bg};
    color: {text_col};
}}

.view,
treeview,
iconview,
textview,
textview text,
placessidebar,
placessidebar list,
.sidebar,
list,
row {{
    background-color: {shift_color(bg, 8 if luminance(bg) > 0.5 else 10)};
    color: {text_col};
}}

.view:selected,
treeview:selected,
iconview:selected,
row:selected,
placessidebar row:selected {{
    background-color: {accent};
    color: {acc_text};
}}

headerbar,
.titlebar,
menubar,
toolbar,
.primary-toolbar {{
    background-color: {shift_color(bg, -10 if luminance(bg) > 0.5 else 14)};
    background-image: none;
    color: {text_col};
    border-color: rgba({r_txt}, {g_txt}, {b_txt}, 0.18);
}}

menu,
.menu,
.context-menu,
popover,
popover.background {{
    background-color: {bg};
    color: {text_col};
    border: 1px solid rgba({r_txt}, {g_txt}, {b_txt}, 0.22);
}}

menuitem:hover,
modelbutton:hover {{
    background-color: {accent};
    color: {acc_text};
}}

button {{
    background-color: {shift_color(bg, -8 if luminance(bg) > 0.5 else 16)};
    background-image: none;
    color: {text_col};
    border: 1px solid rgba({r_txt}, {g_txt}, {b_txt}, 0.20);
}}

button:hover {{
    background-color: rgba({r_acc}, {g_acc}, {b_acc}, 0.22);
    border-color: {accent};
}}

button.suggested-action,
button:checked {{
    background-color: {accent};
    color: {acc_text};
}}

entry,
spinbutton {{
    background-color: {shift_color(bg, 14 if luminance(bg) > 0.5 else 18)};
    color: {text_col};
    border: 1px solid rgba({r_txt}, {g_txt}, {b_txt}, 0.24);
}}

entry:focus {{
    border-color: {accent};
}}

notebook > header {{
    background-color: {shift_color(bg, -12 if luminance(bg) > 0.5 else 12)};
}}

notebook > header tab:checked {{
    background-color: {bg};
    border-bottom: 2px solid {accent};
}}

/* XFCE Panel & Whisker Menu */
.xfce4-panel {{
    background-color: rgba({r_bg}, {g_bg}, {b_bg}, 0.94);
    border: 1px solid rgba({r_txt}, {g_txt}, {b_txt}, 0.22);
    border-radius: 12px;
    color: {text_col};
}}

.xfce4-panel label,
.xfce4-panel image {{
    color: {text_col};
}}

.xfce4-panel button,
.xfce4-panel .tasklist button {{
    border-radius: 8px;
    margin: 2px;
    color: {text_col};
}}

.xfce4-panel button:hover {{
    background-color: rgba({r_acc}, {g_acc}, {b_acc}, 0.22);
}}

.xfce4-panel button:checked {{
    background-color: {accent};
    color: {acc_text};
}}

#whiskermenu-window {{
    background-color: {bg};
    border: 2px solid {text_col};
    border-radius: 14px;
    color: {text_col};
}}

#whiskermenu-window entry {{
    background-color: rgba({r_txt}, {g_txt}, {b_txt}, 0.08);
    border: 1px solid {accent};
    border-radius: 10px;
    color: {text_col};
}}
"""
    os.makedirs(os.path.dirname(GTK_CSS_PATH), exist_ok=True)
    with open(GTK_CSS_PATH, "w", encoding="utf-8") as f:
        f.write(css)


def apply_plank_theme(bg, text_col, accent):
    r1, g1, b1 = hex_to_rgb(bg)
    r2, g2, b2 = hex_to_rgb(shift_color(bg, -12 if luminance(bg) > 0.5 else 12))
    rt, gt, bt = hex_to_rgb(text_col)
    ra, ga, ba = hex_to_rgb(accent)

    theme = f"""[PlankTheme]
TopRoundness=14
BottomRoundness=14
LineWidth=1
OuterStrokeColor={ra};;{ga};;{ba};;120
FillStartColor={r1};;{g1};;{b1};;225
FillEndColor={r2};;{g2};;{b2};;235
InnerStrokeColor={rt};;{gt};;{bt};;35

[PlankDockTheme]
HorizPadding=8
TopPadding=4
BottomPadding=4
ItemPadding=6
IndicatorSize=5
IconShadowSize=2
UrgentBounceHeight=1.6666666666666667
LaunchBounceHeight=0.625
FadeOpacity=1
ClickTime=300
UrgentBounceTime=600
LaunchBounceTime=600
ActiveTime=300
SlideTime=300
FadeTime=250
HideTime=250
GlowSize=30
GlowTime=10000
GlowPulseTime=2000
GlowOpacity=0.9
BadgeColor={ra};;{ga};;{ba};;235
"""
    os.makedirs(os.path.dirname(PLANK_THEME_PATH), exist_ok=True)
    with open(PLANK_THEME_PATH, "w", encoding="utf-8") as f:
        f.write(theme)


def apply_terminal(bg, text_col, accent):
    os.makedirs(os.path.dirname(TERMINAL_RC_PATH), exist_ok=True)
    lines = []
    if os.path.exists(TERMINAL_RC_PATH):
        with open(TERMINAL_RC_PATH, "r", encoding="utf-8") as f:
            lines = f.read().splitlines()

    if not lines or "[Configuration]" not in lines:
        lines = ["[Configuration]"] + lines

    updates = {
        "ColorBackground": bg,
        "ColorForeground": text_col,
        "ColorCursor": accent,
    }
    out = []
    seen = set()
    for line in lines:
        key = line.split("=", 1)[0].strip() if "=" in line else ""
        if key in updates:
            out.append(f"{key}={updates[key]}")
            seen.add(key)
        else:
            out.append(line)
    for k, v in updates.items():
        if k not in seen:
            out.append(f"{k}={v}")

    with open(TERMINAL_RC_PATH, "w", encoding="utf-8") as f:
        f.write("\n".join(out) + "\n")


def apply_palette(palette):
    name, bg, fg, accent = palette
    text_col = safe_text(bg, fg)

    os.makedirs(os.path.dirname(ACTIVE_FILE), exist_ok=True)
    with open(ACTIVE_FILE, "w", encoding="utf-8") as f:
        json.dump(palette, f)

    apply_gtk_css(bg, text_col, accent)
    apply_plank_theme(bg, text_col, accent)
    apply_terminal(bg, text_col, accent)

    env = os.environ.copy()
    env.setdefault("DISPLAY", ":0.0")
    gtk_base = "Yaru" if luminance(bg) > 0.5 else "Yaru-dark"
    # Toggle theme briefly so running GTK3 apps reload ~/.config/gtk-3.0/gtk.css
    subprocess.run(
        ["xfconf-query", "-c", "xsettings", "-p", "/Net/ThemeName", "-s", "Adwaita"],
        env=env,
        check=False,
    )
    subprocess.run(
        ["xfconf-query", "-c", "xsettings", "-p", "/Net/ThemeName", "-s", gtk_base],
        env=env,
        check=False,
    )
    subprocess.Popen(
        ["bash", "-c", "xfce4-panel -r >/dev/null 2>&1 || true; sleep 1; pgrep -x xfce4-panel >/dev/null || nohup xfce4-panel >/dev/null 2>&1 &"],
        env=env,
        start_new_session=True,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )
    subprocess.Popen(["systemctl", "--user", "restart", "plank.service"], env=env, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    return palette


def main():
    palettes = load_palettes()
    args = sys.argv[1:]
    if args:
        arg = " ".join(args).strip()
        if arg == "--random":
            chosen = random.choice(palettes)
        else:
            chosen = next(
                (p for p in palettes if p[0].lower() == arg.lower()),
                next((p for p in palettes if arg.lower() in p[0].lower()), palettes[0]),
            )
    else:
        chosen = next((p for p in palettes if "silt" in p[0].lower()), palettes[0])

    apply_palette(chosen)
    print(f"Applied whole-PC theme: {chosen[0]} ({chosen[1]}, {chosen[2]}, {chosen[3]})")


if __name__ == "__main__":
    main()
