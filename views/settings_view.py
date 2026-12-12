"""Settings page. Every change is saved as soon as it is made."""
import customtkinter as ctk

from config.theme import C, PAD, RADIUS, font

LEAD_LABELS = {10: "10 minutes", 30: "30 minutes", 60: "1 hour", 1440: "1 day"}


class SettingsView(ctk.CTkFrame):
    """get(key) reads a setting; on_change(key, value) saves and applies it."""

    def __init__(self, master, get, on_change, on_test_notification):
        super().__init__(master, fg_color="transparent")
        self.get, self.on_change = get, on_change
        self.on_test = on_test_notification
        self.grid_columnconfigure(0, weight=1)
        ctk.CTkLabel(self, text="Settings", font=font("title", "bold"), text_color=C["text"]).grid(
            row=0, column=0, sticky="w", pady=(0, PAD["lg"]))
        self.card = None

    def render(self) -> None:
        if self.card:
            self.card.destroy()
        self.card = ctk.CTkFrame(self, fg_color=C["card"], corner_radius=RADIUS["card"],
                                 border_width=1, border_color=C["border"])
        self.card.grid(row=1, column=0, sticky="ew")
        self.card.grid_columnconfigure(0, weight=1)
        self._row = 0

        self._choice("Appearance", "appearance", {"light": "Light", "dark": "Dark"})
        self._menu("Focus length", "focus_min", lambda v: f"{v} minutes", (15, 20, 25, 30, 45, 50, 60))
        self._menu("Break length", "break_min", lambda v: f"{v} minutes", (5, 10, 15))
        self._switch("Deadline reminders (while the app is open)", "reminders")
        self._menu("Remind me before", "remind_before", LEAD_LABELS.get, tuple(LEAD_LABELS))
        self._switch("Sound", "sound")
        ctk.CTkButton(self._line("Notifications"), text="Send a test", width=120,
                      corner_radius=RADIUS["button"], fg_color=C["accent"],
                      hover_color=C["accent_hover"], text_color="white",
                      font=font("body", "bold"), command=self.on_test).pack()

    def _line(self, label: str) -> ctk.CTkFrame:
        ctk.CTkLabel(self.card, text=label, font=font("body"), text_color=C["text"]).grid(
            row=self._row, column=0, sticky="w", padx=PAD["lg"], pady=PAD["md"])
        holder = ctk.CTkFrame(self.card, fg_color="transparent")
        holder.grid(row=self._row, column=1, sticky="e", padx=PAD["lg"])
        self._row += 1
        return holder

    def _choice(self, label, key, options: dict) -> None:
        control = ctk.CTkSegmentedButton(
            self._line(label), values=list(options.values()), font=font("body"),
            selected_color=C["selected"], selected_hover_color=C["selected"],
            unselected_color=C["card"], unselected_hover_color=C["border"],
            text_color=C["text"], fg_color=C["border"],
            command=lambda text: self.on_change(
                key, next(v for v, t in options.items() if t == text)))
        control.set(options[self.get(key)])
        control.pack()

    def _menu(self, label, key, describe, values) -> None:
        by_text = {describe(v): v for v in values}
        control = ctk.CTkOptionMenu(
            self._line(label), values=list(by_text), width=130, fg_color=C["card"],
            button_color=C["accent"], button_hover_color=C["accent_hover"],
            text_color=C["text"], corner_radius=RADIUS["input"], font=font("body"),
            command=lambda text: self.on_change(key, by_text[text]))
        control.set(describe(self.get(key)))
        control.pack()

    def _switch(self, label, key) -> None:
        var = ctk.BooleanVar(value=self.get(key))
        ctk.CTkSwitch(self._line(label), text="", width=40, variable=var,
                      progress_color=C["accent"],
                      command=lambda: self.on_change(key, var.get())).pack()
