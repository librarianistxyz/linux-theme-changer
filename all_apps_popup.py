#!/usr/bin/env python3
"""Categorized All Apps popup launcher with Plank-style hover zoom & live color-store themes."""

import os
import sys
import json
import signal
import subprocess
import gi

gi.require_version("Gtk", "3.0")
from gi.repository import Gtk, Gdk, Gio, GLib, Pango

LOCK_FILE = "/tmp/all_apps_popup.pid"
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
PALETTES_FILE = os.path.join(BASE_DIR, "color_palettes.json")
ACTIVE_FILE = os.path.expanduser("~/.config/color_store_active.json")
APPLY_SCRIPT = os.path.join(BASE_DIR, "apply_pc_theme.py")

DEFAULT_PALETTES = [
    ["Silt Luxury", "#E6E1CE", "#312614", "#1958F5"],
]

CATEGORY_MAP = [
    ("Browsers & Internet", {"Network", "WebBrowser", "Email"}),
    ("Dev & Tools", {"Development", "IDE", "Debugger", "Building"}),
    ("Media & Graphics", {"AudioVideo", "Audio", "Video", "Graphics", "Photography"}),
    ("Programs & Office", {"Office", "Education", "Science", "Publishing"}),
    ("Games & Launchers", {"Game", "ArcadeGame", "StrategyGame"}),
    ("System & Settings", {"System", "Settings", "HardwareSettings", "PackageManager"}),
    ("Other", {"Utility", "Accessories", "FileManager"}),
]

DEFAULT_COLLAPSED = {"System & Settings", "Other"}


def load_palettes():
    try:
        with open(PALETTES_FILE, "r", encoding="utf-8") as f:
            data = json.load(f)
        if data:
            return data
    except Exception:
        pass
    return DEFAULT_PALETTES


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


def build_css(bg, fg, accent):
    bg_lum = luminance(bg)
    fg_lum = luminance(fg)

    # Ensure crisp readability if a palette has close bg/fg luminance
    if abs(bg_lum - fg_lum) < 0.25:
        text_col = "#1A1410" if bg_lum > 0.5 else "#F7F4EE"
    else:
        text_col = fg

    card_bg = shift_color(bg, -12 if bg_lum > 0.5 else 14)
    card_border = shift_color(bg, -32 if bg_lum > 0.5 else 28)
    input_bg = shift_color(bg, 14 if bg_lum > 0.5 else 20)
    r_acc, g_acc, b_acc = hex_to_rgb(accent)
    hover_bg = f"rgba({r_acc}, {g_acc}, {b_acc}, 0.16)"
    acc_text = "#FFFFFF" if luminance(accent) < 0.58 else "#1A1410"

    return f"""
window.main-popup {{
    background-color: {bg};
    border: 2px solid {text_col};
    border-radius: 16px;
}}

entry.search-box {{
    background-color: {input_bg};
    border: 1px solid {card_border};
    border-radius: 8px;
    padding: 7px 12px;
    color: {text_col};
    font-size: 13px;
}}

entry.search-box:focus {{
    border: 2px solid {accent};
}}

label.palette-pill {{
    background-color: {accent};
    color: {acc_text};
    border-radius: 999px;
    padding: 4px 10px;
    font-size: 11px;
    font-weight: bold;
}}

combobox button.combo {{
    background-color: {text_col};
    background-image: none;
    border: 1px solid {accent};
    border-radius: 8px;
    padding: 6px 12px;
    color: {bg};
    font-size: 12px;
    font-weight: bold;
}}

combobox button.combo:hover {{
    background-color: {accent};
    color: {acc_text};
}}

box.cat-section {{
    background-color: {card_bg};
    border: 1px solid {card_border};
    border-radius: 12px;
    padding: 8px 10px;
}}

button.cat-header {{
    background-color: transparent;
    background-image: none;
    border: none;
    border-radius: 8px;
    padding: 6px 8px;
    color: {text_col};
}}

button.cat-header:hover {{
    background-color: {hover_bg};
}}

label.cat-arrow {{
    color: {accent};
    font-size: 13px;
    font-weight: bold;
}}

label.cat-name {{
    color: {text_col};
    font-size: 12px;
    font-weight: bold;
}}

label.cat-count {{
    background-color: {accent};
    color: {acc_text};
    border-radius: 10px;
    padding: 2px 8px;
    font-size: 10px;
    font-weight: bold;
}}

window.main-popup button.app-btn {{
    background-color: rgba({r_acc}, {g_acc}, {b_acc}, 0.06);
    background-image: none;
    border: 1px solid rgba({r_acc}, {g_acc}, {b_acc}, 0.14);
    border-radius: 10px;
    padding: 6px 4px;
}}

window.main-popup button.app-btn:hover {{
    background-color: {hover_bg};
    border-color: {accent};
}}

window.main-popup button.app-btn label.app-name {{
    color: {text_col};
    font-size: 11px;
    font-weight: 500;
}}

scrollbar slider {{
    background-color: {text_col};
    border-radius: 6px;
    min-width: 6px;
}}
""".encode("utf-8")


