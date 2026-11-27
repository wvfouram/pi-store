#!/usr/bin/python3
# App Store for Raspberry Pi, styled after the Microsoft Store in Windows 11 (dark).
import os
import sys
import re
import json
import math
import time
import shutil
import signal
import threading
import subprocess

import gi
gi.require_version("Gtk", "3.0")
gi.require_version("Gdk", "3.0")
gi.require_version("GdkPixbuf", "2.0")
from gi.repository import Gtk, Gdk, GLib, GdkPixbuf, Pango, Gio, GObject  # noqa: E402,F401
import cairo  # noqa: E402

HOME = os.path.expanduser("~")
C_ACCENT = "#4CC2FF"
def hexc(h, a=1.0):
    h = h.lstrip("#")
    return (int(h[0:2], 16) / 255, int(h[2:4], 16) / 255, int(h[4:6], 16) / 255, a)


def _rr(cr, x, y, w, h, r):
    r = min(r, w / 2, h / 2)
    cr.new_sub_path()
    cr.arc(x + w - r, y + r, r, -math.pi / 2, 0)
    cr.arc(x + w - r, y + h - r, r, 0, math.pi / 2)
    cr.arc(x + r, y + h - r, r, math.pi / 2, math.pi)
    cr.arc(x + r, y + r, r, math.pi, 1.5 * math.pi)
    cr.close_path()


def _line(cr, *pts):
    cr.move_to(*pts[0])
    for p in pts[1:]:
        cr.line_to(*p)
    cr.stroke()


def draw_glyph(cr, name, s, col):
    """Monochrome line icons for buttons."""
    cr.save()
    cr.scale(s / 16.0, s / 16.0)
    cr.set_source_rgba(*col)
    cr.set_line_width(1.15)
    cr.set_line_cap(cairo.LINE_CAP_ROUND)
    cr.set_line_join(cairo.LINE_JOIN_ROUND)
    pi = math.pi
    L = lambda *p: _line(cr, *p)  # noqa: E731
    if name == "back":
        L((13.5, 8), (2.5, 8))
        L((7, 3.5), (2.5, 8), (7, 12.5))
    elif name == "forward":
        L((2.5, 8), (13.5, 8))
        L((9, 3.5), (13.5, 8), (9, 12.5))
    elif name == "up":
        L((8, 13.5), (8, 2.5))
        L((3.5, 7), (8, 2.5), (12.5, 7))
    elif name == "refresh":
        cr.arc(8, 8, 5.5, -pi * 0.35, pi * 1.55)
        cr.stroke()
        L((12.9, 1.8), (12.6, 4.9), (9.6, 4.6))
    elif name == "plus":
        L((8, 2.5), (8, 13.5))
        L((2.5, 8), (13.5, 8))
    elif name == "new":
        cr.set_source_rgba(*hexc(C_ACCENT))
        cr.arc(8, 8, 6.5, 0, 2 * pi)
        cr.stroke()
        L((8, 4.8), (8, 11.2))
        L((4.8, 8), (11.2, 8))
    elif name == "cut":
        cr.arc(4.5, 12, 2, 0, 2 * pi)
        cr.stroke()
        cr.arc(11.5, 12, 2, 0, 2 * pi)
        cr.stroke()
        L((5.8, 10.5), (11, 1.8))
        L((10.2, 10.5), (5, 1.8))
    elif name == "copy":
        _rr(cr, 5, 1.5, 9, 10.5, 1.5)
        cr.stroke()
        cr.move_to(3, 4.5)
        cr.line_to(3, 13)
        cr.arc_negative(4.5, 13, 1.5, pi, pi / 2)
        cr.line_to(11, 14.5)
        cr.stroke()
    elif name == "paste":
        _rr(cr, 2.5, 3, 11, 11.5, 1.5)
        cr.stroke()
        _rr(cr, 5.5, 1.5, 5, 3, 1)
        cr.stroke()
        L((5.5, 8), (10.5, 8))
        L((5.5, 11), (9, 11))
    elif name == "rename":
        _rr(cr, 1.5, 4.5, 13, 7, 1.3)
        cr.stroke()
        L((4, 8), (8, 8))
        L((10.5, 2.5), (10.5, 13.5))
        L((9, 2.5), (12, 2.5))
        L((9, 13.5), (12, 13.5))
    elif name == "delete" or name == "trash":
        L((2.5, 4), (13.5, 4))
        L((6, 4), (6.5, 2), (9.5, 2), (10, 4))
        cr.move_to(4, 4)
        cr.line_to(4.8, 14)
        cr.line_to(11.2, 14)
        cr.line_to(12, 4)
        cr.stroke()
        L((6.8, 6.8), (7, 11.5))
        L((9.2, 6.8), (9, 11.5))
    elif name == "sort":
        L((4.5, 2.5), (4.5, 13.5))
        L((2, 5), (4.5, 2.5), (7, 5))
        L((11.5, 2.5), (11.5, 13.5))
        L((9, 11), (11.5, 13.5), (14, 11))
    elif name == "view":
        for y in (3, 8, 13):
            L((2, y), (14, y))
    elif name == "more":
        for x in (3, 8, 13):
            cr.arc(x, 8, 1.1, 0, 2 * pi)
            cr.fill()
    elif name == "chevdown":
        L((4, 6), (8, 10), (12, 6))
    elif name == "chevright":
        L((6, 4), (10, 8), (6, 12))
    elif name == "close":
        L((3.5, 3.5), (12.5, 12.5))
        L((12.5, 3.5), (3.5, 12.5))
    elif name == "min":
        L((3, 8), (13, 8))
    elif name == "max":
        _rr(cr, 3, 3, 10, 10, 1.2)
        cr.stroke()
    elif name == "restore":
        _rr(cr, 3, 5, 8, 8, 1.2)
        cr.stroke()
        L((5, 3), (12, 3), (13, 4), (13, 11))
    elif name == "search":
        cr.arc(6.6, 6.6, 4.6, 0, 2 * pi)
        cr.stroke()
        L((10, 10), (14, 14))
    elif name == "pane":
        _rr(cr, 1.5, 2.5, 13, 11, 1.5)
        cr.stroke()
        L((10, 2.5), (10, 13.5))
    elif name == "terminal":
        _rr(cr, 1.5, 2.5, 13, 11, 1.5)
        cr.stroke()
        L((4, 6), (6.5, 8), (4, 10))
        L((8, 10.5), (11.5, 10.5))
    elif name == "properties":
        _rr(cr, 2.5, 1.5, 11, 13, 1.5)
        cr.stroke()
        for y in (5, 8, 11):
            cr.arc(5.2, y, 0.8, 0, 2 * pi)
            cr.fill()
            L((7.2, y), (11, y))
    elif name == "pin":
        cr.move_to(6, 2)
        cr.line_to(10, 2)
        cr.line_to(9.5, 6.5)
        cr.line_to(12, 9)
        cr.line_to(4, 9)
        cr.line_to(6.5, 6.5)
        cr.close_path()
        cr.stroke()
        L((8, 9), (8, 14))
    elif name == "pin-fill":
        cr.set_line_width(1.0)
        cr.translate(8, 8)
        cr.rotate(pi / 4)
        cr.translate(-8, -8)
        cr.move_to(6, 2)
        cr.line_to(10, 2)
        cr.line_to(9.5, 6.5)
        cr.line_to(12, 9)
        cr.line_to(4, 9)
        cr.line_to(6.5, 6.5)
        cr.close_path()
        cr.stroke()
        L((8, 9), (8, 14))
    elif name == "folder":
        cr.move_to(1.5, 4)
        cr.line_to(6, 4)
        cr.line_to(7.5, 5.5)
        cr.line_to(14.5, 5.5)
        cr.line_to(14.5, 13)
        cr.line_to(1.5, 13)
        cr.close_path()
        cr.stroke()
    elif name == "file":
        cr.move_to(3.5, 1.5)
        cr.line_to(9.5, 1.5)
        cr.line_to(12.5, 4.5)
        cr.line_to(12.5, 14.5)
        cr.line_to(3.5, 14.5)
        cr.close_path()
        cr.stroke()
        L((9.5, 1.5), (9.5, 4.5), (12.5, 4.5))
    elif name == "zip":
        _rr(cr, 2.5, 1.5, 11, 13, 1.5)
        cr.stroke()
        for y in (3, 5, 7):
            L((7, y), (9, y))
        _rr(cr, 6.5, 9, 3, 3.5, 0.6)
        cr.stroke()
    elif name == "extract":
        _rr(cr, 2.5, 6.5, 11, 8, 1.5)
        cr.stroke()
        L((8, 1.5), (8, 10))
        L((5.5, 7.5), (8, 10), (10.5, 7.5))
    elif name == "restoreitem":
        cr.arc(8.5, 8.5, 5, -pi * 0.9, pi * 0.6)
        cr.stroke()
        L((2, 3.5), (3.6, 6.6), (6.6, 5.4))
    elif name == "open":
        _rr(cr, 1.5, 1.5, 13, 13, 2)
        cr.stroke()
        L((7, 9), (12.5, 3.5))
        L((8.5, 3.5), (12.5, 3.5), (12.5, 7.5))
    elif name == "newtab":
        _rr(cr, 1.5, 3.5, 13, 10, 1.5)
        cr.stroke()
        L((1.5, 6), (8, 6))
        L((8, 3.5), (8, 6))
    elif name == "check":
        L((3, 8.5), (6.5, 12), (13, 4.5))
    elif name == "eject":
        cr.move_to(8, 3)
        cr.line_to(13, 9)
        cr.line_to(3, 9)
        cr.close_path()
        cr.stroke()
        L((3, 12.5), (13, 12.5))
    elif name == "details-view":
        for y in (3.5, 8, 12.5):
            _rr(cr, 1.5, y - 1.2, 2.4, 2.4, 0.5)
            cr.stroke()
            L((6, y), (14.5, y))
    elif name == "icons-view":
        for x in (2, 9):
            for y in (2, 9):
                _rr(cr, x, y, 5, 5, 1.2)
                cr.stroke()
    elif name == "selectall":
        _rr(cr, 2, 2, 12, 12, 1.5)
        cr.stroke()
        L((5, 8), (7.2, 10.2), (11, 6))
    elif name == "info":
        cr.arc(8, 8, 6, 0, 2 * pi)
        cr.stroke()
        L((8, 7), (8, 11.5))
        cr.arc(8, 4.8, 0.9, 0, 2 * pi)
        cr.fill()
    elif name == "share":
        cr.arc(4, 8, 1.8, 0, 2 * pi)
        cr.stroke()
        cr.arc(12, 3.8, 1.8, 0, 2 * pi)
        cr.stroke()
        cr.arc(12, 12.2, 1.8, 0, 2 * pi)
        cr.stroke()
        L((5.6, 7.1), (10.4, 4.7))
        L((5.6, 8.9), (10.4, 11.3))
    elif name == "network":
        _rr(cr, 5, 1.5, 6, 4.5, 1)
        cr.stroke()
        L((8, 6), (8, 9))
        L((3, 9), (13, 9))
        L((3, 9), (3, 11))
        L((13, 9), (13, 11))
        _rr(cr, 1, 11, 4, 3.5, 0.8)
        cr.stroke()
        _rr(cr, 11, 11, 4, 3.5, 0.8)
        cr.stroke()
    elif name == "link":
        cr.arc(5.5, 10.5, 3, pi * 0.25, pi * 1.75)
        cr.stroke()
        cr.arc(10.5, 5.5, 3, pi * 1.25, pi * 0.75)
        cr.stroke()
        L((6.5, 9.5), (9.5, 6.5))
    else:
        draw_glyph_extra(cr, name, L, pi)
    cr.restore()




