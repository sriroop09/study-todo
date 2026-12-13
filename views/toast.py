"""Small popup that slides up from the bottom of the window, optionally with Undo."""
import customtkinter as ctk

from config.theme import C, RADIUS, SIZE, SPACE, font, pill
from views.animations import slide
from views.components import Button, ClampLabel

DURATION_MS = 4000


class Toast:
    def __init__(self, window):
        self.window = window
        self.frame = None
        self._job = None

    def show(self, message: str, on_undo=None) -> None:
        self._remove()
        self.frame = ctk.CTkFrame(self.window, width=SIZE["toast_w"], height=SIZE["toast_h"],
                                  fg_color=C["toast_bg"], corner_radius=RADIUS["toast"])
        self.frame.pack_propagate(False)
        if on_undo:
            Button(self.frame, text="Undo", width=SIZE["undo_w"],
                          height=SIZE["button_sm_h"], corner_radius=pill(SIZE["button_sm_h"]),
                          fg_color=C["toast_button"], hover_color=C["accent"],
                          text_color=C["undo_text"], font=font("body_bold"),
                          command=on_undo).pack(side="right", padx=SPACE["xl"])
        ClampLabel(self.frame, message, "subject", lines=2, text_color=C["toast_text"]).pack(
            side="left", fill="x", expand=True, padx=(SPACE["card"], SPACE["md"]))
        self._hidden = SIZE["toast_h"]      # just below the bottom edge
        self.frame.place(relx=0.5, rely=1.0, y=self._hidden, anchor="s")
        self.frame.lift()
        slide(self.frame, self._hidden, -SPACE["outer"])
        self._job = self.window.after(DURATION_MS, self.hide)

    def hide(self) -> None:
        """Slide the toast away, then remove it."""
        self._cancel()
        frame, self.frame = self.frame, None
        if frame:
            slide(frame, -SPACE["outer"], self._hidden, done=frame.destroy)

    def _cancel(self) -> None:
        if self._job:
            self.window.after_cancel(self._job)
            self._job = None

    def _remove(self) -> None:
        self._cancel()
        if self.frame:
            self.frame.destroy()
            self.frame = None
