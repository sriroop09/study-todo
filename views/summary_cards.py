"""The three cards under the header: today's progress, focus time and the next exam."""
import customtkinter as ctk

from config.theme import C, SIZE, SPACE, font, pill, text
from views.animations import animate_value
from views.components import Card, ClampLabel, IconTile


class _Stat(Card):
    def __init__(self, master, icon, label, fill, edge, tile, label_colour, number_colour):
        super().__init__(master, radius="summary", width=0, fg_color=C[fill], border_color=C[edge],
                         padding=(SPACE["summary_y"], SPACE["summary_x"]))
        top = ctk.CTkFrame(self.body, fg_color="transparent")
        top.pack(fill="x")
        IconTile(top, icon, C[tile], fg=C[label_colour]).pack(side="left")
        ctk.CTkLabel(top, text=label, width=0, **text("card_label", label_colour)).pack(
            side="left", padx=(SPACE["md"], 0))
        self.number = ctk.CTkLabel(self.body, text="", anchor="w", **text("number", number_colour))
        self.number.pack(fill="x", pady=(SPACE["md"], 0))


class SummaryCards(ctk.CTkFrame):
    def __init__(self, master):
        super().__init__(master, fg_color="transparent")
        self.progress = _Stat(self, "📈", "Progress", "card", "card_border", "track",
                              "heading", "heading")
        self.focus = _Stat(self, "🍅", "Focus", "focus_bg", "focus_bg", "card",
                           "focus_text", "focus_number")
        self.exam = _Stat(self, "🎓", "Next exam", "exam_bg", "exam_bg", "card",
                          "exam_text", "exam_number")
        for i, card in enumerate((self.progress, self.focus, self.exam)):
            self.grid_columnconfigure(i * 2, weight=1, uniform="stats")
            card.grid(row=0, column=i * 2, sticky="nsew")
        for gap in (1, 3):
            self.grid_columnconfigure(gap, minsize=SPACE["main"])

        self.bar = ctk.CTkProgressBar(
            self.progress.body, height=SIZE["summary_bar_h"], width=0,
            corner_radius=pill(SIZE["summary_bar_h"]), fg_color=C["track"])
        self.bar.pack(fill="x", pady=(SPACE["md"], 0))
        self._ratio = 0.0
        self._set_bar(0.0)
        self.focus_line = ctk.CTkLabel(self.focus.body, text="focused today", anchor="w",
                                       height=SIZE["line_h"], **text("meta", "focus_text"))
        self.focus_line.pack(fill="x")
        self.exam_line = ClampLabel(self.exam.body, "", "meta", height=SIZE["line_h"],
                                    text_color=C["exam_text"])
        self.exam_line.pack(fill="x")
        self._compact = False

    def set_compact(self, compact: bool) -> None:
        """Short windows: tighter cards, a smaller number and no third line."""
        if compact == self._compact:
            return
        self._compact = compact
        for card, third in ((self.progress, self.bar), (self.focus, self.focus_line),
                            (self.exam, self.exam_line)):
            pad_y, pad_x = ((SPACE["compact"], SPACE["compact"]) if compact
                            else (SPACE["summary_y"], SPACE["summary_x"]))
            card.body.pack(fill="both", expand=True, padx=pad_x, pady=pad_y)
            card.number.configure(font=font("number_compact" if compact else "number"))
            if compact:
                third.pack_forget()
            else:
                third.pack(fill="x", pady=(SPACE["md"], 0) if third is self.bar else 0)

    def set_progress(self, done: int, total: int) -> None:
        self.progress.number.configure(text=f"{done}/{total}" if total else "—")
        ratio = done / total if total else 0.0
        if ratio or self._ratio:
            self.bar.configure(progress_color=C["accent"])
        animate_value(self._set_bar, self._ratio, ratio, widget=self.bar)

    def _set_bar(self, ratio: float) -> None:
        self._ratio = ratio
        self.bar.set(ratio)
        # CTk draws a dot even at zero, so hide the fill colour until there is progress
        if not ratio:
            self.bar.configure(progress_color=C["track"])

    def set_focus(self, minutes: int) -> None:
        hours, rest = divmod(minutes, 60)
        self.focus.number.configure(text=f"{hours}h {rest}m" if hours else f"{rest}m")

    def set_exam(self, exam) -> None:
        """exam: (title, days left) or None."""
        if not exam:
            self.exam.number.configure(text="—")
            self.exam_line.set_text("No exams added")
            return
        title, days = exam
        self.exam.number.configure(
            text="Today" if days == 0 else f"{days} day" + ("s" if days != 1 else ""))
        self.exam_line.set_text(title)