def toggle_existing():
    if os.path.exists(LOCK_FILE):
        try:
            with open(LOCK_FILE, "r") as f:
                pid = int(f.read().strip())
            os.kill(pid, signal.SIGTERM)
            os.remove(LOCK_FILE)
            return True
        except (ProcessLookupError, ValueError, FileNotFoundError):
            try:
                os.remove(LOCK_FILE)
            except FileNotFoundError:
                pass
    with open(LOCK_FILE, "w") as f:
        f.write(str(os.getpid()))
    return False


def cleanup_lock(*_):
    try:
        os.remove(LOCK_FILE)
    except FileNotFoundError:
        pass
    Gtk.main_quit()


def categorize_app(app_info):
    cats_str = app_info.get_categories() or ""
    cats = set(c.strip() for c in cats_str.split(";") if c.strip())
    for label, match_set in CATEGORY_MAP:
        if cats & match_set:
            return label
    return "Other"


def get_all_categorized_apps():
    groups = {label: [] for label, _ in CATEGORY_MAP}
    seen = set()
    for app in Gio.AppInfo.get_all():
        if not app.should_show():
            continue
        name = app.get_display_name() or app.get_name()
        if not name or name in seen:
            continue
        seen.add(name)
        groups[categorize_app(app)].append(app)
    for cat in groups:
        groups[cat].sort(key=lambda a: (a.get_display_name() or "").lower())
    return [(cat, apps) for cat, apps in groups.items() if apps]


