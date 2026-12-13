"""A small "are you sure?" popup in the app's own style (the system one uses another font)."""
import customtkinter as ctk

from config.theme import C, DIALOG, SIZE, SPACE, text
from views.components import AccentButton, Dialog, OutlineButton


class ConfirmDialog(Dialog):
    def __init__(self, master, title: str, message: str, action: str):
        super().__init__(master, title, DIALOG["confirm"])
        self.answer = False

        body = ctk.CTkFrame(self, fg_color="transparent")
        body.pack(fill="both", expand=True, padx=SPACE["outer"], pady=SPACE["card"])
        ctk.CTkLabel(body, text=message, anchor="w", justify="left",
                     wraplength=SIZE["confirm_wrap"], **text()).pack(fill="x")
        buttons = ctk.CTkFrame(body, fg_color="transparent")
        buttons.pack(fill="x", side="bottom")
        AccentButton(buttons, action, self._yes, width=SIZE["save_w"]).pack(side="right")
        OutlineButton(buttons, "Cancel", self.destroy, width=SIZE["cancel_w"]).pack(
            side="right", padx=SPACE["md"])
        self.bind("<Return>", lambda e: self._yes())
        self.bind("<Escape>", lambda e: self.destroy())
        self.focus_first(self)

    def _yes(self):
        self.answer = True
        self.destroy()

    def ask(self) -> bool:
        """Wait until the popup is closed; True if the action button was used."""
        self.wait_window()
        return self.answer
