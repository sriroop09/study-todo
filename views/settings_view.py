"""Settings page. Every change is saved as soon as it is made."""
import customtkinter as ctk

from config.theme import C, SIZE, SPACE, menu_style, segmented_style, text
from views.components import AccentButton, Card, ClampLabel, Segmented
from views.popup import Menu

LEAD_LABELS = {10: "10 minutes", 30: "30 minutes", 60: "1 hour", 1440: "1 day"}


class SettingsView(ctk.CTkFrame):
    """get(key) reads a setting; on_change(key, value) saves and applies it."""

    def __init__(self, master, get, on_change, on_test_notification):
        super().__init__(master, fg_color="transparent")
        self.get, self.on_change = get, on_change
        self.on_test = on_test_notification
        self.grid_columnconfigure(0, weight=1)
        ctk.CTkLabel(self, text="Settings", **text("h1", "heading")).grid(
            row=0, column=0, sticky="w", pady=(0, SPACE["section"]))
        self.card = None

    def render(self) -> None:
        if self.card:
            self.card.destroy()
        self.card = Card(self)
        self.card.grid(row=1, column=0, sticky="ew", padx=(0, SIZE["gutter"]))
        self.card.body.grid_columnconfigure(0, weight=1)
        self._row = 0

        self._choice("Appearance", "appearance", {"light": "Light", "dark": "Dark"})
        self._menu("Focus length", "focus_min", lambda v: f"{v} minutes", (15, 20, 25, 30, 45, 50, 60))
        self._menu("Break length", "break_min", lambda v: f"{v} minutes", (5, 10, 15))
        self._switch("Deadline reminders (while the app is open)", "reminders")
        self._menu("Remind me before", "remind_before", LEAD_LABELS.get, tuple(LEAD_LABELS))
        self._switch("Sound", "sound")
        AccentButton(self._line("Notifications"), "Send a test", self.on_test,
                     width=SIZE["test_w"]).pack()

    def _line(self, label: str) -> ctk.CTkFrame:
        ClampLabel(self.card.body, label, "body", lines=2, text_color=C["body"]).grid(
            row=self._row, column=0, sticky="ew", pady=SPACE["md"], padx=(0, SPACE["lg"]))
        holder = ctk.CTkFrame(self.card.body, fg_color="transparent")
        holder.grid(row=self._row, column=1, sticky="e", pady=SPACE["sm"])
        self._row += 1
        return holder

    def _choice(self, label, key, options: dict) -> None:
        control = Segmented(
            self._line(label), values=list(options.values()),
            command=lambda text: self.on_change(
                key, next(v for v, t in options.items() if t == text)),
            **segmented_style())
        control.set(options[self.get(key)])
        control.pack()

    def _menu(self, label, key, describe, values) -> None:
        by_text = {describe(v): v for v in values}
        control = Menu(
            self._line(label), values=list(by_text),
            command=lambda text: self.on_change(key, by_text[text]), **menu_style())
        control.set(describe(self.get(key)))
        control.pack()

    def _switch(self, label, key) -> None:
        var = ctk.BooleanVar(value=self.get(key))
        ctk.CTkSwitch(self._line(label), text="", width=SIZE["switch_w"], variable=var,
                      progress_color=C["accent"], fg_color=C["track"],
                      button_color=C["knob"], button_hover_color=C["accent_text"],
                      command=lambda: self.on_change(key, var.get())).pack()
