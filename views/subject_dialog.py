"""Small popup to create a subject with a pastel colour."""
import customtkinter as ctk

from config.theme import (BORDER, C, DIALOG, PRIORITY_COLOURS, SIZE, SPACE, SUBJECT_COLOURS,
                          entry_style, font, pill)
from views.components import AccentButton, Button, Dialog, OutlineButton
from views.hover import bind_hover


class SubjectDialog(Dialog):
    """Calls on_save(name, colour); a ValueError from it is shown in the dialog."""

    def __init__(self, master, on_save):
        super().__init__(master, "New subject", DIALOG["subject"])
        self.on_save = on_save
        self.colour = next(iter(SUBJECT_COLOURS.values()))

        body = ctk.CTkFrame(self, fg_color="transparent")
        body.pack(fill="both", expand=True, padx=SPACE["outer"], pady=SPACE["card"])

        self.name_entry = ctk.CTkEntry(body, placeholder_text="e.g. Thermo", **entry_style())
        self.name_entry.pack(fill="x")

        swatches = ctk.CTkFrame(body, fg_color="transparent")
        swatches.pack(pady=SPACE["xl"])
        self.swatches = {}
        for colour in SUBJECT_COLOURS.values():
            btn = Button(swatches, text="", width=SIZE["swatch"], height=SIZE["swatch"],
                                corner_radius=pill(SIZE["swatch"]), fg_color=colour,
                                hover_color=colour, border_color=C["heading"],
                                command=lambda c=colour: self._pick(c))
            btn.pack(side="left", padx=SPACE["sm"])
            bind_hover(btn, lambda b=btn: b.configure(border_width=BORDER["thick"]),
                       lambda c=colour: self._pick(self.colour))
            self.swatches[colour] = btn
        self._pick(self.colour)

        self.error = ctk.CTkLabel(
            body, text="", font=font("meta"),
            text_color=PRIORITY_COLOURS["high"][1])
        self.error.pack(fill="x")

        buttons = ctk.CTkFrame(body, fg_color="transparent")
        buttons.pack(fill="x", side="bottom")
        AccentButton(buttons, "Add", self._save, width=SIZE["add_w"]).pack(side="right")
        OutlineButton(buttons, "Cancel", self.destroy, width=SIZE["cancel_w"]).pack(
            side="right", padx=SPACE["md"])

        self.bind("<Return>", lambda e: self._save())
        self.bind("<Escape>", lambda e: self.destroy())
        self.focus_first(self.name_entry)

    def _pick(self, colour):
        self.colour = colour
        for value, btn in self.swatches.items():
            btn.configure(border_width=BORDER["thick"] if value == colour else 0)

    def _save(self):
        try:
            self.on_save(self.name_entry.get(), self.colour)
        except ValueError as exc:
            self.error.configure(text=str(exc))
            return
        self.destroy()