class AllAppsPopup(Gtk.Window):
    def __init__(self):
        super().__init__(type=Gtk.WindowType.TOPLEVEL)
        self.set_title("All Apps")
        self.set_decorated(False)
        self.set_skip_taskbar_hint(True)
        self.set_skip_pager_hint(True)
        self.set_keep_above(True)
        self.set_resizable(False)
        self.get_style_context().add_class("main-popup")

        self.palettes = load_palettes()
        self.default_palette = None
        if os.path.exists(ACTIVE_FILE):
            try:
                with open(ACTIVE_FILE, "r", encoding="utf-8") as f:
                    self.default_palette = json.load(f)
            except Exception:
                self.default_palette = None
        if not self.default_palette:
            self.default_palette = next(
                (p for p in self.palettes if "silt" in p[0].lower()), self.palettes[0]
            )
        self.current_palette = self.default_palette

        screen = self.get_screen()
        visual = screen.get_rgba_visual()
        if visual is not None and screen.is_composited():
            self.set_visual(visual)

        self.css_provider = Gtk.CssProvider()
        Gtk.StyleContext.add_provider_for_screen(
            screen, self.css_provider, Gtk.STYLE_PROVIDER_PRIORITY_USER + 10
        )

        # Classic box proportions (not wide strip) with slide-up motion
        win_w, win_h = 860, 540
        self.set_default_size(win_w, win_h)

        display = Gdk.Display.get_default()
        monitor = display.get_primary_monitor() or display.get_monitor(0)
        geom = monitor.get_geometry()
        self._target_x = geom.x + (geom.width - win_w) // 2
        self._target_y = max(geom.y + 20, geom.y + geom.height - win_h - 60)
        self._anim_y = geom.y + geom.height - 62
        self.move(self._target_x, self._anim_y)

        self._ready_to_close = False
        GLib.timeout_add(350, self._enable_focus_close)
        self.connect("key-press-event", self.on_key_press)
        self.connect("focus-out-event", self.on_focus_out)
        self.connect("destroy", cleanup_lock)

        self.grouped_apps = get_all_categorized_apps()
        self.expanded_state = {
            cat: (cat not in DEFAULT_COLLAPSED) for cat, _ in self.grouped_apps
        }
        self.selected_category = "All Categories"
        self.active_zoom_timers = {}

        root = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=12)
        root.set_margin_top(16)
        root.set_margin_bottom(14)
        root.set_margin_start(16)
        root.set_margin_end(16)
        self.add(root)

        # Top bar: Compact Search + Live Palette Pill + Category Dropdown
        top_bar = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=10)
        root.pack_start(top_bar, False, False, 0)

        self.search_entry = Gtk.Entry()
        self.search_entry.set_placeholder_text("Search apps...")
        self.search_entry.set_width_chars(22)
        self.search_entry.set_max_width_chars(26)
        self.search_entry.set_icon_from_icon_name(
            Gtk.EntryIconPosition.PRIMARY, "system-search-symbolic"
        )
        self.search_entry.get_style_context().add_class("search-box")
        self.search_entry.connect("changed", self.on_filter_changed)
        top_bar.pack_start(self.search_entry, False, False, 0)

        self.palette_label = Gtk.Label(label=self.default_palette[0])
        self.palette_label.get_style_context().add_class("palette-pill")
        top_bar.pack_start(self.palette_label, False, False, 0)

        apply_btn = Gtk.Button(label="Apply to PC")
        apply_btn.get_style_context().add_class("cat-header")
        apply_btn.set_tooltip_text("Apply current palette to the entire desktop")
        apply_btn.connect("clicked", self.on_apply_to_pc)
        top_bar.pack_start(apply_btn, False, False, 0)

        self.cat_combo = Gtk.ComboBoxText()
        self.cat_combo.append_text("All Categories")
        for cat, apps in self.grouped_apps:
            self.cat_combo.append_text(f"{cat} ({len(apps)})")
        self.cat_combo.set_active(0)
        self.cat_combo.connect("changed", self.on_combo_changed)
        top_bar.pack_end(self.cat_combo, False, False, 0)

        self.scroll = Gtk.ScrolledWindow()
        self.scroll.set_policy(Gtk.PolicyType.NEVER, Gtk.PolicyType.AUTOMATIC)
        root.pack_start(self.scroll, True, True, 0)

        self.sections_box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=10)
        self.scroll.add(self.sections_box)

        self.apply_palette(self.default_palette)
        self.render_sections()
        self.show_all()
        self.present()
        self.search_entry.grab_focus()
        GLib.timeout_add(12, self._animate_slide_up)

    def apply_palette(self, palette):
        self.current_palette = palette
        name, bg, fg, accent = palette
        self.css_provider.load_from_data(build_css(bg, fg, accent))
        self.palette_label.set_text(name)

    def on_apply_to_pc(self, _):
        subprocess.Popen([sys.executable, APPLY_SCRIPT, self.current_palette[0]])

    def _animate_slide_up(self):
        diff = self._anim_y - self._target_y
        if diff <= 2:
            self.move(self._target_x, self._target_y)
            return False
        step = max(5, int(diff * 0.28))
        self._anim_y -= step
        self.move(self._target_x, self._anim_y)
        return True

    def _enable_focus_close(self):
        self._ready_to_close = True
        return False

    def on_focus_out(self, *_):
        if self._ready_to_close and not self.cat_combo.get_property("popup-shown"):
            cleanup_lock()
        return False

    def on_key_press(self, _, event):
        if event.keyval == Gdk.KEY_Escape:
            cleanup_lock()
            return True
        return False

    def on_combo_changed(self, combo):
        text = combo.get_active_text() or "All Categories"
        if text == "All Categories":
            self.selected_category = "All Categories"
        else:
            self.selected_category = text.rsplit(" (", 1)[0]
        self.render_sections()

    def on_filter_changed(self, _):
        self.render_sections()

    def toggle_section(self, _, cat):
        self.expanded_state[cat] = not self.expanded_state.get(cat, True)
        self.render_sections()

    def launch_app(self, _, app_info):
        try:
            app_info.launch([], None)
        except Exception:
            pass
        cleanup_lock()

    def _animate_icon_size(self, img, target_size):
        btn_id = id(img)
        if btn_id in self.active_zoom_timers:
            GLib.source_remove(self.active_zoom_timers.pop(btn_id))

        def step():
            cur = img.get_pixel_size()
            if cur == target_size:
                self.active_zoom_timers.pop(btn_id, None)
                return False
            nxt = cur + 2 if cur < target_size else cur - 2
            if (cur < target_size and nxt > target_size) or (
                cur > target_size and nxt < target_size
            ):
                nxt = target_size
            img.set_pixel_size(nxt)
            return True

        self.active_zoom_timers[btn_id] = GLib.timeout_add(16, step)

    def on_app_hover_enter(self, _widget, _event, img, palette):
        self._animate_icon_size(img, 48)
        self.apply_palette(palette)
        return False

    def on_app_hover_leave(self, _widget, _event, img):
        self._animate_icon_size(img, 36)
        return False

    def make_app_button(self, app_info, app_index):
        btn = Gtk.Button()
        btn.get_style_context().add_class("app-btn")
        btn.add_events(Gdk.EventMask.ENTER_NOTIFY_MASK | Gdk.EventMask.LEAVE_NOTIFY_MASK)

        palette = self.palettes[app_index % len(self.palettes)]
        full_name = app_info.get_display_name() or app_info.get_name() or ""
        btn.set_tooltip_text(f"{full_name}  •  {palette[0]}")
        btn.connect("clicked", self.launch_app, app_info)

        vbox = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=4)
        img_slot = Gtk.Box()
        img_slot.set_size_request(50, 50)
        img_slot.set_halign(Gtk.Align.CENTER)
        img_slot.set_valign(Gtk.Align.CENTER)

        gicon = app_info.get_icon()
        if gicon is not None:
            img = Gtk.Image.new_from_gicon(gicon, Gtk.IconSize.DIALOG)
            img.set_pixel_size(36)
        else:
            img = Gtk.Image.new_from_icon_name(
                "application-x-executable", Gtk.IconSize.DIALOG
            )
            img.set_pixel_size(36)
        img.set_halign(Gtk.Align.CENTER)
        img.set_valign(Gtk.Align.CENTER)
        img_slot.pack_start(img, True, True, 0)
        vbox.pack_start(img_slot, False, False, 0)

        lbl = Gtk.Label(label=full_name)
        lbl.get_style_context().add_class("app-name")
        lbl.set_ellipsize(Pango.EllipsizeMode.END)
        lbl.set_max_width_chars(13)
        lbl.set_justify(Gtk.Justification.CENTER)
        vbox.pack_start(lbl, False, False, 0)

        btn.connect("enter-notify-event", self.on_app_hover_enter, img, palette)
        btn.connect("leave-notify-event", self.on_app_hover_leave, img)

        btn.add(vbox)
        return btn

    def render_sections(self):
        for child in self.sections_box.get_children():
            self.sections_box.remove(child)

        query = self.search_entry.get_text().strip().lower()
        single_cat = self.selected_category != "All Categories"
        global_idx = 0

        for cat, apps in self.grouped_apps:
            if single_cat and cat != self.selected_category:
                continue

            if query:
                matched = [
                    a
                    for a in apps
                    if query in (a.get_display_name() or "").lower()
                    or query in (a.get_description() or "").lower()
                ]
            else:
                matched = apps

            if not matched:
                continue

            is_open = bool(query) or single_cat or self.expanded_state.get(cat, True)

            section = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=6)
            section.get_style_context().add_class("cat-section")

            header_btn = Gtk.Button()
            header_btn.get_style_context().add_class("cat-header")
            header_btn.connect("clicked", self.toggle_section, cat)

            hbox = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)
            arrow = Gtk.Label(label="▾" if is_open else "▸")
            arrow.get_style_context().add_class("cat-arrow")
            hbox.pack_start(arrow, False, False, 0)

            title = Gtk.Label(label=cat, xalign=0)
            title.get_style_context().add_class("cat-name")
            hbox.pack_start(title, True, True, 0)

            badge = Gtk.Label(label=str(len(matched)))
            badge.get_style_context().add_class("cat-count")
            hbox.pack_end(badge, False, False, 0)

            header_btn.add(hbox)
            section.pack_start(header_btn, False, False, 0)

            if is_open:
                flow = Gtk.FlowBox()
                flow.set_valign(Gtk.Align.START)
                flow.set_homogeneous(True)
                flow.set_max_children_per_line(6)
                flow.set_min_children_per_line(6)
                flow.set_selection_mode(Gtk.SelectionMode.NONE)
                flow.set_column_spacing(6)
                flow.set_row_spacing(6)

                for app in matched:
                    flow.add(self.make_app_button(app, global_idx))
                    global_idx += 1

                section.pack_start(flow, False, False, 0)

            self.sections_box.pack_start(section, False, False, 0)

        self.sections_box.show_all()


if __name__ == "__main__":
    signal.signal(signal.SIGTERM, cleanup_lock)
    signal.signal(signal.SIGINT, cleanup_lock)
    if toggle_existing():
        sys.exit(0)
    AllAppsPopup()
    Gtk.main()
