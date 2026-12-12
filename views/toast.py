"""Small popup at the bottom of the window, optionally with an Undo button."""
import customtkinter as ctk

from config.theme import C, PAD, RADIUS, font

DURATION_MS = 5000


class Toast:
    def __init__(self, window):
        self.window = window
        self.frame = None
        self._job = None

    def show(self, message: str, on_undo=None) -> None:
        self.hide()
        self.frame = ctk.CTkFrame(self.window, fg_color=C["text"], corner_radius=RADIUS["button"])
        ctk.CTkLabel(self.frame, text=message, text_color=C["bg"], font=font("body")).pack(
            side="left", padx=PAD["lg"], pady=PAD["sm"])
        if on_undo:
            ctk.CTkButton(self.frame, text="Undo", width=64, height=28, fg_color=C["accent"],
                          hover_color=C["accent_hover"], text_color="white",
                          font=font("body", "bold"), corner_radius=RADIUS["input"],
                          command=on_undo).pack(side="left", padx=(0, PAD["sm"]))
        self.frame.place(relx=0.5, rely=1.0, y=-PAD["xl"], anchor="s")
        self.frame.lift()
        self._job = self.window.after(DURATION_MS, self.hide)

    def hide(self) -> None:
        if self._job:
            self.window.after_cancel(self._job)
            self._job = None
        if self.frame:
            self.frame.destroy()
            self.frame = None
