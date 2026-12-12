"""Always-visible quick-add bar with a live preview of what will be created."""
import customtkinter as ctk

from config.theme import C, PAD, RADIUS, font

HINT = "Try:  DBMS lab report fri 5pm #DBMS !high *weekly"


class QuickAdd(ctk.CTkFrame):
    """on_preview(text) -> str describes it; on_submit(text) raises ValueError if invalid."""

    def __init__(self, master, on_preview, on_submit):
        super().__init__(master, fg_color="transparent")
        self.on_preview, self.on_submit = on_preview, on_submit
        self.entry = ctk.CTkEntry(
            self, height=42, placeholder_text="＋  Quick add, then press Enter  (Ctrl+N)",
            corner_radius=RADIUS["input"], border_color=C["accent"], fg_color=C["card"],
            text_color=C["text"], font=font("body"))
        self.entry.pack(fill="x")
        self.preview = ctk.CTkLabel(self, text=HINT, font=font("caption"), height=18,
                                    text_color=C["text_2"], anchor="w")
        self.preview.pack(fill="x", padx=PAD["xs"], pady=(2, 0))
        self.entry.bind("<KeyRelease>", self._update_preview)
        self.entry.bind("<Return>", self._submit)

    def focus(self) -> None:
        self.entry.focus_set()

    def _update_preview(self, event=None):
        if event is not None and event.keysym == "Return":
            return
        text = self.entry.get().strip()
        self.preview.configure(text=self.on_preview(text) if text else HINT, text_color=C["text_2"])

    def _submit(self, _event=None):
        text = self.entry.get().strip()
        if not text:
            return
        try:
            self.on_submit(text)
        except ValueError as exc:
            self.preview.configure(text=str(exc), text_color=C["overdue_text"])
            return
        self.entry.delete(0, "end")
        self._update_preview()
