"""Reusable widgets. All their colours and sizes come from config/theme.py."""
import math
import tkinter
from tkinter import font as tkfont

import customtkinter as ctk
from PIL import Image, ImageDraw, ImageTk

from config.paths import resource_path
from config.theme import (BORDER, C, RADIUS, SIZE, SPACE, font, icon_button, pill, resolve,
                          text, tk_font)
from views.animations import blend, cancel, pop
from views.hover import bind_hover, bind_tree, walk

_SMOOTH = 4     # shapes are drawn this much larger, then scaled down for smooth edges


PRESS = 0.14    # how far a pressed fill moves towards the heading ink


def pressed(colour) -> str:
    return blend(resolve(colour), resolve(C["heading"]), PRESS)


def make_clickable(widget, on_click, on_enter=None, on_leave=None, skip: tuple = (),
                   on_press=None) -> None:
    """Hand cursor, click and hover for a composite widget. `skip` types keep their own.

    With `on_press` it behaves like a button: on_press() while held, on_click() on release,
    and nothing if the pointer has left in between.
    """
    for part in walk(widget, skip):
        tkinter.Misc.configure(part, cursor="hand2")
    held = []

    def down(_event):
        held[:] = [True]
        on_press()

    def up(_event):
        if held:
            held.clear()
            on_click()

    def leave():
        held.clear()
        if on_leave:
            on_leave()

    if on_press:
        bind_tree(widget, "<Button-1>", down, skip=skip)
        bind_tree(widget, "<ButtonRelease-1>", up, skip=skip)
    else:
        bind_tree(widget, "<Button-1>", lambda e: on_click(), skip=skip)
    if on_enter and on_leave:
        bind_hover(widget, on_enter, leave)


def clamp(words: str, measure, width: int, lines: int) -> str:
    """Wrap to at most `lines` lines of `width`, ending in "…" if text had to be left out."""
    rest = words.split()
    out, line = [], ""
    while rest and len(out) < lines:
        trial = f"{line} {rest[0]}".strip()
        if measure(trial) <= width:
            line = trial
            rest.pop(0)
        elif line:
            out.append(line)
            line = ""
        else:       # one word wider than the line: break inside it
            cut = next((i for i in range(len(rest[0]), 1, -1) if measure(rest[0][:i]) <= width), 1)
            out.append(rest[0][:cut])
            rest[0] = rest[0][cut:]
            if not rest[0]:
                rest.pop(0)
    if line and len(out) < lines:
        out.append(line)
        line = ""
    if (rest or line) and out:
        last = out[-1]
        while last and measure(last + "…") > width:
            last = last[:-1]
        out[-1] = last.rstrip() + "…"
    return "\n".join(out)


class FlowRow(ctk.CTkFrame):
    """Items side by side that move to the next line when they don't fit. Use add()."""

    def __init__(self, master, gap: int = SPACE["md"]):
        super().__init__(master, fg_color="transparent", width=0, height=SIZE["chip_row_h"])
        self.items, self.gap = [], gap
        self._width = 0
        tkinter.Misc.bind(self, "<Configure>", self._resized, "+")

    def add(self, widget) -> None:
        self.items.append(widget)
        widget.place(x=0, y=0)

    def _resized(self, event) -> None:
        if event.width != self._width and event.width > 1:
            self._width = event.width
            self.after_idle(self._arrange)

    def _arrange(self) -> None:
        if not self.winfo_exists() or not self.items:
            return
        scale = ctk.ScalingTracker.get_widget_scaling(self)
        gap = round(self.gap * scale)
        x = y = line = 0
        for item in self.items:
            width, height = item.winfo_reqwidth(), item.winfo_reqheight()
            if x and x + width > self._width:
                x, y, line = 0, y + line + gap // 2, 0
            item.place(x=x / scale, y=y / scale)
            x, line = x + width + gap, max(line, height)
        self.configure(height=(y + line) / scale)


