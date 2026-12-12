"""Small popup to create a subject with a pastel colour."""
import customtkinter as ctk

from config.theme import C, PAD, RADIUS, SUBJECT_COLOURS, font


class SubjectDialog(ctk.CTkToplevel):
    """Calls on_save(name, colour); a ValueError from it is shown in the dialog."""

    def __init__(self, master, on_save):
        super().__init__(master, fg_color=C["bg"])
        self.title("New subject")
        self.geometry("360x250")
        self.resizable(False, False)
        self.transient(master)
        self.on_save = on_save
        self.colour = next(iter(SUBJECT_COLOURS.values()))

        body = ctk.CTkFrame(self, fg_color="transparent")
        body.pack(fill="both", expand=True, padx=PAD["xl"], pady=PAD["lg"])

        self.name_entry = ctk.CTkEntry(
            body, height=36, placeholder_text="e.g. Thermo", corner_radius=RADIUS["input"],
            border_color=C["border"], fg_color=C["card"], text_color=C["text"], font=font("body"))
        self.name_entry.pack(fill="x")

        swatches = ctk.CTkFrame(body, fg_color="transparent")
        swatches.pack(pady=PAD["lg"])
        self.swatches = {}
        for colour in SUBJECT_COLOURS.values():
            btn = ctk.CTkButton(swatches, text="", width=30, height=30, corner_radius=15,
                                fg_color=colour, hover_color=colour, border_color=C["text"],
                                command=lambda c=colour: self._pick(c))
            btn.pack(side="left", padx=3)
            self.swatches[colour] = btn
        self._pick(self.colour)

        self.error = ctk.CTkLabel(body, text="", text_color=C["overdue_text"], font=font("caption"))
        self.error.pack(fill="x")

        buttons = ctk.CTkFrame(body, fg_color="transparent")
        buttons.pack(fill="x", side="bottom")
        ctk.CTkButton(buttons, text="Add", width=100, height=34, corner_radius=RADIUS["button"],
                      fg_color=C["accent"], hover_color=C["accent_hover"], text_color="white",
                      font=font("body", "bold"), command=self._save).pack(side="right")
        ctk.CTkButton(buttons, text="Cancel", width=90, height=34, corner_radius=RADIUS["button"],
                      fg_color="transparent", hover_color=C["border"], text_color=C["text_2"],
                      font=font("body"), command=self.destroy).pack(side="right", padx=PAD["sm"])

        self.bind("<Return>", lambda e: self._save())
        self.bind("<Escape>", lambda e: self.destroy())
        self.after(150, self._focus)

    def _focus(self):
        self.lift()
        self.grab_set()
        self.name_entry.focus_set()

    def _pick(self, colour):
        self.colour = colour
        for value, btn in self.swatches.items():
            btn.configure(border_width=2 if value == colour else 0)

    def _save(self):
        try:
            self.on_save(self.name_entry.get(), self.colour)
        except ValueError as exc:
            self.error.configure(text=str(exc))
            return
        self.destroy()