# ----------------------------------------------------------------------------
# Shared Windows 11 dark style
# ----------------------------------------------------------------------------
BASE_CSS = """
* { font-family: "Segoe UI Variable Text", "Segoe UI", "Selawik", "Open Sans", "Noto Sans", sans-serif; }
window.fx, window.fx-dialog { background-color: #202020; color: #ffffff; font-size: 12px; }
.fx label { color: #ffffff; }
headerbar.fx-title { background: #202020; border: none; box-shadow: none; min-height: 40px; padding: 0; margin: 0; }
headerbar.fx-title:backdrop { background: #202020; }
.app-title { font-size: 12px; color: #ffffff; margin-left: 4px; }
.app-title:backdrop { color: rgba(255,255,255,0.55); }
button.wc { background: transparent; border: none; border-radius: 0; min-width: 46px; min-height: 32px; padding: 0; box-shadow: none; }
button.wc:hover { background-color: rgba(255,255,255,0.06); }
button.wc.close:hover { background-color: #C42B1C; }
.tabstrip { margin-top: 6px; margin-left: 6px; }
button.tab { outline-color: transparent; background: transparent; border: none; border-radius: 8px 8px 0 0; min-height: 34px;
   padding: 0 6px 0 12px; box-shadow: none; margin-right: 1px; }
button.tab:hover { background-color: rgba(255,255,255,0.04); }
button.tab.active { background-color: #2C2C2C; }
button.tab label { font-size: 12px; }
button.tab-x { background: transparent; border: none; border-radius: 4px; min-width: 24px; min-height: 24px; padding: 0; box-shadow: none; }
button.tab-x:hover { background-color: rgba(255,255,255,0.08); }
button.tab-new { background: transparent; border: none; border-radius: 4px; min-width: 32px; min-height: 28px; padding: 0;
   box-shadow: none; margin-top: 4px; margin-left: 2px; }
button.tab-new:hover { background-color: rgba(255,255,255,0.06); }
.bar { background-color: #2C2C2C; padding: 4px 8px; }
.bar-bottom { border-bottom: 1px solid rgba(255,255,255,0.06); }
button.tb, button.nb { background: transparent; border: none; border-radius: 4px; min-height: 32px; padding: 0 9px; box-shadow: none; color: #ffffff; }
button.nb { min-width: 34px; padding: 0; }
button.tb:hover, button.nb:hover { background-color: rgba(255,255,255,0.06); }
button.tb:active, button.nb:active { background-color: rgba(255,255,255,0.04); }
button.tb:disabled label { color: rgba(255,255,255,0.36); }
button.tb label { font-size: 12px; }
button.tb.on, button.nb.on { background-color: rgba(255,255,255,0.09); }
.vsep { background-color: rgba(255,255,255,0.08); min-width: 1px; margin: 6px 6px; }
.status { background-color: #202020; padding: 4px 12px; border-top: 1px solid rgba(255,255,255,0.06); }
.status label { font-size: 12px; color: rgba(255,255,255,0.786); }
.sec { color: rgba(255,255,255,0.786); }
.ter { color: rgba(255,255,255,0.545); }
.big-title { font-size: 20px; font-weight: 600; }
.sect-title { font-size: 14px; font-weight: 600; }
entry.field, entry.fx-search { background-color: rgba(255,255,255,0.06); color: #ffffff; border: 1px solid rgba(255,255,255,0.07);
   border-bottom: 1px solid rgba(255,255,255,0.54); border-radius: 4px; min-height: 30px; padding: 0 10px; box-shadow: none;
   font-size: 12px; caret-color: #ffffff; }
entry.field:focus, entry.fx-search:focus { background-color: #1c1c1c; border-bottom: 2px solid #4CC2FF; }
entry selection, textview text selection, entry selection:focus, textview text selection:focus { background-color: #0078D4; color: #ffffff; }
scrollbar { background: transparent; border: none; }
scrollbar slider { background-color: rgba(255,255,255,0.45); border-radius: 6px; min-width: 3px; min-height: 3px; border: none; }
scrollbar:hover slider { min-width: 6px; min-height: 6px; background-color: rgba(255,255,255,0.55); }
scrollbar trough { background: transparent; border: none; }
scale trough { background-color: rgba(255,255,255,0.3); border: none; border-radius: 2px; min-height: 4px; min-width: 4px; }
scale highlight { background-color: #4CC2FF; border: none; border-radius: 2px; min-height: 4px; min-width: 4px; }
scale slider { background-color: #4CC2FF; border: 5px solid #454545; border-radius: 50%; min-width: 12px; min-height: 12px; box-shadow: none; }
scale slider:hover { border-width: 4px; }
menu, .menu, .context-menu { background-color: #2C2C2C; color: #ffffff; border: 1px solid rgba(0,0,0,0.45); border-radius: 8px; padding: 4px; }
menu menuitem { padding: 6px 12px; border-radius: 4px; color: #ffffff; min-height: 18px; }
menu menuitem:hover { background-color: rgba(255,255,255,0.06); }
menu menuitem:disabled label { color: rgba(255,255,255,0.36); }
menu menuitem label { color: #ffffff; font-size: 12px; }
menu menuitem arrow { color: rgba(255,255,255,0.786); }
menu separator { background-color: rgba(255,255,255,0.08); margin: 4px 0; min-height: 1px; }
window.fx button, window.fx-dialog button { background-image: none; text-shadow: none; -gtk-icon-shadow: none; }
button.primary { background-color: #4CC2FF; color: #000000; border: none; border-radius: 4px; min-height: 30px; padding: 0 16px; box-shadow: none; }
button.primary label { color: #000000; }
button.primary:hover { background-color: #48B1E8; }
button.secondary { background-color: rgba(255,255,255,0.06); color: #ffffff; border: 1px solid rgba(255,255,255,0.09); border-radius: 4px; min-height: 30px; padding: 0 16px; box-shadow: none; }
button.secondary:hover { background-color: rgba(255,255,255,0.09); }
.dlg-body { background-color: #2B2B2B; padding: 24px; }
.dlg-foot { background-color: #202020; padding: 22px 24px; border-top: 1px solid rgba(0,0,0,0.3); }
.dlg-title { font-size: 20px; font-weight: 600; }
.fx-dialog label { color: #ffffff; }
.fx-dialog label.sec { color: rgba(255,255,255,0.786); }
.fx-dialog label.ter { color: rgba(255,255,255,0.545); }
checkbutton check { background-color: rgba(0,0,0,0.1); border: 1px solid rgba(255,255,255,0.6); border-radius: 4px; min-width: 18px; min-height: 18px; -gtk-icon-source: none; color: #000000; }
checkbutton check:checked { background-color: #4CC2FF; border-color: #4CC2FF; -gtk-icon-source: -gtk-icontheme("object-select-symbolic"); }
checkbutton label { color: #ffffff; font-size: 12px; margin-left: 6px; }
radiobutton radio { background-color: rgba(0,0,0,0.1); border: 1px solid rgba(255,255,255,0.6); border-radius: 50%; min-width: 18px; min-height: 18px; -gtk-icon-source: none; }
radiobutton radio:checked { background-color: #000000; border: 5px solid #4CC2FF; }
radiobutton label { color: #ffffff; font-size: 12px; margin-left: 6px; }
switch { background-color: transparent; border: 1px solid rgba(255,255,255,0.6); border-radius: 12px; min-width: 40px; min-height: 18px; }
switch:checked { background-color: #4CC2FF; border-color: #4CC2FF; }
switch slider { background-color: rgba(255,255,255,0.8); border-radius: 50%; min-width: 12px; min-height: 12px; margin: 3px; border: none; box-shadow: none; }
switch:checked slider { background-color: #000000; }
switch image { color: transparent; }
combobox button, combobox box { background-color: rgba(255,255,255,0.06); color: #ffffff; border: 1px solid rgba(255,255,255,0.07); border-radius: 4px; box-shadow: none; min-height: 30px; }
combobox button cellview, combobox button label, combobox arrow { color: #ffffff; }
spinbutton { background-color: rgba(255,255,255,0.06); color: #ffffff; border: 1px solid rgba(255,255,255,0.07); border-radius: 4px; box-shadow: none; }
spinbutton entry { background: transparent; border: none; box-shadow: none; color: #ffffff; }
spinbutton button { background: transparent; border: none; box-shadow: none; color: #ffffff; }
tooltip, tooltip.background { background-color: #2C2C2C; border: 1px solid rgba(0,0,0,0.4); border-radius: 4px; }
tooltip label { color: #ffffff; font-size: 12px; }
.set-group { background-color: rgba(255,255,255,0.05); border-radius: 4px; border: 1px solid rgba(0,0,0,0.2); padding: 12px 16px; }
.set-head { font-size: 13px; }
.set-desc { font-size: 12px; color: rgba(255,255,255,0.6); }
"""


def apply_css(extra=""):
    prov = Gtk.CssProvider()
    prov.load_from_data((BASE_CSS + extra).encode())
    Gtk.StyleContext.add_provider_for_screen(Gdk.Screen.get_default(), prov,
                                             Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION + 10)
    Gtk.Settings.get_default().set_property("gtk-application-prefer-dark-theme", True)


