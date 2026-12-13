"""Always-visible quick-add bar with a live preview of what will be created."""
import customtkinter as ctk

from config.theme import C, PRIORITY_COLOURS, SIZE, SPACE, font, text
from views.components import AccentButton, Card, make_clickable

HINT = "Try:  DBMS lab report fri 5pm #DBMS !high *weekly"


class QuickAdd(ctk.CTkFrame):
    """on_preview(text) -> str describes it; on_submit(text) raises ValueError if invalid.

    The button with nothing typed calls on_empty, which opens the full task dialog.
    """

    def __init__(self, master, on_preview, on_submit, on_empty):
        super().__init__(master, fg_color="transparent")
        self.on_preview, self.on_submit, self.on_empty = on_preview, on_submit, on_empty
        bar = Card(self, radius="quick", padding=(SPACE["quick_y"], SPACE["quick_x"]),
                   border_color=C["quick_border"])
        bar.pack(fill="x")
        plus = ctk.CTkLabel(bar.body, text="＋", width=0, **text("h2", "secondary"))
        plus.pack(side="left")
        make_clickable(plus, self.focus)
        AccentButton(bar.body, "Add task", self._press, height=SIZE["add_task_h"],
                     width=SIZE["add_task_w"]).pack(side="right")
        self.entry = ctk.CTkEntry(
            bar.body, placeholder_text="Quick add, then press Enter", width=0, border_width=0,
            fg_color=C["card"], text_color=C["body"], placeholder_text_color=C["secondary"],
            font=font("body"))
        self.entry.pack(side="left", fill="x", expand=True, padx=SPACE["md"])
        self.preview = ctk.CTkLabel(self, text=HINT, anchor="w", height=SIZE["line_h"],
                                    **text("meta", "secondary"))
        self._compact = False
        self._show_preview()
        self.entry.bind("<KeyRelease>", self._update_preview)
        self.entry.bind("<Return>", self._submit)

    def set_compact(self, compact: bool) -> None:
        """Short windows: drop the hint; the line comes back to show a preview or an error."""
        if compact != self._compact:
            self._compact = compact
            self._show_preview()

    def _show_preview(self) -> None:
        if self._compact and self.preview.cget("text") == HINT:
            self.preview.pack_forget()
        else:
            self.preview.pack(fill="x", padx=SPACE["lg"], pady=(SPACE["sm"], 0))

    def _press(self) -> None:
        if self.entry.get().strip():
            self._submit()
        else:
            self.on_empty()

    def focus(self) -> None:
        self.entry.focus_set()

    def _update_preview(self, event=None):
        if event is not None and event.keysym == "Return":
            return
        text = self.entry.get().strip()
        self.preview.configure(text=self.on_preview(text) if text else HINT, text_color=C["secondary"])
        self._show_preview()

    def _submit(self, _event=None):
        text = self.entry.get().strip()
        if not text:
            return
        try:
            self.on_submit(text)
        except ValueError as exc:
            self.preview.configure(text=str(exc), text_color=PRIORITY_COLOURS["high"][1])
            self._show_preview()
            return
        self.entry.delete(0, "end")
        self._update_preview()