class ClampLabel(ctk.CTkLabel):
    """Text that follows the width it is given: up to `lines` lines, then "…".

    Place it so it fills the width (pack fill="x" or grid sticky="ew").
    """

    def __init__(self, master, text: str, role: str, lines: int = 1, overstrike: bool = False,
                 **options):
        super().__init__(master, text="", width=0, anchor="w", justify="left", corner_radius=0,
                         font=font(role, overstrike), **options)
        self.role, self.lines, self.full = role, lines, text
        self._width = 0
        self._measure = None
        tkinter.Misc.bind(self, "<Configure>", self._resized, "+")
        self.set_text(text)

    def set_text(self, text: str) -> None:
        self.full = text
        if self._width:
            self._fit()
        else:       # not laid out yet: a short stand-in, so it doesn't push its parent wide
            self.configure(text=text[:12])

    def _resized(self, event) -> None:
        if event.width != self._width and event.width > 1:
            self._width = event.width
            self._fit()

    def _fit(self) -> None:
        scale = ctk.ScalingTracker.get_widget_scaling(self)
        if not self._measure:
            self._measure = tkfont.Font(self, font=tk_font(self.role, scale)).measure
        room = self._width - round(SPACE["md"] * scale)
        for _attempt in range(3):
            self.configure(text=clamp(self.full, self._measure, room, self.lines))
            # Tk can draw a little wider than it measures, so check the real thing
            excess = self._label.winfo_reqwidth() - self._width
            if excess <= 0:
                break
            room -= excess


class Button(ctk.CTkButton):
    """CTkButton with a pressed state and a visible disabled state (hover it already has)."""

    dim = True      # fade the fill while disabled

    def __init__(self, *args, **options):
        options.setdefault("text_color_disabled", C["muted"])
        super().__init__(*args, **options)

    def _click_animation(self):
        if self.winfo_exists():     # the click may have closed its own window
            super()._click_animation()

    def _create_bindings(self, sequence=None):
        super()._create_bindings(sequence)
        if sequence in (None, "<ButtonPress-1>"):
            for part in (self._canvas, self._text_label, self._image_label):
                if part is not None:
                    part.bind("<ButtonPress-1>", self._on_press)

    def _fill(self, colour) -> None:
        colour = self._apply_appearance_mode(colour)
        self._canvas.itemconfig("inner_parts", outline=colour, fill=colour)
        for part in (self._text_label, self._image_label):
            if part is not None:
                part.configure(bg=colour)

    def _on_press(self, _event=None):
        if self._state != "disabled":
            self._fill(pressed(self._apply_appearance_mode(self._hover_color)))

    def _draw(self, no_color_updates=False):
        super()._draw(no_color_updates)
        if self.dim and self._state == "disabled" and self._fg_color != "transparent":
            fill, behind = (self._apply_appearance_mode(c)
                            for c in (self._fg_color, self._bg_color))
            if fill.lower() == behind.lower():      # an outline button: grey it instead
                self._fill(C["card_border"])
            else:
                self._fill(blend(fill, behind, 0.5))


class Segmented(ctk.CTkSegmentedButton):
    """A segmented control whose segments are Buttons, so they show being pressed."""

    def __init__(self, master, **options):
        super().__init__(master, **options)
        # At fractional scaling the end segment's canvas is a pixel wider than what it
        # draws, and that column shows bg_color. The library sets it to the track colour
        # as its last step, so put the surface behind the control there instead.
        self._buttons_dict[self._value_list[-1]].configure(bg_color=self._bg_color)

    def _create_button(self, index, value):
        button = super()._create_button(index, value)
        button.__class__ = Button       # Button adds behaviour only, no state of its own
        button._create_bindings("<ButtonPress-1>")
        return button


class Card(ctk.CTkFrame):
    """White rounded panel. Put content in `.body`, which carries the padding."""

    def __init__(self, master, radius: str = "card", padding=SPACE["card"], **options):
        style = dict(fg_color=C["card"], corner_radius=RADIUS[radius],
                     border_width=BORDER["card"], border_color=C["card_border"])
        super().__init__(master, **(style | options))
        self.body = ctk.CTkFrame(self, fg_color="transparent")
        pad_y, pad_x = padding if isinstance(padding, tuple) else (padding, padding)
        self.body.pack(fill="both", expand=True, padx=pad_x, pady=pad_y)