def draw_glyph_extra(cr, name, L, pi):
    if name == "save":
        _rr(cr, 2, 2, 12, 12, 1.5)
        cr.stroke()
        _rr(cr, 4.5, 2, 6, 4, 0.5)
        cr.stroke()
        _rr(cr, 4.5, 9, 7, 5, 0.5)
        cr.stroke()
    elif name == "undo":
        cr.move_to(3, 7)
        cr.curve_to(6, 3.5, 13, 4.5, 13, 10)
        cr.stroke()
        L((3, 3), (3, 7), (7, 7))
    elif name == "redo":
        cr.move_to(13, 7)
        cr.curve_to(10, 3.5, 3, 4.5, 3, 10)
        cr.stroke()
        L((13, 3), (13, 7), (9, 7))
    elif name == "replace":
        L((2, 5), (10, 5))
        L((7.5, 2.5), (10, 5), (7.5, 7.5))
        L((14, 11), (6, 11))
        L((8.5, 8.5), (6, 11), (8.5, 13.5))
    elif name == "zoomin":
        cr.arc(6.6, 6.6, 4.6, 0, 2 * pi)
        cr.stroke()
        L((10, 10), (14, 14))
        L((4.6, 6.6), (8.6, 6.6))
        L((6.6, 4.6), (6.6, 8.6))
    elif name == "zoomout":
        cr.arc(6.6, 6.6, 4.6, 0, 2 * pi)
        cr.stroke()
        L((10, 10), (14, 14))
        L((4.6, 6.6), (8.6, 6.6))
    elif name == "fit":
        L((2, 5.5), (2, 2), (5.5, 2))
        L((10.5, 2), (14, 2), (14, 5.5))
        L((14, 10.5), (14, 14), (10.5, 14))
        L((5.5, 14), (2, 14), (2, 10.5))
    elif name == "wrap":
        L((2, 3), (14, 3))
        cr.move_to(2, 8)
        cr.line_to(11.5, 8)
        cr.curve_to(15, 8, 15, 13, 11.5, 13)
        cr.line_to(8, 13)
        cr.stroke()
        L((9.5, 11.3), (8, 13), (9.5, 14.7))
        L((2, 13), (5, 13))
    elif name == "play":
        cr.move_to(4.5, 2.5)
        cr.line_to(13, 8)
        cr.line_to(4.5, 13.5)
        cr.close_path()
        cr.fill()
    elif name == "pause":
        _rr(cr, 3.5, 2.5, 3, 11, 0.8)
        cr.fill()
        _rr(cr, 9.5, 2.5, 3, 11, 0.8)
        cr.fill()
    elif name in ("next", "prev"):
        if name == "prev":
            cr.translate(16, 0)
            cr.scale(-1, 1)
        cr.move_to(3, 3)
        cr.line_to(10.5, 8)
        cr.line_to(3, 13)
        cr.close_path()
        cr.fill()
        _rr(cr, 11, 3, 2, 10, 0.6)
        cr.fill()
    elif name == "shuffle":
        L((2, 4), (5, 4), (11, 12), (14, 12))
        L((2, 12), (5, 12), (11, 4), (14, 4))
        L((12, 2), (14, 4), (12, 6))
        L((12, 10), (14, 12), (12, 14))
    elif name in ("repeat", "repeat1"):
        cr.move_to(3, 9)
        cr.line_to(3, 6)
        cr.arc(5, 6, 2, pi, 1.5 * pi)
        cr.line_to(13, 4)
        cr.stroke()
        L((11, 2), (13, 4), (11, 6))
        cr.move_to(13, 7)
        cr.line_to(13, 10)
        cr.arc(11, 10, 2, 0, 0.5 * pi)
        cr.line_to(3, 12)
        cr.stroke()
        L((5, 10), (3, 12), (5, 14))
        if name == "repeat1":
            cr.set_font_size(5)
            cr.move_to(6.8, 9.8)
            cr.show_text("1")
    elif name in ("volume", "mute"):
        cr.move_to(1.5, 6)
        cr.line_to(4.5, 6)
        cr.line_to(8, 2.5)
        cr.line_to(8, 13.5)
        cr.line_to(4.5, 10)
        cr.line_to(1.5, 10)
        cr.close_path()
        cr.stroke()
        if name == "mute":
            L((10.5, 6), (14.5, 10))
            L((14.5, 6), (10.5, 10))
        else:
            cr.arc(8, 8, 3.5, -pi / 3.5, pi / 3.5)
            cr.stroke()
            cr.arc(8, 8, 6.2, -pi / 3.5, pi / 3.5)
            cr.stroke()
    elif name == "fullscreen":
        L((2, 6), (2, 2), (6, 2))
        L((10, 2), (14, 2), (14, 6))
        L((14, 10), (14, 14), (10, 14))
        L((6, 14), (2, 14), (2, 10))
        L((2, 2), (6, 6))
        L((14, 14), (10, 10))
    elif name == "unfullscreen":
        L((6, 2), (6, 6), (2, 6))
        L((10, 2), (10, 6), (14, 6))
        L((10, 14), (10, 10), (14, 10))
        L((6, 14), (6, 10), (2, 10))
    elif name == "rotate":
        cr.arc(8, 9, 5, pi * 1.15, pi * 2.85)
        cr.stroke()
        L((2.5, 2.5), (3.4, 6.4), (7.2, 5.4))
    elif name == "heart":
        cr.move_to(8, 13.5)
        cr.curve_to(1, 8, 1.5, 2.5, 5, 2.5)
        cr.curve_to(6.5, 2.5, 7.5, 3.5, 8, 4.5)
        cr.curve_to(8.5, 3.5, 9.5, 2.5, 11, 2.5)
        cr.curve_to(14.5, 2.5, 15, 8, 8, 13.5)
        cr.stroke()
    elif name == "pen":
        L((2.5, 13.5), (3.2, 10.5), (11, 2.7), (13.3, 5), (5.5, 12.8), (2.5, 13.5))
        L((9.5, 4.2), (11.8, 6.5))
    elif name == "highlighter":
        L((3, 13.5), (13, 13.5))
        cr.move_to(5, 11)
        cr.line_to(11, 3)
        cr.line_to(13.5, 5)
        cr.line_to(7.5, 12.5)
        cr.line_to(5, 12.5)
        cr.close_path()
        cr.stroke()
    elif name == "eraser":
        cr.move_to(2.5, 10)
        cr.line_to(9, 3.5)
        cr.line_to(13.5, 8)
        cr.line_to(8, 13.5)
        cr.line_to(5.5, 13.5)
        cr.close_path()
        cr.stroke()
        L((6, 6.5), (10.5, 11))
        L((8, 13.5), (14, 13.5))
    elif name == "crop":
        L((4.5, 1.5), (4.5, 11.5), (14.5, 11.5))
        L((1.5, 4.5), (11.5, 4.5), (11.5, 14.5))
    elif name == "camera":
        _rr(cr, 1.5, 4, 13, 9.5, 1.6)
        cr.stroke()
        L((5, 4), (6, 2.5), (10, 2.5), (11, 4))
        cr.arc(8, 8.8, 2.6, 0, 2 * pi)
        cr.stroke()
    elif name == "timer":
        cr.arc(8, 9, 5.5, 0, 2 * pi)
        cr.stroke()
        L((8, 9), (8, 5.8))
        L((6.3, 1.8), (9.7, 1.8))
    elif name == "settings":
        n = 8
        cr.new_path()
        for i in range(n * 2):
            a = i * pi / n
            r = 6.6 if i % 2 == 0 else 5.0
            a1, a2 = a - pi / (n * 2.4), a + pi / (n * 2.4)
            cr.line_to(8 + r * math.cos(a1), 8 + r * math.sin(a1))
            cr.line_to(8 + r * math.cos(a2), 8 + r * math.sin(a2))
        cr.close_path()
        cr.stroke()
        cr.arc(8, 8, 2.2, 0, 2 * pi)
        cr.stroke()
    elif name == "history":
        cr.arc(8, 8, 6, pi * 1.05, pi * 2.85)
        cr.stroke()
        L((1.2, 6.2), (2.3, 8.6), (4.6, 7.3))
        L((8, 4.6), (8, 8.2), (10.5, 9.7))
    elif name == "image":
        _rr(cr, 1.5, 2.5, 13, 11, 1.5)
        cr.stroke()
        L((1.5, 11), (5.5, 7), (9, 10.5), (11, 8.5), (14.5, 12))
        cr.arc(10.5, 5.5, 1.2, 0, 2 * pi)
        cr.stroke()
    elif name == "music":
        cr.arc(4.5, 12, 2, 0, 2 * pi)
        cr.stroke()
        cr.arc(12, 10.5, 2, 0, 2 * pi)
        cr.stroke()
        L((6.5, 12), (6.5, 3.5), (14, 2), (14, 10.5))
    elif name == "video":
        _rr(cr, 1.5, 3.5, 9.5, 9, 1.5)
        cr.stroke()
        L((11, 6.5), (14.5, 4.5), (14.5, 11.5), (11, 9.5))
    elif name == "queue":
        for y in (3, 7):
            L((2, y), (14, y))
        L((2, 11), (8, 11))
        cr.move_to(10.5, 9)
        cr.line_to(14, 11.5)
        cr.line_to(10.5, 14)
        cr.close_path()
        cr.fill()
    elif name == "edit":
        L((2.5, 13.5), (3.2, 10.5), (11, 2.7), (13.3, 5), (5.5, 12.8), (2.5, 13.5))
    elif name == "slideshow":
        _rr(cr, 1.5, 2.5, 13, 9, 1.5)
        cr.stroke()
        cr.move_to(6.5, 5)
        cr.line_to(10, 7)
        cr.line_to(6.5, 9)
        cr.close_path()
        cr.fill()
        L((5, 14), (11, 14))
    elif name == "print":
        _rr(cr, 1.5, 6, 13, 6, 1.2)
        cr.stroke()
        L((4.5, 6), (4.5, 1.5), (11.5, 1.5), (11.5, 6))
        _rr(cr, 4.5, 9.5, 7, 5, 0.5)
        cr.stroke()
    elif name == "wallpaper":
        _rr(cr, 1.5, 2.5, 13, 9, 1.2)
        cr.stroke()
        L((1.5, 9.5), (5, 6), (8, 9), (10, 7), (14.5, 10.5))
        L((5.5, 14), (10.5, 14))
        L((8, 11.5), (8, 14))
    elif name == "list":
        for y in (3.5, 8, 12.5):
            cr.arc(2.5, y, 0.9, 0, 2 * pi)
            cr.fill()
            L((5.5, y), (14, y))
    elif name == "add":
        L((8, 2.5), (8, 13.5))
        L((2.5, 8), (13.5, 8))
    elif name == "split":
        _rr(cr, 1.5, 2.5, 13, 11, 1.5)
        cr.stroke()
        L((8, 2.5), (8, 13.5))
    elif name == "keyboard":
        _rr(cr, 1, 3.5, 14, 9, 1.5)
        cr.stroke()
        for x in (4, 6.7, 9.3, 12):
            cr.rectangle(x - 0.5, 6, 1, 1)
        cr.fill()
        L((4.5, 10), (11.5, 10))


class Icon(Gtk.DrawingArea):
    """Monochrome glyph icon."""

    def __init__(self, name, size=16, color=None):
        super().__init__()
        self.name = name
        self.size = size
        self.color = color
        self.set_size_request(size, size)
        self.set_valign(Gtk.Align.CENTER)
        self.connect("draw", self._draw)

    def set_icon(self, name):
        self.name = name
        self.queue_draw()

    def _draw(self, w, cr):
        col = self.color or (1, 1, 1, 1)
        p = self.get_parent()
        if not self.is_sensitive() or (p and not p.is_sensitive()):
            col = (1, 1, 1, 0.36)
        draw_glyph(cr, self.name, self.size, col)


class WinTitlebar(Gtk.HeaderBar):
    """Title bar with Windows 11 caption buttons. Pack your own widgets with pack_start()."""

    def __init__(self, window):
        super().__init__()
        self.win = window
        self.get_style_context().add_class("fx-title")
        self.set_show_close_button(False)
        self.set_custom_title(Gtk.Box())
        wc = Gtk.Box(spacing=0)
        wc.set_valign(Gtk.Align.START)
        for name, cb, extra in (("min", lambda *_: window.iconify(), ""),
                                ("max", lambda *_: self.toggle_max(), ""),
                                ("close", lambda *_: window.close(), "close")):
            b = Gtk.Button()
            b.get_style_context().add_class("wc")
            if extra:
                b.get_style_context().add_class(extra)
            ic = Icon(name, 10)
            b.add(ic)
            b.connect("clicked", cb)
            if name == "max":
                self.max_icon = ic
            wc.pack_start(b, False, False, 0)
        self.pack_end(wc)
        window.connect("window-state-event", self._wstate)
        window.set_titlebar(self)

    def toggle_max(self):
        if self.win.is_maximized():
            self.win.unmaximize()
        else:
            self.win.maximize()

    def _wstate(self, w, ev):
        maxed = bool(ev.new_window_state & Gdk.WindowState.MAXIMIZED)
        self.max_icon.set_icon("restore" if maxed else "max")
        return False


def app_title(text, logo_draw):
    """Little logo + app name for the left of the title bar."""
    box = Gtk.Box(spacing=8)
    box.set_margin_start(14)
    da = Gtk.DrawingArea()
    da.set_size_request(16, 16)
    da.set_valign(Gtk.Align.CENTER)
    da.connect("draw", lambda w, cr: logo_draw(cr, 16))
    box.pack_start(da, False, False, 0)
    lb = Gtk.Label(label=text)
    lb.get_style_context().add_class("app-title")
    box.pack_start(lb, False, False, 0)
    return box, lb


class JsonSettings(dict):
    def __init__(self, app_dir, defaults):
        super().__init__(defaults)
        self.dir = os.path.join(HOME, ".config", app_dir)
        self.file = os.path.join(self.dir, "settings.json")
        try:
            with open(self.file) as f:
                self.update(json.load(f))
        except (OSError, ValueError):
            pass

    def save(self):
        try:
            os.makedirs(self.dir, exist_ok=True)
            tmp = self.file + ".tmp"
            with open(tmp, "w") as f:
                json.dump(self, f, indent=1)
            os.replace(tmp, self.file)
        except OSError:
            pass


def vsep():
    s = Gtk.Box()
    s.get_style_context().add_class("vsep")
    return s


def logo_pixbuf(draw, size):
    surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, size, size)
    draw(cairo.Context(surf), size)
    return Gdk.pixbuf_get_from_surface(surf, 0, 0, size, size)
def label(text="", cls=None, xalign=0.0, ellipsize=False, wrap=False, markup=False):
    lb = Gtk.Label()
    if markup:
        lb.set_markup(text)
    else:
        lb.set_text(text)
    lb.set_xalign(xalign)
    if cls:
        for c in cls.split():
            lb.get_style_context().add_class(c)
    if ellipsize:
        lb.set_ellipsize(Pango.EllipsizeMode.END)
    if wrap:
        lb.set_line_wrap(True)
        lb.set_line_wrap_mode(Pango.WrapMode.WORD_CHAR)
    return lb


def add_cls(w, *cls):
    ctx = w.get_style_context()
    for c in cls:
        ctx.add_class(c)
    return w


