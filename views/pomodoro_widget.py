"""Focus timer card: Focus/Break switch, a progress ring and the controls."""
import math
import tkinter

import customtkinter as ctk
from PIL import Image, ImageDraw, ImageTk

from config.theme import C, SIZE, SPACE, font, pill, resolve, tk_font
from views.animations import animate_value
from views.components import AccentButton, Button, Card, OutlineButton

PHASES = {"focus": "Focus", "break": "Break"}
_SMOOTH = 3


class Ring(tkinter.Canvas):
    """Progress ring with the time in the middle; the arc runs clockwise from the top."""

    def __init__(self, master):
        self.scale = ctk.ScalingTracker.get_widget_scaling(master)
        self.side = round(SIZE["ring"] * self.scale)
        super().__init__(master, width=self.side, height=self.side, highlightthickness=0, bd=0)
        self.value, self.phase = 0.0, "focus"
        self.time, self.line = "25:00", ""
        self._image = self.create_image(0, 0, anchor="nw")
        self._time = self.create_text(self.side / 2, self.side * 0.45,
                                      font=tk_font("timer", self.scale))
        self._line = self.create_text(self.side / 2, self.side * 0.64,
                                      font=tk_font("meta", self.scale))
        self._photo = None
        ctk.AppearanceModeTracker.add(self._on_mode, self)
        self._paint()

    def destroy(self):
        ctk.AppearanceModeTracker.remove(self._on_mode)
        super().destroy()

    def _on_mode(self, _mode=None):
        self._paint()

    def set_text(self, time: str, line: str) -> None:
        self.time, self.line = time, line
        self.itemconfigure(self._time, text=time)
        self.itemconfigure(self._line, text=line)

    def set_value(self, value: float) -> None:
        self.value = value
        self._draw_ring()

    def set_progress(self, value: float, phase: str) -> None:
        changed_phase = phase != self.phase
        self.phase = phase
        if changed_phase or abs(value - self.value) > 1e-6:
            animate_value(self.set_value, self.value, value)

    def _paint(self) -> None:
        self.configure(bg=resolve(C["card"]))
        self.itemconfigure(self._time, fill=resolve(C["heading"]), text=self.time)
        self.itemconfigure(self._line, fill=resolve(C["secondary"]), text=self.line)
        self._draw_ring()

    def _draw_ring(self) -> None:
        side = self.side * _SMOOTH
        width = round(SIZE["ring_w"] * self.scale * _SMOOTH)
        image = Image.new("RGB", (side, side), resolve(C["card"]))
        draw = ImageDraw.Draw(image)
        box = (0, 0, side - 1, side - 1)
        draw.ellipse(box, outline=resolve(C["ring_track"]), width=width)
        if self.value > 0:
            colour = resolve(C["accent"] if self.phase == "focus" else C["done_check"])
            end = -90 + 360 * min(1.0, self.value)
            draw.arc(box, -90, end, fill=colour, width=width)
            # rounded caps: a dot on the middle of the stroke at each end
            middle, radius = side / 2, (side - width) / 2
            for angle in (-90, end):
                x = middle + radius * _cos(angle)
                y = middle + radius * _sin(angle)
                draw.ellipse((x - width / 2, y - width / 2, x + width / 2, y + width / 2),
                              fill=colour)
        self._photo = ImageTk.PhotoImage(image.resize((self.side, self.side), Image.LANCZOS),
                                         master=self)
        self.itemconfigure(self._image, image=self._photo)


def _cos(degrees: float) -> float:
    return math.cos(math.radians(degrees))


def _sin(degrees: float) -> float:
    return math.sin(math.radians(degrees))


class PomodoroWidget(Card):
    def __init__(self, master, on_toggle, on_stop, on_phase):
        super().__init__(master)
        switch = ctk.CTkFrame(self.body, fg_color=C["seg_track"],
                              corner_radius=pill(SIZE["seg_h"]))
        switch.pack(fill="x")
        self.segments = {}
        for column, (phase, label) in enumerate(PHASES.items()):
            switch.grid_columnconfigure(column, weight=1, uniform="seg")
            height = SIZE["seg_h"] - 2 * SPACE["sm"]
            button = Button(
                switch, text=label, height=height, width=0, corner_radius=pill(height),
                font=font("chip"), command=lambda p=phase: on_phase(p))
            button.dim = False      # the selected segment keeps its look when locked
            button.grid(row=0, column=column, sticky="ew", padx=SPACE["md"], pady=SPACE["sm"])
            self.segments[phase] = button

        self.ring = Ring(self.body)
        self.ring.pack(pady=SPACE["xl"])

        row = ctk.CTkFrame(self.body, fg_color="transparent")
        row.pack(fill="x")
        row.grid_columnconfigure(0, weight=1)
        self.start = AccentButton(row, "Start", on_toggle, width=0)
        self.start.grid(row=0, column=0, sticky="ew")
        self.stop = OutlineButton(row, "Reset", on_stop, width=SIZE["timer_reset_w"])
        self.stop.grid(row=0, column=1, padx=(SPACE["md"], 0))
        self._shown = None

    def update_timer(self, remaining: int, state: str, phase: str, length: int,
                     line: str) -> None:
        minutes, seconds = divmod(remaining, 60)
        self.ring.set_text(f"{minutes:02d}:{seconds:02d}", line)
        self.ring.set_progress(1 - remaining / length if length else 0.0, phase)
        if (state, phase) == self._shown:       # the buttons only change with these two
            return
        self._shown = (state, phase)
        self.start.configure(text={"idle": "Start", "running": "Pause", "paused": "Resume"}[state])
        self.stop.configure(state="disabled" if state == "idle" and phase == "focus" else "normal")
        for key, button in self.segments.items():
            chosen = key == phase
            # the phase can only be switched while the timer is stopped
            button.configure(
                fg_color=C["card"] if chosen else C["seg_track"],
                hover_color=C["card"] if chosen else C["selected_bg"],
                text_color=C["accent_text"] if chosen else C["secondary"],
                text_color_disabled=C["accent_text"] if chosen else C["muted"],
                state="normal" if state == "idle" else "disabled")