class Pill(ctk.CTkFrame):
    def __init__(self, master, text: str, bg, fg):
        if len(text) > 16:
            text = text[:15] + "…"
        super().__init__(master, fg_color=bg, corner_radius=pill(SIZE["pill_h"]))
        self.bg, self.fg = bg, fg
        self.label = ctk.CTkLabel(self, text=text, text_color=fg, font=font("pill"),
                                  height=SIZE["pill_text_h"])
        self.label.pack(padx=SPACE["pill_x"], pady=SPACE["sm"])


class IconTile(ctk.CTkFrame):
    def __init__(self, master, icon: str, bg, fg=C["heading"], size: int = SIZE["tile"],
                 radius: int = RADIUS["tile"], role: str = "body"):
        super().__init__(master, width=size, height=size, corner_radius=radius, fg_color=bg)
        ctk.CTkLabel(self, text=icon, text_color=fg, font=font(role), width=0, height=0).place(
            relx=0.5, rely=0.5, anchor="center")


class _Shape(tkinter.Canvas):
    """A small anti-aliased shape on a canvas that follows the appearance mode."""

    room = 1.0      # canvas size relative to the shape, for shapes that grow

    def __init__(self, master, size: int, background):
        self.scale = ctk.ScalingTracker.get_widget_scaling(master)
        self.pixels = round(size * self.scale)
        self.span = round(self.pixels * self.room)
        super().__init__(master, width=self.span, height=self.span, highlightthickness=0, bd=0)
        self.background = background
        ctk.AppearanceModeTracker.add(self._on_mode, self)
        self.redraw()

    def destroy(self):
        ctk.AppearanceModeTracker.remove(self._on_mode)
        super().destroy()

    def _on_mode(self, _mode=None):
        self.redraw()

    def set_background(self, colour) -> None:
        """Match the surface underneath, e.g. a card that changes colour on hover."""
        self.background = colour
        self.configure(bg=resolve(colour))

    def redraw(self) -> None:
        look = self.look()
        cache = self._root().__dict__.setdefault("_shape_images", {})
        if look not in cache:
            cache[look] = ImageTk.PhotoImage(self._render(*look), master=self)
        self.configure(bg=resolve(self.background))
        self.delete("all")
        self.create_image(self.span / 2, self.span / 2, image=cache[look])

    def look(self) -> tuple:
        """(pixels, corner radius, fill, outline, tick colour); "" means none."""
        raise NotImplementedError

    def _render(self, pixels, radius, fill, outline, tick) -> Image.Image:
        side = pixels * _SMOOTH
        image = Image.new("RGBA", (side, side), (0, 0, 0, 0))
        draw = ImageDraw.Draw(image)
        stroke = round(SIZE["outline"] * self.scale * _SMOOTH)
        box = (0, 0, side - 1, side - 1)
        paint = dict(fill=fill or None, outline=outline or None, width=stroke if outline else 0)
        if radius >= pixels // 2:
            draw.ellipse(box, **paint)
        else:
            draw.rounded_rectangle(box, radius=radius * _SMOOTH, **paint)
        if tick:
            points = [(side * x, side * y) for x, y in ((0.27, 0.52), (0.43, 0.68), (0.74, 0.35))]
            draw.line(points, fill=tick, width=round(stroke * 1.2), joint="curve")
        return image.resize((pixels, pixels), Image.LANCZOS)


class Dot(_Shape):
    def __init__(self, master, colour, background):
        self.colour = colour
        super().__init__(master, SIZE["dot"], background)

    def look(self):
        return self.pixels, self.pixels // 2, resolve(self.colour), "", ""