def tb_button(icon, text, cb=None, chev=False, tip=None):
    b = Gtk.Button()
    add_cls(b, "tb")
    box = Gtk.Box(spacing=7)
    if icon:
        box.pack_start(Icon(icon), False, False, 0)
    if text:
        box.pack_start(Gtk.Label(label=text), False, False, 0)
    if chev:
        box.pack_start(Icon("chevdown", 10), False, False, 0)
    b.add(box)
    b.set_relief(Gtk.ReliefStyle.NONE)
    b.set_tooltip_text(tip or text or None)
    if cb:
        b.connect("clicked", lambda w: cb(w))
    return b


def icon_button(icon, cb, cls="nb", tip=None, size=16):
    b = Gtk.Button()
    add_cls(b, cls)
    b.add(Icon(icon, size))
    b.set_relief(Gtk.ReliefStyle.NONE)
    if tip:
        b.set_tooltip_text(tip)
    b.connect("clicked", lambda w: cb(w))
    return b


def build_menu(spec):
    """spec: list of None (separator) or dicts: label, cb, icon, place, accel, sensitive, checked, sub."""
    menu = Gtk.Menu()
    add_cls(menu, "context-menu")
    for it in spec:
        if it is None:
            menu.append(Gtk.SeparatorMenuItem())
            continue
        mi = Gtk.MenuItem()
        box = Gtk.Box(spacing=12)
        ic = None
        if it.get("checked"):
            ic = Icon("check", 16)
        elif it.get("pixbuf") is not None:
            ic = Gtk.Image.new_from_pixbuf(it["pixbuf"])
        elif it.get("icon"):
            ic = Icon(it["icon"], 16)
        if ic is None:
            ic = Gtk.Box()
            ic.set_size_request(16, 16)
        box.pack_start(ic, False, False, 0)
        lb = Gtk.Label(label=it["label"])
        lb.set_xalign(0)
        box.pack_start(lb, True, True, 0)
        if it.get("accel"):
            al = Gtk.Label(label=it["accel"])
            al.get_style_context().add_class("dim-label")
            al.set_opacity(0.55)
            al.set_margin_start(24)
            box.pack_end(al, False, False, 0)
        mi.add(box)
        mi.set_sensitive(it.get("sensitive", True))
        if it.get("sub") is not None:
            mi.set_submenu(build_menu(it["sub"]))
        elif it.get("cb"):
            cb = it["cb"]
            mi.connect("activate", lambda w, cb=cb: GLib.idle_add(cb))
        menu.append(mi)
    menu.show_all()
    return menu


def popup_menu(menu, widget, event=None):
    menu.attach_to_widget(widget, None)
    if event is not None:
        menu.popup_at_pointer(event)
    else:
        menu.popup_at_widget(widget, Gdk.Gravity.SOUTH_WEST, Gdk.Gravity.NORTH_WEST, None)


# ----------------------------------------------------------------------------
# Windows 11 style dialogs
# ----------------------------------------------------------------------------
class WinDialog(Gtk.Window):
    def __init__(self, parent, title, body=None, primary="OK", secondary="Cancel", width=440, extra=None,
                 markup=False):
        super().__init__(transient_for=parent, modal=True)
        add_cls(self, "fx-dialog")
        self.set_decorated(False)
        self.set_resizable(False)
        self.set_default_size(width, -1)
        self.set_position(Gtk.WindowPosition.CENTER_ON_PARENT)
        self.set_type_hint(Gdk.WindowTypeHint.DIALOG)
        self.set_title(title)
        self.cb = None
        outer = Gtk.Box(orientation=Gtk.Orientation.VERTICAL)
        self.body = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=12)
        add_cls(self.body, "dlg-body")
        self.body.pack_start(label(title, "dlg-title"), False, False, 0)
        if body:
            lb = label(body, wrap=True, markup=markup)
            lb.set_max_width_chars(60)
            self.body.pack_start(lb, False, False, 0)
        if extra:
            self.body.pack_start(extra, False, False, 0)
        outer.pack_start(self.body, True, True, 0)
        self.foot = Gtk.Box(spacing=8, homogeneous=True)
        add_cls(self.foot, "dlg-foot")
        self.primary_btn = None
        if primary:
            pb = Gtk.Button(label=primary)
            add_cls(pb, "primary")
            pb.connect("clicked", lambda *_: self.done(True))
            self.foot.pack_start(pb, True, True, 0)
            pb.set_can_default(True)
            self.set_default(pb)
            self.primary_btn = pb
        if secondary:
            sb = Gtk.Button(label=secondary)
            add_cls(sb, "secondary")
            sb.connect("clicked", lambda *_: self.done(False))
            self.foot.pack_start(sb, True, True, 0)
        if primary or secondary:
            outer.pack_start(self.foot, False, False, 0)
        self.add(outer)
        self.connect("key-press-event", self._key)

    def _key(self, w, ev):
        if ev.keyval == Gdk.KEY_Escape:
            self.done(False)
            return True
        return False

    def done(self, ok):
        cb = self.cb
        self.cb = None
        self.hide()
        if cb:
            cb(ok)
        self.destroy()

    def ask(self, cb=None):
        self.cb = cb
        self.show_all()
        if self.primary_btn:
            self.primary_btn.grab_focus()


def info_dialog(parent, title, body):
    WinDialog(parent, title, body, primary="OK", secondary=None).ask()


def confirm(parent, title, body, yes, cb, no="Cancel"):
    WinDialog(parent, title, body, primary=yes, secondary=no).ask(cb)


def error_list_dialog(parent, title, errors):
    lines = []
    for p, msg in errors[:12]:
        lines.append(f"{os.path.basename(p) or p}: {msg}" if p else msg)
    if len(errors) > 12:
        lines.append(f"...and {len(errors) - 12} more")
    info_dialog(parent, title, "\n".join(lines))




# ----------------------------------------------------------------------------
# App Store
# ----------------------------------------------------------------------------
import hashlib  # noqa: E402
import tempfile  # noqa: E402
import urllib.request  # noqa: E402

APP_ID = "io.github.pistore"
HELPER = "/usr/local/libexec/pi-store-helper"
CACHE = os.path.join(HOME, ".cache", "pi-store")
GH = "wvfouram"
DEFAULTS = {"width": 1180, "height": 760}

# Windows-style Pi apps: repo, name, short text, category, screenshots
PI_APPS = [
    ("pi-start", "Start menu", "Windows 11 Start menu with search, pinned apps and recommended files. Replaces the raspberry menu and opens with the Super key.", "Desktop", ["start", "search", "allapps", "power"]),
    ("pi-explorer", "File Explorer", "Windows 11 File Explorer with tabs, Home, This PC, Network sharing and search. Replaces the old file manager.", "Desktop", ["home", "thispc", "network", "search"]),
    ("pi-taskmgr", "Task Manager", "Processes, performance graphs, startup apps and services. Opens with Ctrl+Shift+Esc.", "System", ["processes", "cpu", "network"]),
    ("pi-settings", "Settings", "Display, sound, Bluetooth, Wi-Fi, background, dark mode, apps, time zone and updates in one place.", "System", ["system", "display", "wifi", "bluetooth"]),
    ("pi-sysmon", "Temperature and voltage", "CPU temperature and input voltage next to the clock, with a details panel for power, throttling and fan speed.", "System", ["details", "rails"]),
    ("pi-notepad", "Notepad", "Tabs, find and replace, and it remembers what you had open.", "Productivity", ["notepad", "settings"]),
    ("pi-calculator", "Calculator", "Standard, scientific, programmer, date math and unit converters.", "Productivity", ["standard", "scientific", "programmer", "converter"]),
    ("pi-photos", "Photos", "Gallery and viewer with zoom, rotate, slideshow and file info.", "Photo and video", ["gallery", "viewer", "info"]),
    ("pi-mediaplayer", "Media Player", "Music and video library, play queue, shuffle and repeat.", "Photo and video", ["music", "nowplaying", "videos"]),
    ("pi-snip", "Snipping Tool", "Super+Shift+S to snip, then mark it up with pen and highlighter.", "Productivity", ["editor", "start"]),
    ("pi-terminal", "Terminal", "Tabbed terminal with profiles and color schemes.", "Developer tools", ["terminal", "settings"]),
    ("pi-clipboard", "Clipboard history", "Super+V shows the last 25 things you copied. Pin the ones you use a lot.", "Productivity", ["clipboard", "menu"]),
    ("pi-clock", "Clock", "Alarms, timers, stopwatch, world clock and focus sessions.", "Productivity", ["timer", "alarm", "focus", "worldclock"]),
    ("pi-weather", "Weather", "Current conditions, hourly and 10-day forecasts for any city.", "Productivity", ["forecast", "details"]),
]

# Regular apps from the Raspberry Pi OS / Debian package lists.
# key, name, packages to try (first one available wins), category, icon names, description
APT_APPS = [
    ("chromium", "Chromium", ["chromium", "chromium-browser"], "Internet", ["chromium", "chromium-browser"], "Fast web browser, the open-source base of Google Chrome."),
    ("firefox", "Firefox", ["firefox", "firefox-esr"], "Internet", ["firefox", "firefox-esr"], "Private, customizable web browser from Mozilla."),
    ("thunderbird", "Thunderbird", ["thunderbird"], "Internet", ["thunderbird"], "Email, calendar and contacts."),
    ("remmina", "Remmina", ["remmina"], "Internet", ["org.remmina.Remmina", "remmina"], "Remote desktop client for RDP, VNC and SSH."),
    ("transmission", "Transmission", ["transmission-gtk"], "Internet", ["transmission"], "Simple, lightweight torrent client."),
    ("vlc", "VLC media player", ["vlc"], "Photo and video", ["vlc"], "Plays almost any video or audio file, DVD or stream."),
    ("gimp", "GIMP", ["gimp"], "Photo and video", ["gimp"], "Powerful photo editor and image painter."),
    ("krita", "Krita", ["krita"], "Photo and video", ["krita"], "Digital painting and drawing."),
    ("inkscape", "Inkscape", ["inkscape"], "Photo and video", ["inkscape", "org.inkscape.Inkscape"], "Vector graphics for logos, diagrams and laser-cut designs."),
    ("shotwell", "Shotwell", ["shotwell"], "Photo and video", ["shotwell", "org.gnome.Shotwell"], "Organize and edit your photo collection."),
    ("audacity", "Audacity", ["audacity"], "Photo and video", ["audacity"], "Record and edit audio."),
    ("kdenlive", "Kdenlive", ["kdenlive"], "Photo and video", ["kdenlive", "org.kde.kdenlive"], "Video editor with timeline, effects and titles."),
    ("obs", "OBS Studio", ["obs-studio"], "Photo and video", ["com.obsproject.Studio", "obs"], "Record your screen and stream live."),
    ("libreoffice", "LibreOffice", ["libreoffice"], "Productivity", ["libreoffice-startcenter", "libreoffice-main"], "Full office suite: Writer, Calc, Impress and more."),
    ("thonny", "Thonny", ["thonny"], "Developer tools", ["thonny", "org.thonny.Thonny"], "Python editor made for beginners and the Raspberry Pi."),
    ("geany", "Geany", ["geany"], "Developer tools", ["geany"], "Light, fast code editor."),
    ("code", "Visual Studio Code", ["code"], "Developer tools", ["vscode", "code", "com.visualstudio.code"], "Microsoft's code editor, built for the Raspberry Pi."),
    ("arduino", "Arduino IDE", ["arduino"], "Developer tools", ["arduino", "arduino-ide"], "Write and upload sketches to Arduino and ESP boards."),
    ("mu", "Mu", ["mu-editor"], "Developer tools", ["mu", "mu-editor"], "Simple Python editor for MicroPython, CircuitPython and games."),
    ("openscad", "OpenSCAD", ["openscad"], "Maker", ["openscad"], "Design 3D-printable parts by writing code."),
    ("freecad", "FreeCAD", ["freecad"], "Maker", ["freecad", "org.freecad.FreeCAD"], "Parametric 3D CAD for real-world parts."),
    ("prusaslicer", "PrusaSlicer", ["prusa-slicer"], "Maker", ["PrusaSlicer", "prusa-slicer"], "Slice 3D models for your printer."),
    ("kicad", "KiCad", ["kicad"], "Maker", ["kicad", "org.kicad.kicad"], "Draw schematics and design circuit boards."),
    ("blender", "Blender", ["blender"], "Maker", ["blender"], "3D modeling, animation and rendering."),
    ("retroarch", "RetroArch", ["retroarch"], "Games", ["retroarch", "com.libretro.RetroArch"], "Play classic console games with one front end."),
    ("luanti", "Luanti (Minetest)", ["luanti", "minetest"], "Games", ["luanti", "minetest", "net.minetest.minetest"], "Block-building sandbox game, like Minecraft."),
    ("supertuxkart", "SuperTuxKart", ["supertuxkart"], "Games", ["supertuxkart"], "Kart racing with power-ups and online play."),
    ("chess", "GNOME Chess", ["gnome-chess"], "Games", ["org.gnome.Chess", "gnome-chess"], "Play chess against the computer or a friend."),
    ("htop", "htop", ["htop"], "System", ["htop"], "Live process viewer for the terminal."),
    ("gparted", "GParted", ["gparted"], "System", ["gparted"], "Resize, format and manage disk partitions."),
    ("wireshark", "Wireshark", ["wireshark"], "System", ["org.wireshark.Wireshark", "wireshark"], "See and analyze network traffic."),
]

