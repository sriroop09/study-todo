"""In-app drop-downs. The Windows menu and date field can't be themed, so these replace them."""
import tkinter
from tkinter import ttk

import customtkinter as ctk
from tkcalendar import Calendar

from config.theme import BORDER, C, SIZE, SPACE, date_style, font, icon_button, resolve
from views.components import Button

GRID_FROM = 9       # longer lists are laid out in columns rather than one tall strip
GRID_COLUMNS = 4


class Popup(tkinter.Toplevel):
    """A borderless panel under `anchor`; closes on Escape, a click elsewhere or losing focus."""

    def __init__(self, anchor):
        super().__init__(anchor, bg=resolve(C["card_border"]))
        self.withdraw()
        self.overrideredirect(True)
        self.anchor = anchor
        anchor.popup = self
        self._grab_before = None
        self.body = ctk.CTkFrame(self, fg_color=C["card"], corner_radius=0)
        self.body.pack(fill="both", expand=True, padx=1, pady=1)
        self.bind("<Escape>", lambda e: self.close())
        self.bind("<Button-1>", self._click, "+")
        self.bind("<FocusOut>", lambda e: self.after(50, self._check_focus), "+")

    def show(self, align_right: bool = False) -> None:
        self.update_idletasks()
        width, height = self.winfo_reqwidth(), self.winfo_reqheight()
        anchor, gap = self.anchor, SPACE["sm"]
        x = anchor.winfo_rootx() + (anchor.winfo_width() - width if align_right else 0)
        y = anchor.winfo_rooty() + anchor.winfo_height() + gap
        if y + height > self.winfo_screenheight():      # no room below: open upwards
            y = anchor.winfo_rooty() - height - gap
        self.geometry(f"+{max(0, x)}+{max(0, y)}")
        self._grab_before = self.grab_current()
        self.deiconify()
        self.lift()
        self.update_idletasks()
        self.focus_force()
        try:
            self.grab_set()         # so a click anywhere else in the app lands here
        except tkinter.TclError:    # another program holds the screen
            pass

    def _click(self, event) -> None:
        inside = (0 <= event.x_root - self.winfo_rootx() < self.winfo_width()
                  and 0 <= event.y_root - self.winfo_rooty() < self.winfo_height())
        if not inside:
            self.close()

    def _check_focus(self) -> None:
        if not self.winfo_exists():
            return
        try:
            focus = self.focus_get()
        except KeyError:
            focus = None
        if focus is None or not str(focus).startswith(str(self)):
            self.close()

    def close(self) -> None:
        if not self.winfo_exists():
            return
        before, owner = self._grab_before, self.anchor.winfo_toplevel()
        self.grab_release()
        self.destroy()
        if before is not None and before.winfo_exists():    # give a dialog its grab back
            before.grab_set()
        if owner.winfo_exists():
            owner.focus_set()


class PopupList(Popup):
    """Choices to pick from; command(value) runs for the one clicked."""

    def __init__(self, anchor, values, selected, command):
        super().__init__(anchor)
        self.command = command
        columns = GRID_COLUMNS if len(values) >= GRID_FROM else 1
        scale = ctk.ScalingTracker.get_widget_scaling(anchor)
        width = (SIZE["menu_cell"] if columns > 1
                 else max(SIZE["menu_min"], round(anchor.winfo_width() / scale) - 2 * SPACE["sm"]))
        for i, value in enumerate(values):
            style = icon_button("body", "body", "selected_bg", SIZE["menu_row"])
            if value == selected:
                style["fg_color"] = C["selected_bg"]
            Button(self.body, text=value, width=width, anchor="center" if columns > 1 else "w",
                   command=lambda v=value: self._pick(v), **style).grid(
                row=i // columns, column=i % columns, padx=SPACE["sm"], pady=SPACE["hair"],
                sticky="ew")

    def _pick(self, value) -> None:
        self.close()
        self.command(value)


class Menu(ctk.CTkOptionMenu):
    """An option menu with a themed drop-down, a pressed state and a plain chevron."""

    def __init__(self, master, **options):
        options.setdefault("text_color_disabled", C["muted"])
        super().__init__(master, **options)

    def _open_dropdown_menu(self):
        # customtkinter focuses whatever was clicked once this handler returns, which would
        # take focus from the list and close it, so open it after the click has been handled
        self.after(1, lambda: PopupList(
            self, self._values, self.get(), self._dropdown_callback).show())

    def _clicked(self, event=0):
        if self._state == "disabled" or not self._values:
            return
        colour = self._apply_appearance_mode(self._button_hover_color)
        self._canvas.itemconfig("inner_parts_right", outline=colour, fill=colour)
        self.after(120, self._draw)
        self._open_dropdown_menu()

    def _draw(self, no_color_updates=False):
        super()._draw(no_color_updates)
        # the library's arrow glyph renders badly at 150% scaling, so draw our own
        self._canvas.itemconfig("dropdown_arrow", state="hidden")
        self._canvas.delete("chevron")
        width = self._apply_widget_scaling(self._current_width)
        height = self._apply_widget_scaling(self._current_height)
        size = self._apply_widget_scaling(SIZE["chevron"]) / 4
        x, y = width - height / 2, height / 2
        ink = C["muted"] if self._state == "disabled" else C["on_accent"]
        self._canvas.create_line(
            x - size, y - size / 2, x, y + size / 2, x + size, y - size / 2, tags="chevron",
            fill=self._apply_appearance_mode(ink), capstyle="round", joinstyle="round",
            width=self._apply_widget_scaling(SIZE["outline"]))


class DateField(Button):
    """Shows a date; clicking opens a calendar."""

    def __init__(self, master, **options):
        super().__init__(
            master, text="", height=SIZE["input_h"], corner_radius=SIZE["input_radius"],
            fg_color=C["card"], hover_color=C["selected_bg"], border_width=BORDER["thick"],
            border_color=C["card_border"], text_color=C["body"], font=font("body"),
            command=self.open, anchor="w", **options)
        self.popup = None
        self._date = None

    def get_date(self):
        return self._date

    def set_date(self, day) -> None:
        self._date = day
        self.configure(text=f"📅  {day:%Y-%m-%d}")

    def open(self) -> None:
        popup = Popup(self)
        ttk.Style(self).theme_use("clam")       # the Windows theme keeps the arrows white
        calendar = Calendar(
            popup.body, selectmode="day", cursor="hand2", year=self._date.year,
            month=self._date.month, day=self._date.day,
            **date_style(ctk.ScalingTracker.get_widget_scaling(self)))
        calendar.pack(padx=SPACE["sm"], pady=SPACE["sm"])
        arrows = ttk.Style(self)
        for name in ("L.TButton", "R.TButton"):      # tkcalendar's month and year arrows
            fill, ink = resolve(C["accent"]), resolve(C["on_accent"])
            arrows.configure(f"{name}", background=fill, arrowcolor=ink, bordercolor=fill,
                             lightcolor=fill, darkcolor=fill)
            arrows.map(name, background=[("pressed", resolve(C["accent_hover"])),
                                         ("active", resolve(C["accent_hover"]))])

        def picked(_event):
            self.set_date(calendar.selection_get())
            popup.close()

        calendar.bind("<<CalendarSelected>>", picked)
        popup.show()