class _Check(_Shape):
    """A clickable tick box. `command` runs after the box has changed."""

    size = radius = 0
    room = 1.16     # leaves space for pop() to overshoot

    def __init__(self, master, done: bool, command, background):
        self.done, self.command = done, command
        self.enabled, self.hovered = True, False
        self.zoom = 1.0
        super().__init__(master, self.size, background)
        self.configure(cursor="hand2")
        self.bind("<Button-1>", self._click, "+")
        self.bind("<Enter>", lambda e: self._hover(True), "+")
        self.bind("<Leave>", lambda e: self._hover(False), "+")

    def _click(self, _event=None):
        if self.enabled:
            self.set_done(not self.done)
            self.command()

    def _hover(self, hovered: bool):
        self.hovered = hovered and self.enabled
        self.redraw()

    def set_zoom(self, zoom: float) -> None:
        self.zoom = zoom
        self.redraw()

    def set_done(self, done: bool) -> None:
        if done == self.done:
            return
        self.done = done
        if done:
            pop(self)
        else:
            cancel(self, "pop")
            self.set_zoom(1.0)

    def disable(self) -> None:
        self.enabled = self.hovered = False
        self.configure(cursor="arrow")
        self.redraw()

    def colours(self) -> tuple:
        """(ring, done fill, hover fill)"""
        raise NotImplementedError

    def look(self):
        ring, filled, tint = (resolve(colour) for colour in self.colours())
        pixels = round(self.pixels * self.zoom)
        radius = round(self.radius * self.scale * self.zoom)
        if self.done:
            return pixels, radius, filled, resolve(C["accent"]) if self.hovered else "", \
                resolve(C["tick"])
        return pixels, radius, tint if self.hovered else "", ring, ""


class RoundCheck(_Check):
    size = SIZE["round_check"]
    radius = SIZE["round_check"] // 2

    def __init__(self, master, done, command, background, high: bool = False):
        self.high = high
        super().__init__(master, done, command, background)

    def colours(self):
        if self.high:
            return C["ring_high"], C["done_check"], C["ring_high_tint"]
        return C["ring"], C["done_check"], C["selected_bg"]


class SquareCheck(_Check):
    size = SIZE["square_check"]
    radius = RADIUS["square_check"]

    def colours(self):
        return C["ring"], C["sub_done"], C["selected_bg"]


class SectionHeader(ctk.CTkFrame):
    def __init__(self, master, title: str, subtitle: str = ""):
        super().__init__(master, fg_color="transparent")
        self.title = ctk.CTkLabel(self, text=title, **text("h2", "heading"))
        self.title.pack(side="left")
        self.subtitle = ctk.CTkLabel(self, text=subtitle, **text("meta_lg", "secondary"))
        if subtitle:
            self.subtitle.pack(side="left", padx=(SPACE["md"], 0))

    def set(self, title: str, subtitle: str) -> None:
        self.title.configure(text=title)
        self.subtitle.configure(text=subtitle)
        self.subtitle.pack(side="left", padx=(SPACE["md"], 0))


class AccentButton(Button):
    """The main action on a screen."""

    def __init__(self, master, text: str, command, height: int = SIZE["button_h"], **options):
        super().__init__(master, text=text, command=command, height=height,
                         corner_radius=RADIUS["button"], fg_color=C["accent"],
                         hover_color=C["accent_hover"], text_color=C["on_accent"],
                         font=font("button"), **options)


class OutlineButton(Button):
    """A secondary action."""

    def __init__(self, master, text: str, command, height: int = SIZE["button_h"], **options):
        super().__init__(master, text=text, command=command, height=height,
                         corner_radius=RADIUS["button"], fg_color=C["card"],
                         border_width=BORDER["card"], border_color=C["card_border"],
                         hover_color=C["selected_bg"], text_color=C["body"],
                         font=font("body_bold"), **options)


class CompactScroll(ctk.CTkScrollableFrame):
    """A scrollable frame with flush edges whose bar only shows when there is something to scroll.

    It can also be shorter than the scrollbar's default 200px.
    """

    def __init__(self, master, **options):
        super().__init__(master, corner_radius=0, **options)
        self._scrollbar.configure(height=0, width=SIZE["scroll_w"])
        self._thumb = (self._scrollbar.cget("button_color"),
                       self._scrollbar.cget("button_hover_color"))
        self._needed = True
        self._parent_canvas.configure(yscrollcommand=self._scrolled)
        for part in walk(self._scrollbar):      # it can be dragged, so say so
            tkinter.Misc.configure(part, cursor="hand2")

    def _scrolled(self, first, last) -> None:
        self._scrollbar.set(first, last)
        needed = float(first) > 0 or float(last) < 1
        if needed != self._needed:      # recolour rather than remove, so nothing shifts
            self._needed = needed
            behind = self._scrollbar.cget("bg_color")
            colour, hover = self._thumb if needed else (behind, behind)
            self._scrollbar.configure(button_color=colour, button_hover_color=hover)