CATEGORIES = ["Desktop", "System", "Productivity", "Internet", "Photo and video", "Developer tools", "Maker", "Games"]

CSS = """
.rail { background-color: #202020; padding: 6px 4px; }
button.railbtn { background: transparent; border: none; border-radius: 6px; padding: 8px 2px; box-shadow: none; min-width: 72px; }
button.railbtn:hover { background-color: rgba(255,255,255,0.06); }
button.railbtn.sel { background-color: rgba(255,255,255,0.08); }
button.railbtn label { font-size: 11px; color: rgba(255,255,255,0.8); }
button.railbtn.sel label { color: #ffffff; font-weight: 600; }
.page { background-color: #272727; border-top-left-radius: 8px; border-top: 1px solid rgba(255,255,255,0.05);
   border-left: 1px solid rgba(255,255,255,0.05); }
.page-title { font-size: 28px; font-weight: 600; }
.sec-title { font-size: 18px; font-weight: 600; }
.hero label { color: #ffffff; }
.hero-title { font-size: 30px; font-weight: 600; }
.hero-sub { font-size: 14px; }
button.card { background-color: #2D2D2D; border: 1px solid rgba(0,0,0,0.25); border-radius: 8px; padding: 14px; box-shadow: none; }
button.card:hover { background-color: #333333; }
.card-name { font-size: 13px; font-weight: 600; }
.card-cat { font-size: 11px; color: rgba(255,255,255,0.6); }
.card-desc { font-size: 12px; color: rgba(255,255,255,0.72); }
.tag-ok { font-size: 11px; color: #6CCB5F; }
.tag-upd { font-size: 11px; color: #4CC2FF; }
.d-name { font-size: 28px; font-weight: 600; }
.d-pub { font-size: 13px; color: #4CC2FF; }
.d-desc { font-size: 13px; }
.d-key { font-size: 12px; color: rgba(255,255,255,0.6); }
.d-val { font-size: 12px; }
.info-card { background-color: #2D2D2D; border: 1px solid rgba(0,0,0,0.25); border-radius: 8px; padding: 18px; }
.log { background-color: #1C1C1C; border-radius: 6px; padding: 8px; }
.err { font-size: 12px; color: #FF99A4; }
entry.ssearch { background-color: rgba(255,255,255,0.06); color: #ffffff; border: 1px solid rgba(255,255,255,0.07);
   border-bottom: 1px solid rgba(255,255,255,0.4); border-radius: 4px; min-height: 30px; padding: 0 10px; box-shadow: none; }
entry.ssearch:focus { background-color: #1c1c1c; border-bottom: 2px solid #4CC2FF; }
progressbar trough { background-color: rgba(255,255,255,0.12); border: none; border-radius: 3px; min-height: 4px; }
progressbar progress { background-color: #4CC2FF; border: none; border-radius: 3px; min-height: 4px; }
button.chip { background-color: rgba(255,255,255,0.06); border: 1px solid rgba(255,255,255,0.08); border-radius: 15px; padding: 2px 14px; box-shadow: none; }
button.chip.sel { background-color: #4CC2FF; border-color: #4CC2FF; }
button.chip.sel label { color: #000000; }
button.chip label { font-size: 12px; }
"""


def draw_logo(cr, s):
    """A shopping bag with four soft tiles."""
    cr.save()
    cr.scale(s / 16.0, s / 16.0)
    g = cairo.LinearGradient(0, 0, 16, 16)
    g.add_color_stop_rgb(0, 0.33, 0.80, 1.0)
    g.add_color_stop_rgb(1, 0.0, 0.42, 0.85)
    _rr(cr, 1.5, 4.5, 13, 10.5, 2)
    cr.set_source(g)
    cr.fill()
    cr.set_source_rgb(0.33, 0.80, 1.0)
    cr.set_line_width(1.3)
    cr.arc(8, 4.5, 2.6, math.pi, 2 * math.pi)
    cr.stroke()
    cr.set_source_rgba(1, 1, 1, 0.95)
    for x, y in ((5, 7.2), (8.3, 7.2), (5, 10.5), (8.3, 10.5)):
        _rr(cr, x, y, 2.7, 2.7, 0.6)
        cr.fill()
    cr.restore()


_orig_extra = draw_glyph_extra


def draw_glyph_extra(cr, name, L, pi):  # noqa: F811
    if name == "home":
        L((2, 7.5), (8, 2.2), (14, 7.5))
        L((3.8, 6.2), (3.8, 13.8), (12.2, 13.8), (12.2, 6.2))
    elif name == "apps":
        for x, y in ((2.5, 2.5), (9, 2.5), (2.5, 9), (9, 9)):
            _rr(cr, x, y, 4.5, 4.5, 1)
            cr.stroke()
    elif name == "library":
        L((2.5, 2.5), (2.5, 13.5))
        L((6, 2.5), (6, 13.5))
        L((9, 3), (12.8, 13))
        L((2.5, 13.5), (14, 13.5))
    elif name == "windowsy":
        for x, y in ((2.5, 2.5), (8.5, 2.5), (2.5, 8.5), (8.5, 8.5)):
            _rr(cr, x, y, 5, 5, 1.6)
            cr.stroke()
    elif name == "download":
        L((8, 2), (8, 10.5))
        L((4.5, 7.5), (8, 11), (11.5, 7.5))
        L((3, 14), (13, 14))
    else:
        _orig_extra(cr, name, L, pi)


# ---------------------------------------------------------------- catalog model
class Item:
    def __init__(self, kind, key, name, desc, cat, pkgs=None, icons=None, shots=None):
        self.kind = kind          # "pi" or "apt"
        self.key = key
        self.name = name
        self.desc = desc
        self.cat = cat
        self.pkgs = pkgs or []
        self.icons = icons or []
        self.shots = shots or []
        self.pkg = None           # the package name that is available on this Pi
        self.available = None
        self.installed = False
        self.version = ""
        self.size = ""
        self.update = False

    @property
    def publisher(self):
        return "wvfouram (GitHub)" if self.kind == "pi" else "Raspberry Pi OS / Debian"


CATALOG_URL = f"https://raw.githubusercontent.com/{GH}/pi-store/main/catalog.json"
CATALOG_CACHE = os.path.join(CACHE, "catalog.json")


def load_catalog():
    """The app list lives in catalog.json on GitHub, so new apps show up without updating the store.
    Uses the last downloaded copy, or the list built into the store if it has never been online."""
    try:
        with open(CATALOG_CACHE) as f:
            cat = json.load(f)
        if cat.get("pi_apps"):
            return cat
    except (OSError, ValueError):
        pass
    return {"pi_apps": [{"repo": r, "name": n, "desc": d, "category": c, "screenshots": s} for r, n, d, c, s in PI_APPS],
            "apps": [{"key": k, "name": n, "packages": p, "category": c, "icons": i, "desc": d} for k, n, p, c, i, d in APT_APPS]}


def fetch_catalog():
    """Download the newest catalog.json. Returns it, or None when offline or unchanged."""
    try:
        req = urllib.request.Request(CATALOG_URL + f"?t={int(time.time() // 300)}", headers={"Cache-Control": "no-cache"})
        data = urllib.request.urlopen(req, timeout=15).read()
        cat = json.loads(data.decode("utf-8"))
        if not isinstance(cat.get("pi_apps"), list):
            return None
        old = None
        try:
            with open(CATALOG_CACHE, "rb") as f:
                old = f.read()
        except OSError:
            pass
        os.makedirs(CACHE, exist_ok=True)
        with open(CATALOG_CACHE, "wb") as f:
            f.write(data)
        return cat if data != old else None
    except Exception:
        return None


def build_catalog(cat=None):
    cat = cat or load_catalog()
    items = []
    for a in cat.get("pi_apps", []):
        if re.fullmatch(r"[A-Za-z0-9._-]+", a.get("repo", "")):
            items.append(Item("pi", a["repo"], a.get("name", a["repo"]), a.get("desc", ""), a.get("category", "Desktop"),
                              icons=[a["repo"]], shots=[s for s in a.get("screenshots", []) if re.fullmatch(r"[A-Za-z0-9._-]+", s)]))
    for a in cat.get("apps", []):
        pk = [p for p in a.get("packages", []) if re.fullmatch(r"[a-z0-9][a-z0-9.+-]+", p)]
        if a.get("key") and pk:
            items.append(Item("apt", a["key"], a.get("name", a["key"]), a.get("desc", ""), a.get("category", "System"),
                              pkgs=pk, icons=a.get("icons", [])))
    return items


def apt_policy(pkgs):
    """{pkg: (installed_version or '', candidate or '')} for many packages in one call."""
    out = sh(["apt-cache", "policy"] + pkgs, timeout=60)
    res, cur = {}, None
    for line in out.splitlines():
        if line and not line.startswith(" ") and line.endswith(":"):
            cur = line[:-1]
            res[cur] = ["", ""]
        elif cur and line.strip().startswith("Installed:"):
            v = line.split(":", 1)[1].strip()
            res[cur][0] = "" if v == "(none)" else v
        elif cur and line.strip().startswith("Candidate:"):
            v = line.split(":", 1)[1].strip()
            res[cur][1] = "" if v == "(none)" else v
    return res


def sh(cmd, timeout=20):
    try:
        return subprocess.run(cmd, capture_output=True, text=True, timeout=timeout).stdout
    except (OSError, subprocess.SubprocessError):
        return ""


def refresh_status(items):
    """Fill in available / installed / update for every item (slow parts run in a thread)."""
    pkgs = sorted({p for it in items for p in it.pkgs})
    pol = apt_policy(pkgs) if shutil.which("apt-cache") else {}
    upgradable = set()
    for line in sh(["apt", "list", "--upgradable"], timeout=60).splitlines():
        m = re.match(r"([^/]+)/", line)
        if m:
            upgradable.add(m.group(1))
    for it in items:
        if it.kind == "apt":
            it.pkg, it.available, it.installed, it.version = None, False, False, ""
            for p in it.pkgs:
                inst, cand = pol.get(p, ["", ""])
                if inst:
                    it.pkg, it.installed, it.available, it.version = p, True, True, inst
                    break
                if cand and it.pkg is None:
                    it.pkg, it.available, it.version = p, True, cand
            it.update = bool(it.installed and it.pkg in upgradable)
        else:
            it.available = True
            it.installed = os.path.exists(f"/usr/share/applications/{it.key}.desktop")
            repo = os.path.join(HOME, it.key)
            it.version = ""
            it.update = False
            if os.path.isdir(os.path.join(repo, ".git")):
                head = sh(["git", "-C", repo, "rev-parse", "--short", "HEAD"]).strip()
                it.version = head
                local = sh(["git", "-C", repo, "rev-parse", "HEAD"]).strip()
                remote = sh(["git", "-C", repo, "ls-remote", "origin", "HEAD"], timeout=15).split()
                if it.installed and remote and local and remote[0] != local:
                    it.update = True


