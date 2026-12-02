import json
import logging
from functools import lru_cache
from math import hypot, pi
from pathlib import Path

import gi

gi.require_version("Gtk", "3.0")
from gi.repository import Gdk, GdkPixbuf, Gtk, Pango

ASSETS = Path(__file__).resolve().parents[1] / "assets"
# Keep the cards still while the leader lines follow their components around the machine.
CALLOUTS = {"nozzle": (0.0, 0.30), "fan": (1.0, 0.09), "bed": (1.0, 0.77)}
MIN_TOUCH_PX = 44
PIN_TOUCH_RADIUS = 15
FRAMES_PER_STRIP = 6


@lru_cache(maxsize=None)
def load_anchors(format_id):
    with (ASSETS / format_id / "anchors.json").open() as source:
        return json.load(source)


# Bound decoded image memory independently of the number of viewing angles.
@lru_cache(maxsize=2)
def load_strip(format_id, row):
    return GdkPixbuf.Pixbuf.new_from_file(str(ASSETS / format_id / f"views-{row}.png"))


class PrinterModel(Gtk.Overlay):
    def __init__(self, screen, parts, open_control):
        super().__init__()
        self.get_style_context().add_class("job-model")
        self.config = screen._config
        self.printer_section = f"printer {screen.state.printer_name}"
        kinematics = (screen.printer.get_config_section("printer") or {}).get("kinematics")
        self.auto_format = {
            "delta": "delta",
            "cartesian": "bedslinger",
            "corexz": "bedslinger",
            "hybrid_corexz": "bedslinger",
        }.get(kinematics, "corexy")
        formats = {"corexy": _("CoreXY"), "bedslinger": _("Bed-slinger"), "delta": _("Delta")}
        self.selector = Gtk.ComboBoxText(valign=Gtk.Align.CENTER)
        self.selector.set_size_request(-1, MIN_TOUCH_PX)
        self.selector.get_style_context().add_class("model-selector")
        self.selector.get_accessible().set_name(_("Printer model"))
        self.selector.set_tooltip_text(_("Choose printer model"))
        self.selector.append("auto", f"{_('Auto')} · {formats[self.auto_format]}")
        for format_id, label in formats.items():
            self.selector.append(format_id, label)
        choice = self.config.get_config().get(
            self.printer_section, "printer_model", fallback="auto"
        )
        if not self.selector.set_active_id(choice):
            logging.warning(
                "Unknown printer_model %r in [%s]. Using Auto.", choice, self.printer_section
            )
            self.selector.set_active_id("auto")
        self.drag_start_frame = 0
        self.buttons = {}
        self.readings = {}
        self.canvas = Gtk.DrawingArea(hexpand=True, vexpand=True, can_focus=True)
        self.canvas.set_size_request(-1, int(screen.gtk.content_height * 0.39))
        self.canvas.get_accessible().set_name(_("Printer model. Drag or use arrow keys to rotate."))
        self.canvas.connect("draw", self.draw_model)
        self.canvas.connect("key-press-event", self.key_press)
        self.add(self.canvas)
        self.drag = Gtk.GestureDrag.new(self.canvas)
        self.drag.connect("drag-begin", self.drag_begin)
        self.drag.connect("drag-update", self.drag_update)
        self.drag.connect("drag-end", self.drag_end)
        self.drag.connect("drag-begin", screen.screensaver.reset_timeout)
        self.drag.connect("drag-begin", screen.lock_screen.reset_timeout)

        for part, name in parts.items():
            button = screen.gtk.Button()
            button.get_style_context().add_class("model-control")
            text = Gtk.Box(orientation=Gtk.Orientation.VERTICAL)
            label = Gtk.Label(label=name, xalign=0, ellipsize=Pango.EllipsizeMode.END)
            label.get_style_context().add_class("model-part")
            text.add(label)
            reading = Gtk.Label(xalign=0)
            reading.get_style_context().add_class("model-reading")
            text.add(reading)
            button.add(text)
            button.get_accessible().set_name(name)
            button.connect("clicked", open_control, part)
            self.buttons[part] = button
            self.readings[part] = reading
            self.add_overlay(button)
        self.show_selected_format()
        self.selector.connect("changed", self.select_format)
        hint = Gtk.Label(label=_("Drag to rotate"), halign=Gtk.Align.START, valign=Gtk.Align.END)
        hint.get_style_context().add_class("model-hint")
        self.add_overlay(hint)
        self.set_overlay_pass_through(hint, True)
        self.connect("get-child-position", self.position_control)

    def show_selected_format(self):
        choice = self.selector.get_active_id()
        self.format_id = self.auto_format if choice == "auto" else choice
        self.anchors = load_anchors(self.format_id)
        self.frame = 0
        self.canvas.queue_draw()

    def select_format(self, selector):
        self.show_selected_format()
        parser = self.config.get_config()
        if not parser.has_section(self.printer_section):
            parser.add_section(self.printer_section)
        self.config.set(self.printer_section, "printer_model", selector.get_active_id())
        self.config.save_user_config_options()

    def set_reading(self, part, text):
        if part in self.readings and self.readings[part].get_text() != text:
            self.readings[part].set_text(text)

    def card_rect(self, part):
        width, height = self.get_allocated_width(), self.get_allocated_height()
        button = self.buttons[part]
        inset = min(12, max(3, width // 40))
        w = min(width // 2 - inset, max(MIN_TOUCH_PX, button.get_preferred_width()[1]))
        h = min(height, max(MIN_TOUCH_PX, button.get_preferred_height()[1]))
        side, row = CALLOUTS[part]
        return (round(inset + side * (width - w - 2 * inset)), round(row * (height - h)), w, h)

    def position_control(self, overlay, child, allocation):
        for part, button in self.buttons.items():
            if child == button:
                allocation.x, allocation.y, allocation.width, allocation.height = self.card_rect(
                    part
                )
                return True
        return False

    def model_rect(self):
        width, height = self.get_allocated_width(), self.get_allocated_height()
        size = min(height * 0.98, width * 0.82)
        return (width - size) / 2, (height - size) / 2, size

    def pin_position(self, part):
        x, y, size = self.model_rect()
        u, v = self.anchors[self.frame][part]
        return x + u * size, y + v * size

    def draw_model(self, widget, ctx):
        x, y, size = self.model_rect()
        row, column = divmod(self.frame, FRAMES_PER_STRIP)
        strip = load_strip(self.format_id, row)
        edge = strip.get_height()
        frame = strip.new_subpixbuf(column * edge, 0, edge, edge)
        ctx.save()
        ctx.translate(x, y)
        ctx.scale(size / frame.get_width(), size / frame.get_height())
        Gdk.cairo_set_source_pixbuf(ctx, frame, 0, 0)
        ctx.rectangle(0, 0, frame.get_width(), frame.get_height())
        ctx.fill()
        ctx.restore()

        ink = widget.get_style_context().get_color(Gtk.StateFlags.NORMAL)
        for part in self.buttons:
            px, py = self.pin_position(part)
            bx, by, w, h = self.card_rect(part)
            edge = bx + w if CALLOUTS[part][0] == 0 else bx
            mid = by + h / 2
            ctx.set_line_width(1.4)
            ctx.set_source_rgba(ink.red, ink.green, ink.blue, 0.66)
            ctx.move_to(edge, mid)
            ctx.line_to((edge + px) / 2, mid)
            ctx.line_to(px, py)
            ctx.stroke()
            ctx.arc(px, py, 4.7, 0, 2 * pi)
            ctx.set_source_rgb(1, 1, 1)
            ctx.fill_preserve()
            ctx.set_source_rgb(0.10, 0.19, 0.18)
            ctx.stroke()
            ctx.arc(px, py, 2.0, 0, 2 * pi)
            ctx.fill()

    def rotate_to(self, frame):
        frame %= len(self.anchors)
        if frame != self.frame:
            self.frame = frame
            self.canvas.queue_draw()

    def key_press(self, widget, event):
        if event.keyval not in (Gdk.KEY_Left, Gdk.KEY_Right):
            return False
        self.rotate_to(self.frame + (1 if event.keyval == Gdk.KEY_Right else -1))
        return True

    def drag_begin(self, gesture, x, y):
        self.drag_start_frame = self.frame
        self.press_at = (x, y)
        self.was_dragged = False

    def drag_update(self, gesture, dx, dy):
        x, y = self.press_at
        if self.canvas.drag_check_threshold(int(x), int(y), int(x + dx), int(y + dy)):
            self.was_dragged = True
        if self.was_dragged:
            self.rotate_to(
                self.drag_start_frame
                + round(dx * len(self.anchors) / max(1, self.get_allocated_width()))
            )

    def drag_end(self, gesture, dx, dy):
        self.drag_update(gesture, dx, dy)
        if self.was_dragged:
            return
        x, y = self.press_at
        nearest = None
        distance = PIN_TOUCH_RADIUS
        for part in self.buttons:
            px, py = self.pin_position(part)
            delta = hypot(px - x, py - y)
            if delta <= distance:
                nearest, distance = part, delta
        if nearest is not None:
            self.buttons[nearest].clicked()