class Dialog(ctk.CTkToplevel):
    """A popup window that stays see-through until painted, so it never flashes white."""

    def __init__(self, master, title: str, size: str):
        super().__init__(master, fg_color=C["bg"])
        self.attributes("-alpha", 0.0)
        self.title(title)
        self.geometry(size)
        self.resizable(False, False)
        self.transient(master)
        try:
            self.iconbitmap(resource_path("assets", "icon.ico"))
        except tkinter.TclError:
            pass
        self.after(60, self._reveal)

    def _reveal(self) -> None:
        if self.winfo_exists():
            self.update_idletasks()
            self.attributes("-alpha", 1.0)

    def focus_first(self, widget) -> None:
        """Once mapped: come to the front, take the grab and focus `widget`."""
        def go():
            if self.winfo_exists():     # it may already have been closed
                self.lift()
                self.grab_set()
                widget.focus_set()

        self.after(150, go)


class Chip(Button):
    """A filter pill; the selected one is filled."""

    def __init__(self, master, text: str, command):
        height = SIZE["chip_h"]
        super().__init__(master, text=text, command=command, width=0, height=height,
                         corner_radius=pill(height), border_width=BORDER["card"], font=font("chip"))
        self.set_selected(False)

    def set_selected(self, selected: bool) -> None:
        self.configure(fg_color=C["accent"] if selected else C["card"],
                       border_color=C["accent"] if selected else C["card_border"],
                       hover_color=C["accent_hover"] if selected else C["selected_bg"],
                       text_color=C["on_accent"] if selected else C["body"])


class SearchBox(ctk.CTkFrame):
    """Rounded search field with a sort menu tucked into its right edge."""

    def __init__(self, master, placeholder: str, sorts, on_sort):
        super().__init__(master, width=SIZE["search_w"], height=SIZE["search_h"],
                         corner_radius=RADIUS["button"], fg_color=C["card"],
                         border_width=BORDER["card"], border_color=C["card_border"])
        self.pack_propagate(False)
        ctk.CTkLabel(self, text="🔍", width=0, **text("body", "secondary")).pack(
            side="left", padx=(SPACE["xl"], SPACE["sm"]))
        self._sorts, self._on_sort = list(sorts), on_sort
        self._choice = self._sorts[0]
        self.sort_button = Button(self, text="⇅", width=SIZE["icon_sm_w"],
                                         command=self._open_sorts, **icon_button())
        self.sort_button.pack(side="right", padx=(0, SPACE["md"]))
        self.entry = ctk.CTkEntry(
            self, placeholder_text=placeholder, height=SIZE["search_entry_h"], border_width=0,
            width=0, fg_color=C["card"], text_color=C["body"],
            placeholder_text_color=C["secondary"], font=font("body"))
        self.entry.pack(side="left", fill="x", expand=True)

    def _open_sorts(self) -> None:
        from views.popup import PopupList      # popup builds on this module

        def pick(shown: str) -> None:
            self._choice = shown.removeprefix("Sort: ")
            self._on_sort(self._choice)

        PopupList(self.sort_button, [f"Sort: {s}" for s in self._sorts],
                  f"Sort: {self._choice}", pick).show(align_right=True)