def find_desktop(it):
    """Desktop entry for an installed item, for its icon and for Open."""
    if it.kind == "pi":
        try:
            return Gio.DesktopAppInfo.new(f"{it.key}.desktop")
        except TypeError:
            return None
    if not it.pkg:
        return None
    for line in sh(["dpkg", "-L", it.pkg]).splitlines():
        if line.startswith("/usr/share/applications/") and line.endswith(".desktop"):
            try:
                a = Gio.DesktopAppInfo.new_from_filename(line)
            except TypeError:
                a = None
            if a and not a.get_nodisplay():
                return a
    return None


# ---------------------------------------------------------------- icons
ICON_CACHE = os.path.join(CACHE, "icons")


def letter_tile(name, size):
    surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, size, size)
    cr = cairo.Context(surf)
    h = int(hashlib.md5(name.encode()).hexdigest()[:6], 16)
    hue = (h % 360) / 360.0
    import colorsys
    r, g, b = colorsys.hsv_to_rgb(hue, 0.55, 0.85)
    r2, g2, b2 = colorsys.hsv_to_rgb((hue + 0.08) % 1, 0.7, 0.6)
    gr = cairo.LinearGradient(0, 0, size, size)
    gr.add_color_stop_rgb(0, r, g, b)
    gr.add_color_stop_rgb(1, r2, g2, b2)
    _rr(cr, size * 0.06, size * 0.06, size * 0.88, size * 0.88, size * 0.2)
    cr.set_source(gr)
    cr.fill()
    cr.set_source_rgb(1, 1, 1)
    cr.select_font_face("Sans", cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD)
    cr.set_font_size(size * 0.46)
    t = name[:1].upper()
    e = cr.text_extents(t)
    cr.move_to(size / 2 - e.width / 2 - e.x_bearing, size / 2 - e.height / 2 - e.y_bearing)
    cr.show_text(t)
    return Gdk.pixbuf_get_from_surface(surf, 0, 0, size, size)


class AppIcon(Gtk.Image):
    def __init__(self, it, size):
        super().__init__()
        self.set_size_request(size, size)
        theme = Gtk.IconTheme.get_default()
        for n in it.icons:
            if theme.has_icon(n):
                self.set_from_icon_name(n, Gtk.IconSize.DIALOG)
                self.set_pixel_size(size)
                return
        if it.kind == "pi":
            path = os.path.join(ICON_CACHE, f"{it.key}.svg")
            if os.path.exists(path):
                self._from_file(path, size)
                return
            self.set_from_pixbuf(letter_tile(it.name, size))
            url = f"https://raw.githubusercontent.com/{GH}/{it.key}/main/{it.key}.svg"
            threading.Thread(target=self._fetch, args=(url, path, size), daemon=True).start()
            return
        self.set_from_pixbuf(letter_tile(it.name, size))

    def _from_file(self, path, size):
        try:
            self.set_from_pixbuf(GdkPixbuf.Pixbuf.new_from_file_at_size(path, size, size))
        except GLib.Error:
            pass

    def _fetch(self, url, path, size):
        try:
            data = urllib.request.urlopen(url, timeout=10).read()
            if b"<svg" not in data[:400]:
                return
            os.makedirs(ICON_CACHE, exist_ok=True)
            with open(path, "wb") as f:
                f.write(data)
            GLib.idle_add(lambda: (self._from_file(path, size), False)[1])
        except Exception:
            pass


# ---------------------------------------------------------------- installing
def sudo_ok():
    return subprocess.run(["sudo", "-n", "true"], capture_output=True).returncode == 0


class Job:
    """One install / uninstall / update, streaming its output."""

    def __init__(self, store, it, action):
        self.store, self.it, self.action = store, it, action
        self.lines = []
        self.frac = None
        self.done = False
        self.ok = None
        self.listeners = []

    def emit(self):
        for f in list(self.listeners):
            f(self)

    def line(self, t):
        m = re.match(r"(pmstatus|dlstatus):[^:]*:([\d.]+):(.*)", t)
        self.lines.append(m.group(3) if m else t)
        if m:
            pct = float(m.group(2))
            self.frac = (pct / 200 if m.group(1) == "dlstatus" else 0.5 + pct / 200)
        self.emit()
        return False

    def finish(self, ok):
        self.done, self.ok = True, ok
        self.emit()
        self.store.job_finished(self)
        return False

    def start(self, password=None):
        it = self.it
        if it.kind == "apt":
            args = {"install": ["install", it.pkg], "remove": ["remove", it.pkg], "update": ["install", it.pkg]}[self.action]
            cmd = ["sudo", "-n", HELPER] + args
            env = None
        else:
            repo = GLib.shell_quote(os.path.join(HOME, it.key))
            url = f"https://github.com/{GH}/{it.key}.git"
            if self.action == "remove":
                script = f"if [ -f {repo}/uninstall.sh ]; then bash {repo}/uninstall.sh; else echo 'uninstall.sh not found'; exit 1; fi"
            else:
                script = (f"rm -rf {repo} && git clone --depth 1 {url} {repo} && cd {repo} && bash install.sh")
            cmd = ["bash", "-c", "set -o pipefail; " + script + " </dev/null"]
            env = self._sudo_env(password)
        self.store.running = self

        def work():
            try:
                p = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, bufsize=1,
                                     env=env, cwd=HOME)
                for ln in p.stdout:
                    GLib.idle_add(self.line, ln.rstrip("\n"))
                rc = p.wait()
            except OSError as e:
                GLib.idle_add(self.line, str(e))
                rc = 1
            GLib.idle_add(self.finish, rc == 0)
        threading.Thread(target=work, daemon=True).start()

    def _sudo_env(self, password):
        """The pi-* installers call sudo themselves. A small sudo wrapper feeds it the password you typed."""
        env = dict(os.environ)
        d = tempfile.mkdtemp(prefix="pi-store-")
        ask = os.path.join(d, "askpass")
        with open(ask, "w") as f:
            f.write('#!/bin/sh\nprintf "%s\\n" "$PI_STORE_PW"\n')
        os.chmod(ask, 0o700)
        shim = os.path.join(d, "sudo")
        with open(shim, "w") as f:
            f.write('#!/bin/sh\nif /usr/bin/sudo -n true 2>/dev/null; then exec /usr/bin/sudo "$@"; fi\n'
                    'exec /usr/bin/sudo -A "$@"\n')
        os.chmod(shim, 0o700)
        env["PATH"] = d + ":" + env.get("PATH", "/usr/bin:/bin")
        env["SUDO_ASKPASS"] = ask
        env["PI_STORE_PW"] = password or ""
        env["DEBIAN_FRONTEND"] = "noninteractive"
        GLib.timeout_add_seconds(3600, lambda: (shutil.rmtree(d, ignore_errors=True), False)[1])
        return env


