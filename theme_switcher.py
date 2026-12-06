#!/usr/bin/env python3
"""Visual Color Store Theme Switcher for the whole Xubuntu/XFCE desktop."""

import os
import json
import gi

gi.require_version("Gtk", "3.0")
from gi.repository import Gtk, Gdk

from apply_pc_theme import load_palettes, apply_palette, safe_text

CSS = b"""
window.switcher {
    background-color: #181a20;
}
entry.filter {
    background-color: #23262f;
    border: 1px solid #343946;
    border-radius: 8px;
    padding: 8px 12px;
    color: #f3f4f6;
}
button.combo-card {
    background-color: #22252e;
    background-image: none;
    border: 1px solid #333846;
    border-radius: 12px;
    padding: 10px;
}
button.combo-card:hover {
    border-color: #60a5fa;
    background-color: #292d38;
}
label.combo-title {
    color: #f3f4f6;
    font-weight: bold;
    font-size: 12px;
}
label.combo-hex {
    color: #9ca3af;
    font-size: 10px;
}
"""


class ThemeSwitcher(Gtk.Window):
    def __init__(self):
        super().__init__(title="Color Store — Whole PC Theme")
        self.set_default_size(780, 520)
        self.set_position(Gtk.WindowPosition.CENTER)
        self.get_style_context().add_class("switcher")

        provider = Gtk.CssProvider()
        provider.load_from_data(CSS)
        Gtk.StyleContext.add_provider_for_screen(
            Gdk.Screen.get_default(), provider, Gtk.STYLE_PROVIDER_PRIORITY_USER + 10
        )

        self.palettes = load_palettes()

        root = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=12)
        root.set_margin_top(14)
        root.set_margin_bottom(14)
        root.set_margin_start(14)
        root.set_margin_end(14)
        self.add(root)

        self.search = Gtk.Entry()
        self.search.set_placeholder_text("Search 56 Color Store palettes...")
        self.search.get_style_context().add_class("filter")
        self.search.connect("changed", lambda *_: self.render())
        root.pack_start(self.search, False, False, 0)

        scroll = Gtk.ScrolledWindow()
        scroll.set_policy(Gtk.PolicyType.NEVER, Gtk.PolicyType.AUTOMATIC)
        root.pack_start(scroll, True, True, 0)

        self.flow = Gtk.FlowBox()
        self.flow.set_valign(Gtk.Align.START)
        self.flow.set_homogeneous(True)
        self.flow.set_max_children_per_line(3)
        self.flow.set_min_children_per_line(3)
        self.flow.set_selection_mode(Gtk.SelectionMode.NONE)
        self.flow.set_column_spacing(10)
        self.flow.set_row_spacing(10)
        scroll.add(self.flow)

        self.status = Gtk.Label(label="Click any palette to theme your entire PC.", xalign=0)
        root.pack_end(self.status, False, False, 0)

        self.render()
        self.connect("destroy", Gtk.main_quit)
        self.show_all()

    def on_pick(self, _, palette):
        apply_palette(palette)
        self.status.set_text(f"Applied to whole PC: {palette[0]} ({palette[1]} / {palette[2]} / {palette[3]})")

    def make_swatch(self, hex_col):
        da = Gtk.DrawingArea()
        da.set_size_request(56, 28)

        def draw(_, cr):
            rgba = Gdk.RGBA()
            rgba.parse(hex_col)
            cr.set_source_rgb(rgba.red, rgba.green, rgba.blue)
            cr.rectangle(0, 0, 56, 28)
            cr.fill()
            return False

        da.connect("draw", draw)
        return da

    def render(self):
        for c in self.flow.get_children():
            self.flow.remove(c)
        q = self.search.get_text().strip().lower()
        for p in self.palettes:
            if q and q not in p[0].lower():
                continue
            btn = Gtk.Button()
            btn.get_style_context().add_class("combo-card")
            btn.connect("clicked", self.on_pick, p)

            box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=6)
            swatches = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=4)
            swatches.set_halign(Gtk.Align.CENTER)
            for col in (p[1], p[2], p[3]):
                swatches.pack_start(self.make_swatch(col), False, False, 0)
            box.pack_start(swatches, False, False, 0)

            lbl = Gtk.Label(label=p[0])
            lbl.get_style_context().add_class("combo-title")
            box.pack_start(lbl, False, False, 0)

            hexl = Gtk.Label(label=f"{p[1]} • {p[2]} • {p[3]}")
            hexl.get_style_context().add_class("combo-hex")
            box.pack_start(hexl, False, False, 0)

            btn.add(box)
            self.flow.add(btn)
        self.flow.show_all()


if __name__ == "__main__":
    ThemeSwitcher()
    Gtk.main()