class Chevron(_Shape):
    """Points right when closed and turns to point down when opened."""

    STEPS = (0, 30, 60, 90)

    def __init__(self, master, background):
        self.angle = 0
        self._job = None
        super().__init__(master, SIZE["chevron"], background)

    def look(self):
        return "chevron", self.pixels, self.angle, resolve(C["secondary"])

    def _render(self, _kind, pixels, angle, colour):
        side = pixels * _SMOOTH
        image = Image.new("RGBA", (side, side), (0, 0, 0, 0))
        points = [(side * x, side * y) for x, y in ((0.38, 0.22), (0.66, 0.5), (0.38, 0.78))]
        ImageDraw.Draw(image).line(points, fill=colour, joint="curve",
                                   width=round(SIZE["outline"] * self.scale * _SMOOTH))
        return image.rotate(-angle, Image.BICUBIC).resize((pixels, pixels), Image.LANCZOS)

    def turn(self, opened: bool) -> None:
        if self._job:
            self.after_cancel(self._job)
        target = self.STEPS[-1] if opened else self.STEPS[0]

        def step():
            self._job = None
            if self.angle != target:
                self.angle += 30 if target > self.angle else -30
                self.redraw()
                self._job = self.after(25, step)

        step()


class DashedCard(tkinter.Canvas):
    """A card with a dashed outline, which customtkinter cannot draw by itself."""

    def __init__(self, master, background):
        self.scale = ctk.ScalingTracker.get_widget_scaling(master)
        super().__init__(master, height=round(SIZE["empty_h"] * self.scale),
                         width=1, highlightthickness=0, bd=0)
        self.background = background
        self.title = self.line = ""
        self._image = None
        self.bind("<Configure>", lambda e: self.redraw())
        ctk.AppearanceModeTracker.add(self._on_mode, self)

    def destroy(self):
        ctk.AppearanceModeTracker.remove(self._on_mode)
        super().destroy()

    def _on_mode(self, _mode=None):
        self.redraw()

    def set_text(self, title: str, line: str) -> None:
        self.title, self.line = title, line
        self.redraw()

    def redraw(self) -> None:
        width, height = self.winfo_width(), round(SIZE["empty_h"] * self.scale)
        self.configure(bg=resolve(self.background))
        self.delete("all")
        if width <= 1:
            return
        self._image = ImageTk.PhotoImage(self._render(width, height), master=self)
        self.create_image(0, 0, image=self._image, anchor="nw")
        for text_, role, colour, at in ((self.title, "empty_title", "heading", 0.4),
                                        (self.line, "empty_line", "secondary", 0.66)):
            self.create_text(width / 2, height * at, text=text_, fill=resolve(C[colour]),
                             font=tk_font(role, self.scale))

    def _render(self, width: int, height: int) -> Image.Image:
        k = self.scale * _SMOOTH
        w, h = width * _SMOOTH, height * _SMOOTH
        stroke = round(SIZE["outline"] * k)
        radius = RADIUS["task"] * k
        image = Image.new("RGBA", (w, h), (0, 0, 0, 0))
        draw = ImageDraw.Draw(image)
        edge = stroke / 2
        draw.rounded_rectangle((edge, edge, w - edge, h - edge), radius=radius,
                               fill=resolve(C["card"]))
        # walk the outline once, drawing every other stretch
        points = []
        for cx, cy, start in ((w - radius - edge, radius + edge, -90),
                              (w - radius - edge, h - radius - edge, 0),
                              (radius + edge, h - radius - edge, 90),
                              (radius + edge, radius + edge, 180)):
            points += [(cx + radius * math.cos(math.radians(start + a)),
                        cy + radius * math.sin(math.radians(start + a))) for a in range(0, 91, 5)]
        points.append(points[0])
        dash, gap = SIZE["dash"] * k, SIZE["dash_gap"] * k
        travelled = 0.0
        for (x1, y1), (x2, y2) in zip(points, points[1:]):
            length, done = math.hypot(x2 - x1, y2 - y1), 0.0
            while done < length:
                phase = (travelled + done) % (dash + gap)
                on = phase < dash
                step = min(length - done, (dash if on else dash + gap) - phase)
                step = max(step, 0.01)
                if on:
                    a, b = done / length, (done + step) / length
                    draw.line([(x1 + (x2 - x1) * a, y1 + (y2 - y1) * a),
                               (x1 + (x2 - x1) * b, y1 + (y2 - y1) * b)],
                              fill=resolve(C["dashed"]), width=stroke)
                done += step
            travelled += length
        return image.resize((width, height), Image.LANCZOS)