# ---------------------------------------------------------------- window
class StoreWindow(Gtk.ApplicationWindow):
    def __init__(self, app):
        super().__init__(application=app)
        self.app = app
        self.st = app.settings
        self.items = build_catalog()
        self.by_key = {it.key: it for it in self.items}
        self.jobs = {}
        self.queue = []
        self.running = None
        self.password = None
        self.loaded = False
        self.history = []
        self.cur = None
        self.set_title("App Store")
        self.set_icon_name("pi-store")
        add_cls(self, "fx")
        self.set_default_size(self.st["width"], self.st["height"])
        self.connect("delete-event", self._close)
        self.connect("configure-event", lambda *a: (self.st.update(width=self.get_size()[0], height=self.get_size()[1]) if not self.is_maximized() else None, False)[1])
        tb = WinTitlebar(self)
        self.back = Gtk.Button()
        add_cls(self.back, "nb")
        self.back.add(Icon("back", 14))
        self.back.connect("clicked", lambda w: self.go_back())
        tb.pack_start(self.back)
        t, _ = app_title("App Store", draw_logo)
        tb.pack_start(t)
        self.search = Gtk.SearchEntry()
        add_cls(self.search, "ssearch")
        self.search.set_placeholder_text("Search apps")
        self.search.set_width_chars(40)
        self.search.connect("activate", lambda e: self.show("search", e.get_text().strip()) if e.get_text().strip() else None)
        tb.set_custom_title(self.search)
        tb.show_all()
        self.back.set_sensitive(False)
        root = Gtk.Box()
        rail = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=4)
        add_cls(rail, "rail")
        self.railbtns = {}
        for key, name, icon in (("home", "Home", "home"), ("piapps", "Pi apps", "windowsy"), ("apps", "Apps", "apps"),
                                ("library", "Library", "library")):
            b = self._railbtn(key, name, icon)
            (rail.pack_end if key == "library" else rail.pack_start)(b, False, False, 0)
        root.pack_start(rail, False, False, 0)
        page = Gtk.Box(orientation=Gtk.Orientation.VERTICAL)
        add_cls(page, "page")
        self.sw = Gtk.ScrolledWindow()
        self.sw.set_policy(Gtk.PolicyType.NEVER, Gtk.PolicyType.AUTOMATIC)
        page.pack_start(self.sw, True, True, 0)
        root.pack_start(page, True, True, 0)
        self.add(root)
        root.show_all()
        self.show("home", remember=False)
        self.reload_status()
        threading.Thread(target=self._update_catalog, daemon=True).start()

    def _update_catalog(self):
        cat = fetch_catalog()
        if cat is None:
            return

        def apply():
            known = {it.key: it for it in self.items}
            self.items = build_catalog(cat)
            # keep the state of apps that are installing right now
            for it in self.items:
                if it.key in self.jobs:
                    self.jobs[it.key].it = it
                old = known.get(it.key)
                if old and old.pkg is not None:
                    it.pkg, it.available, it.installed, it.version, it.update = old.pkg, old.available, old.installed, old.version, old.update
            self.by_key = {it.key: it for it in self.items}
            self.reload_status()
            return False
        GLib.idle_add(apply)

    def _railbtn(self, key, name, icon):
        b = Gtk.Button()
        add_cls(b, "railbtn")
        v = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=4)
        ic = Icon(icon, 20)
        ic.set_halign(Gtk.Align.CENTER)
        v.pack_start(ic, False, False, 0)
        v.pack_start(label(name, xalign=0.5), False, False, 0)
        b.add(v)
        b.connect("clicked", lambda w: self.show(key))
        self.railbtns[key] = b
        return b

    def _close(self, *a):
        self.st.save()
        if self.running or self.queue:
            confirm(self, "Installs are still running", "Close the App Store anyway? The current install keeps going in the background.",
                    "Close", lambda ok: ok and (self.hide(), self.app.quit_when_idle()))
            return True
        return False

    def reload_status(self):
        def work():
            refresh_status(self.items)
            GLib.idle_add(self._status_loaded)
        threading.Thread(target=work, daemon=True).start()

    def _status_loaded(self):
        self.loaded = True
        self.refresh_page()
        return False

    # ---- navigation
    def show(self, key, arg=None, remember=True):
        if remember and self.cur is not None:
            self.history.append(self.cur)
        self.cur = (key, arg)
        self.back.set_sensitive(bool(self.history))
        for k, b in self.railbtns.items():
            (b.get_style_context().add_class if k == key else b.get_style_context().remove_class)("sel")
        builder = {"home": self.page_home, "piapps": self.page_piapps, "apps": self.page_apps, "library": self.page_library,
                   "detail": self.page_detail, "search": self.page_search}[key]
        w = builder(arg)
        old = self.sw.get_child()
        if old is not None:
            self.sw.remove(old)
            old.destroy()
        self.sw.add(w)
        self.sw.show_all()
        self.sw.get_vadjustment().set_value(0)

    def go_back(self):
        if self.history:
            k, a = self.history.pop()
            self.cur = None
            self.show(k, a, remember=False)
            self.back.set_sensitive(bool(self.history))

    def refresh_page(self):
        if self.cur:
            adj = self.sw.get_vadjustment().get_value()
            k, a = self.cur
            self.cur = None
            hist = list(self.history)
            self.show(k, a, remember=False)
            self.history = hist
            self.back.set_sensitive(bool(self.history))
            GLib.idle_add(lambda: (self.sw.get_vadjustment().set_value(adj), False)[1])

    # ---- building blocks
    def _vbox(self):
        v = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=14)
        v.set_margin_start(32)
        v.set_margin_end(32)
        v.set_margin_top(22)
        v.set_margin_bottom(32)
        return v

    def _state_text(self, it):
        if it.key in self.jobs and not self.jobs[it.key].done:
            j = self.jobs[it.key]
            return ("Waiting..." if j in self.queue else {"install": "Installing...", "remove": "Uninstalling...", "update": "Updating..."}[j.action]), "tag-upd"
        if not self.loaded:
            return "", None
        if it.update:
            return "Update available", "tag-upd"
        if it.installed:
            return "Installed", "tag-ok"
        if not it.available:
            return "Not available for this Pi", "card-cat"
        return "", None

    def card(self, it, wide=False):
        b = Gtk.Button()
        add_cls(b, "card")
        b.set_size_request(250 if wide else 190, -1)
        v = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=6)
        top = Gtk.Box(spacing=12)
        top.pack_start(AppIcon(it, 48), False, False, 0)
        tv = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=2)
        tv.set_valign(Gtk.Align.CENTER)
        tv.pack_start(label(it.name, "card-name", ellipsize=True), False, False, 0)
        tv.pack_start(label(it.cat, "card-cat"), False, False, 0)
        top.pack_start(tv, True, True, 0)
        v.pack_start(top, False, False, 0)
        d = label(it.desc, "card-desc", wrap=True)
        d.set_lines(3)
        d.set_ellipsize(Pango.EllipsizeMode.END)
        d.set_max_width_chars(30)
        d.set_valign(Gtk.Align.START)
        v.pack_start(d, True, True, 0)
        txt, cls = self._state_text(it)
        v.pack_end(label(txt or " ", cls or "card-cat"), False, False, 0)
        b.add(v)
        b.connect("clicked", lambda w: self.show("detail", it.key))
        return b

    def grid(self, items, wide=False):
        f = Gtk.FlowBox()
        f.set_selection_mode(Gtk.SelectionMode.NONE)
        f.set_homogeneous(True)
        f.set_max_children_per_line(6)
        f.set_min_children_per_line(2)
        f.set_column_spacing(12)
        f.set_row_spacing(12)
        f.set_valign(Gtk.Align.START)
        for it in items:
            f.add(self.card(it, wide))
        return f

    # ---- pages
    def page_home(self, arg):
        v = self._vbox()
        hero = Gtk.Box(spacing=24)
        add_cls(hero, "hero")
        hero.set_size_request(-1, 220)
        hero.connect("draw", self._draw_hero)
        hero.set_app_paintable(True)
        hv = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=8)
        hv.set_valign(Gtk.Align.CENTER)
        hv.set_margin_start(32)
        hv.pack_start(label("Make your Pi feel like Windows", "hero-title"), False, False, 0)
        pis = [i for i in self.items if i.kind == "pi"]
        n_in = sum(1 for i in pis if i.installed)
        hv.pack_start(label(f"{len(pis)} Windows 11 style apps, made for the Raspberry Pi 5." +
                            (f"  You have {n_in} of them." if self.loaded and n_in else ""), "hero-sub"), False, False, 0)
        hb = Gtk.Box(spacing=10)
        missing = [i for i in pis if not i.installed]
        if self.loaded and missing:
            b = Gtk.Button(label=f"Get the rest ({len(missing)})" if n_in else "Get them all")
            add_cls(b, "primary")
            b.connect("clicked", lambda w: self.install_many(missing))
            hb.pack_start(b, False, False, 0)
        sb = Gtk.Button(label="See the apps")
        add_cls(sb, "secondary")
        sb.connect("clicked", lambda w: self.show("piapps"))
        hb.pack_start(sb, False, False, 0)
        hv.pack_start(hb, False, False, 8)
        hero.pack_start(hv, True, True, 0)
        v.pack_start(hero, False, False, 0)
        for title, items in (("Windows-style apps for your Pi", pis[:8]),
                             ("Essentials", [self.by_key[k] for k in ("chromium", "firefox", "vlc", "libreoffice", "gimp", "thonny") if k in self.by_key]),
                             ("For makers", [i for i in self.items if i.cat == "Maker"] + [self.by_key[k] for k in ("arduino",) if k in self.by_key]),
                             ("Games", [i for i in self.items if i.cat == "Games"])):
            row = Gtk.Box()
            row.pack_start(label(title, "sec-title"), False, False, 0)
            v.pack_start(row, False, False, 0)
            v.pack_start(self.grid(items), False, False, 0)
        if not self.loaded:
            v.pack_start(label("Checking what's installed...", "card-cat"), False, False, 0)
        return v

    def _draw_hero(self, w, cr):
        a = w.get_allocation()
        g = cairo.LinearGradient(0, 0, a.width, a.height)
        g.add_color_stop_rgb(0, 0.04, 0.22, 0.45)
        g.add_color_stop_rgb(0.6, 0.12, 0.35, 0.65)
        g.add_color_stop_rgb(1, 0.35, 0.25, 0.6)
        _rr(cr, 0, 0, a.width, a.height, 10)
        cr.set_source(g)
        cr.fill()
        # soft tiles on the right
        cr.save()
        cr.translate(a.width - 260, a.height / 2 - 80)
        cr.rotate(-0.12)
        for i, (x, y) in enumerate(((0, 0), (90, 0), (0, 90), (90, 90))):
            _rr(cr, x, y, 76, 76, 18)
            cr.set_source_rgba(1, 1, 1, 0.12 + 0.05 * i)
            cr.fill()
        cr.restore()
        return False

    def page_piapps(self, arg):
        v = self._vbox()
        v.pack_start(label("Windows-style Pi apps", "page-title"), False, False, 0)
        v.pack_start(label("Free and open source (MIT). Each one installs from its own GitHub repo and can be uninstalled any time.", "card-desc"), False, False, 0)
        v.pack_start(self.grid([i for i in self.items if i.kind == "pi"], wide=True), False, False, 0)
        return v

    def page_apps(self, arg):
        v = self._vbox()
        v.pack_start(label("Apps", "page-title"), False, False, 0)
        chips = Gtk.Box(spacing=8)
        extra = sorted({i.cat for i in self.items if i.kind == "apt" and i.cat not in CATEGORIES and i.cat != "Package"})
        cats = ["All"] + [c for c in CATEGORIES if c != "Desktop"] + extra
        sel = arg or "All"
        for c in cats:
            b = Gtk.Button(label=c)
            add_cls(b, "chip")
            if c == sel:
                add_cls(b, "sel")
            b.connect("clicked", lambda w, c=c: self.show("apps", c, remember=False))
            chips.pack_start(b, False, False, 0)
        v.pack_start(chips, False, False, 0)
        items = [i for i in self.items if i.kind == "apt" and (sel == "All" or i.cat == sel)]
        if self.loaded:
            items.sort(key=lambda i: (not i.available, i.name.lower()))
        v.pack_start(self.grid(items), False, False, 0)
        return v

    def page_library(self, arg):
        v = self._vbox()
        top = Gtk.Box()
        top.pack_start(label("Library", "page-title"), False, False, 0)
        if self.loaded:
            ups = [i for i in self.items if i.update]
            if ups:
                b = Gtk.Button(label=f"Update all ({len(ups)})")
                add_cls(b, "primary")
                b.connect("clicked", lambda w: [self.start_job(i, "update") for i in ups])
                top.pack_end(b, False, False, 0)
            cb = Gtk.Button(label="Check for updates")
            add_cls(cb, "secondary")
            cb.connect("clicked", lambda w: self.check_updates())
            top.pack_end(cb, False, False, 8)
        v.pack_start(top, False, False, 0)
        active = [j for j in self.jobs.values() if not j.done or j.ok is False]
        if active:
            v.pack_start(label("Downloads and installs", "sec-title"), False, False, 0)
            for j in active:
                v.pack_start(self._job_row(j), False, False, 0)
        if not self.loaded:
            v.pack_start(label("Checking what's installed...", "card-cat"), False, False, 0)
            return v
        inst = [i for i in self.items if i.installed]
        v.pack_start(label(f"Installed from the store's list ({len(inst)})", "sec-title"), False, False, 0)
        if inst:
            v.pack_start(self.grid(inst), False, False, 0)
        else:
            v.pack_start(label("Nothing yet. Apps you install show up here.", "card-desc"), False, False, 0)
        return v

    def _job_row(self, j):
        box = Gtk.Box(spacing=14)
        add_cls(box, "info-card")
        box.pack_start(AppIcon(j.it, 40), False, False, 0)
        vv = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=6)
        vv.pack_start(label(j.it.name, "card-name"), False, False, 0)
        st = label("", "card-cat")
        pb = Gtk.ProgressBar()
        vv.pack_start(pb, False, False, 0)
        vv.pack_start(st, False, False, 0)
        box.pack_start(vv, True, True, 0)

        def upd(job):
            if job.done:
                st.set_text("Done" if job.ok else "Failed. Open the app's page to see what went wrong.")
                pb.set_fraction(1 if job.ok else 0)
            else:
                st.set_text("Waiting..." if job in self.queue else (job.lines[-1][:110] if job.lines else "Starting..."))
                if job.frac is not None:
                    pb.set_fraction(job.frac)
                else:
                    pb.pulse()
        upd(j)
        j.listeners.append(upd)
        box.connect("destroy", lambda w: j.listeners.remove(upd) if upd in j.listeners else None)
        return box

    def page_search(self, q):
        v = self._vbox()
        v.pack_start(label(f'Results for "{q}"', "page-title"), False, False, 0)
        ql = q.lower()
        hits = [i for i in self.items if ql in i.name.lower() or ql in i.desc.lower() or ql in i.cat.lower()
                or any(ql in p for p in i.pkgs)]
        if hits:
            v.pack_start(self.grid(hits), False, False, 0)
        else:
            v.pack_start(label("Nothing in the store's list.", "card-desc"), False, False, 0)
        v.pack_start(label("More from Raspberry Pi OS packages", "sec-title"), False, False, 8)
        more = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=6)
        more.pack_start(label("Searching...", "card-cat"), False, False, 0)
        v.pack_start(more, False, False, 0)

        def work():
            out = sh(["apt-cache", "search", "--names-only", q], timeout=30)
            res = []
            for line in out.splitlines()[:40]:
                if " - " in line:
                    n, d = line.split(" - ", 1)
                    if n not in self.by_key and not any(n in i.pkgs for i in self.items):
                        res.append((n.strip(), d.strip()))
            GLib.idle_add(show, res)

        def show(res):
            for c in more.get_children():
                more.remove(c)
            if not res:
                more.pack_start(label("No packages found.", "card-cat"), False, False, 0)
            for n, d in res[:25]:
                it = self.by_key.get("pkg:" + n) or Item("apt", "pkg:" + n, n, d[:1].upper() + d[1:] + ".", "Package", pkgs=[n], icons=[n])
                self.by_key[it.key] = it
                if it not in self.items:
                    self.items.append(it)
                    it.hidden = True
                b = Gtk.Button()
                add_cls(b, "card")
                h = Gtk.Box(spacing=12)
                h.pack_start(AppIcon(it, 32), False, False, 0)
                hv = Gtk.Box(orientation=Gtk.Orientation.VERTICAL)
                hv.pack_start(label(n, "card-name"), False, False, 0)
                hv.pack_start(label(d, "card-desc", ellipsize=True), False, False, 0)
                h.pack_start(hv, True, True, 0)
                b.add(h)
                b.connect("clicked", lambda w, it=it: (self._status_one(it), self.show("detail", it.key)))
                more.pack_start(b, False, False, 0)
            more.show_all()
            return False
        threading.Thread(target=work, daemon=True).start()
        return v

    def _status_one(self, it):
        pol = apt_policy(it.pkgs)
        inst, cand = pol.get(it.pkgs[0], ["", ""])
        it.pkg = it.pkgs[0]
        it.installed, it.available, it.version = bool(inst), bool(inst or cand), inst or cand

    # ---- detail page
    def page_detail(self, key):
        it = self.by_key[key]
        v = self._vbox()
        head = Gtk.Box(spacing=24)
        add_cls(head, "info-card")
        head.pack_start(AppIcon(it, 112), False, False, 0)
        hv = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=4)
        hv.set_valign(Gtk.Align.CENTER)
        hv.pack_start(label(it.name, "d-name"), False, False, 0)
        hv.pack_start(label(it.publisher, "d-pub"), False, False, 0)
        hv.pack_start(label(it.cat, "card-cat"), False, False, 0)
        btns = Gtk.Box(spacing=10)
        btns.set_margin_top(12)
        hv.pack_start(btns, False, False, 0)
        self.prog = Gtk.ProgressBar()
        self.prog.set_no_show_all(True)
        self.prog.set_size_request(320, -1)
        hv.pack_start(self.prog, False, False, 4)
        self.prog_lb = label("", "card-cat", ellipsize=True)
        self.prog_lb.set_max_width_chars(70)
        hv.pack_start(self.prog_lb, False, False, 0)
        head.pack_start(hv, True, True, 0)
        v.pack_start(head, False, False, 0)
        job = self.jobs.get(key)
        busy = job is not None and not job.done
        if not self.loaded and it.kind == "apt" and not it.pkg:
            btns.pack_start(label("Checking...", "card-cat"), False, False, 0)
        elif busy:
            b = Gtk.Button(label="Working...")
            add_cls(b, "secondary")
            b.set_sensitive(False)
            btns.pack_start(b, False, False, 0)
        elif it.installed:
            app = find_desktop(it)
            if app:
                ob = Gtk.Button(label="Open")
                add_cls(ob, "primary")
                ob.connect("clicked", lambda w: self._launch(app))
                btns.pack_start(ob, False, False, 0)
            if it.update:
                ub = Gtk.Button(label="Update")
                add_cls(ub, "primary" if not app else "secondary")
                ub.connect("clicked", lambda w: self.start_job(it, "update"))
                btns.pack_start(ub, False, False, 0)
            elif it.kind == "pi":
                rb = Gtk.Button(label="Reinstall")
                add_cls(rb, "secondary")
                rb.set_tooltip_text("Download the newest version and install it again")
                rb.connect("clicked", lambda w: self.start_job(it, "update"))
                btns.pack_start(rb, False, False, 0)
            xb = Gtk.Button(label="Uninstall")
            add_cls(xb, "secondary")
            xb.connect("clicked", lambda w: confirm(self, f"Uninstall {it.name}?", "You can install it again later from the App Store.",
                                                     "Uninstall", lambda ok: ok and self.start_job(it, "remove")))
            btns.pack_start(xb, False, False, 0)
        elif it.available is False:
            btns.pack_start(label("This app isn't available for this version of Raspberry Pi OS.", "card-desc"), False, False, 0)
        else:
            gb = Gtk.Button(label="Install" if it.kind == "pi" else "Get")
            add_cls(gb, "primary")
            gb.set_size_request(140, -1)
            gb.connect("clicked", lambda w: self.start_job(it, "install"))
            btns.pack_start(gb, False, False, 0)
        if job is not None:
            self._watch_job(job)
        # screenshots
        if it.shots:
            v.pack_start(label("Screenshots", "sec-title"), False, False, 0)
            ssw = Gtk.ScrolledWindow()
            ssw.set_policy(Gtk.PolicyType.AUTOMATIC, Gtk.PolicyType.NEVER)
            sbox = Gtk.Box(spacing=12)
            sbox.set_margin_bottom(8)
            for s in it.shots:
                img = Gtk.Image()
                img.set_size_request(420, 270)
                sbox.pack_start(img, False, False, 0)
                self._load_shot(img, it.key, s)
            ssw.add(sbox)
            ssw.set_size_request(-1, 290)
            v.pack_start(ssw, False, False, 0)
        v.pack_start(label("Description", "sec-title"), False, False, 0)
        v.pack_start(label(it.desc, "d-desc", wrap=True), False, False, 0)
        info = Gtk.Grid()
        info.set_column_spacing(24)
        info.set_row_spacing(6)
        add_cls(info, "info-card")
        rows = [("Publisher", it.publisher), ("Category", it.cat)]
        if it.kind == "apt":
            rows += [("Package", it.pkg or ", ".join(it.pkgs)), ("Version", it.version or "--")]
            detail_lb = label("--", "d-val")
            rows.append(("Download size", detail_lb))
            if it.pkg:
                threading.Thread(target=self._pkg_size, args=(it.pkg, detail_lb), daemon=True).start()
        else:
            rows += [("Source code", f"github.com/{GH}/{it.key}"), ("License", "MIT"),
                     ("Installed version", it.version or ("installed" if it.installed else "--"))]
        for r, (k, val) in enumerate(rows):
            info.attach(label(k, "d-key"), 0, r, 1, 1)
            info.attach(val if isinstance(val, Gtk.Widget) else label(val, "d-val", wrap=True), 1, r, 1, 1)
        v.pack_start(label("Information", "sec-title"), False, False, 0)
        v.pack_start(info, False, False, 0)
        self.detail_log = Gtk.Expander(label="Install details")
        tv = Gtk.TextView()
        tv.set_editable(False)
        tv.set_monospace(True)
        add_cls(tv, "log")
        lsw = Gtk.ScrolledWindow()
        lsw.set_size_request(-1, 220)
        lsw.add(tv)
        self.detail_log.add(lsw)
        self.detail_tv = tv
        if job is not None:
            tv.get_buffer().set_text("\n".join(job.lines[-400:]))
            if job.ok is False:
                self.detail_log.set_expanded(True)
        v.pack_start(self.detail_log, False, False, 0)
        return v

    def _pkg_size(self, pkg, lb):
        out = sh(["apt-cache", "show", "--no-all-versions", pkg])
        m = re.search(r"^Size: (\d+)", out, re.M)
        n = re.search(r"^Installed-Size: (\d+)", out, re.M)
        txt = "--"
        if m:
            txt = f"{int(m.group(1)) / 1e6:.1f} MB"
            if n:
                txt += f" (about {int(n.group(1)) / 1e3:.0f} MB on disk, plus anything it needs)"
        GLib.idle_add(lb.set_text, txt)

    def _load_shot(self, img, repo, name):
        path = os.path.join(CACHE, "shots", f"{repo}-{name}.png")

        def put():
            try:
                pb = GdkPixbuf.Pixbuf.new_from_file_at_scale(path, 420, 270, True)
                img.set_from_pixbuf(pb)
            except GLib.Error:
                pass
            return False
        if os.path.exists(path):
            put()
            return

        def work():
            try:
                data = urllib.request.urlopen(f"https://raw.githubusercontent.com/{GH}/{repo}/main/screenshots/{name}.png", timeout=15).read()
                if data[:4] != b"\x89PNG":
                    return
                os.makedirs(os.path.dirname(path), exist_ok=True)
                with open(path, "wb") as f:
                    f.write(data)
                GLib.idle_add(put)
            except Exception:
                pass
        threading.Thread(target=work, daemon=True).start()

    def _launch(self, app):
        try:
            app.launch([], Gdk.Display.get_default().get_app_launch_context())
        except GLib.Error as e:
            info_dialog(self, "Couldn't open it", str(e))

    def _watch_job(self, job):
        prog, lb = self.prog, self.prog_lb

        def upd(j):
            if not prog.get_parent():
                return
            if j.done:
                prog.hide()
                lb.set_text("" if j.ok else "That didn't work. See Install details below.")
                return
            prog.show()
            if j.frac is not None:
                prog.set_fraction(j.frac)
            else:
                prog.pulse()
            lb.set_text("Waiting for the other installs to finish..." if j in self.queue else (j.lines[-1] if j.lines else "Starting..."))
            try:
                buf = self.detail_tv.get_buffer()
                buf.insert(buf.get_end_iter(), (j.lines[-1] + "\n") if j.lines else "")
            except Exception:
                pass
        job.listeners.append(upd)
        prog.connect("destroy", lambda w: job.listeners.remove(upd) if upd in job.listeners else None)
        upd(job)

    # ---- jobs
    def install_many(self, items):
        for it in items:
            self.start_job(it, "install")

    def start_job(self, it, action):
        if it.kind == "apt" and not os.path.exists(HELPER):
            info_dialog(self, "The App Store helper is missing", "Run install.sh for pi-store again.")
            return
        if it.kind == "pi" and self.password is None and not sudo_ok():
            self.ask_password(lambda: self.start_job(it, action))
            return
        job = Job(self, it, action)
        self.jobs[it.key] = job
        self.queue.append(job)
        self._next()
        self.refresh_page()

    def _next(self):
        if self.running is None and self.queue:
            j = self.queue.pop(0)
            j.start(self.password)

    def job_finished(self, job):
        self.running = None
        it = job.it
        if job.ok:
            if job.action == "remove":
                it.installed = False
            else:
                it.installed = True
                it.update = False
            self.app.notify(f"{it.name} {'uninstalled' if job.action == 'remove' else 'is ready'}", "" if job.action == "remove" else "Open it from the menu or from the App Store.")
        else:
            self.app.notify(f"{it.name} couldn't be {'uninstalled' if job.action == 'remove' else 'installed'}", "Open its page in the App Store to see why.")
        self._next()

        def recheck():
            refresh_status([it])
            GLib.idle_add(self.refresh_page)
        threading.Thread(target=recheck, daemon=True).start()

    def ask_password(self, then):
        e = Gtk.Entry()
        add_cls(e, "field")
        e.set_visibility(False)
        e.set_activates_default(True)
        e.set_placeholder_text("Your password")
        box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=8)
        box.pack_start(label("The Pi apps install programs for all users, so they need your password (the one you use for sudo). "
                             "It is only kept until you close the App Store.", "card-desc", wrap=True), False, False, 0)
        box.pack_start(e, False, False, 0)
        dlg = WinDialog(self, "Enter your password", primary="OK", secondary="Cancel", width=420, extra=box)

        def done(ok):
            if not ok or not e.get_text():
                return
            pw = e.get_text()
            r = subprocess.run(["sudo", "-S", "-k", "-v"], input=pw + "\n", capture_output=True, text=True)
            if r.returncode != 0:
                info_dialog(self, "That password didn't work", "Try again.")
                return
            self.password = pw
            then()
        dlg.ask(done)
        e.grab_focus()

    def check_updates(self):
        if not os.path.exists(HELPER):
            self.reload_status()
            return
        self.loaded = False
        self.refresh_page()

        def work():
            sh(["sudo", "-n", HELPER, "refresh"], timeout=300)
            refresh_status(self.items)
            GLib.idle_add(self._status_loaded)
        threading.Thread(target=work, daemon=True).start()


class StoreApp(Gtk.Application):
    def __init__(self):
        super().__init__(application_id=APP_ID, flags=Gio.ApplicationFlags.HANDLES_COMMAND_LINE)
        self.win = None

    def do_startup(self):
        Gtk.Application.do_startup(self)
        self.settings = JsonSettings("pi-store", DEFAULTS)
        apply_css(CSS)

    def notify(self, title, body):
        try:
            n = Gio.Notification.new(title)
            if body:
                n.set_body(body)
            self.send_notification(None, n)
        except Exception:
            pass

    def quit_when_idle(self):
        self.hold()

        def check():
            if self.win and (self.win.running or self.win.queue):
                return True
            self.release()
            self.quit()
            return False
        GLib.timeout_add_seconds(2, check)

    def do_command_line(self, cmd):
        args = cmd.get_arguments()[1:]
        if self.win is None:
            self.win = StoreWindow(self)
            self.win.connect("destroy", lambda *a: setattr(self, "win", None))
        for a in args:
            if a in self.win.by_key:
                self.win.show("detail", a)
        self.win.present()
        return 0


def main():
    GLib.set_prgname("pi-store")
    GLib.set_application_name("App Store")
    app = StoreApp()
    signal.signal(signal.SIGINT, signal.SIG_DFL)
    return app.run(sys.argv)


if __name__ == "__main__":
    sys.exit(main())
