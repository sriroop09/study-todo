"""Card listing the upcoming exams with the days left to each."""
from datetime import datetime

import customtkinter as ctk

from config.theme import C, PRIORITY_COLOURS, RADIUS, SIZE, SPACE, font, text
from views.components import Card, ClampLabel

SHOWN = 4


class ExamCountdown(Card):
    def __init__(self, master):
        super().__init__(master)
        ctk.CTkLabel(self.body, text="Exam countdown", anchor="w",
                     **text("button", "heading")).pack(fill="x")
        self.rows = ctk.CTkFrame(self.body, fg_color="transparent", height=SIZE["chip_row_h"])
        self.rows.pack(fill="x", pady=(SPACE["md"], 0))
        self._shown = None

    def set(self, exams) -> None:
        """exams: (title, "YYYY-MM-DD", days left, urgency), soonest first."""
        exams = list(exams)
        if exams == self._shown:        # nothing changed, so leave the widgets alone
            return
        self._shown = exams
        for child in self.rows.winfo_children():
            child.destroy()
        if not exams:
            ctk.CTkLabel(self.rows, text="No exams coming up 🌿", anchor="w",
                         **text("meta", "secondary")).pack(fill="x")
        for title, date, days, urgency in exams[:SHOWN]:
            self._row(title, date, days, urgency)
        if len(exams) > SHOWN:
            ctk.CTkLabel(self.rows, text=f"+ {len(exams) - SHOWN} more on the Exams page",
                         anchor="w", **text("meta", "secondary")).pack(fill="x")

    def _row(self, title: str, date: str, days: int, urgency: str) -> None:
        row = ctk.CTkFrame(self.rows, fg_color="transparent")
        row.pack(fill="x", pady=SPACE["sm"])
        fill, ink = PRIORITY_COLOURS[urgency]
        badge = ctk.CTkFrame(row, width=SIZE["badge"], height=SIZE["badge"],
                             corner_radius=RADIUS["badge"], fg_color=fill)
        badge.pack(side="left")
        ctk.CTkLabel(badge, text=str(days), text_color=ink, font=font("days"), width=0,
                     height=SIZE["days_h"]).place(relx=0.5, rely=0.4, anchor="center")
        ctk.CTkLabel(badge, text="day" if days == 1 else "days", text_color=ink,
                     font=font("days_unit"), width=0, height=SIZE["unit_h"]).place(
            relx=0.5, rely=0.73, anchor="center")
        words = ctk.CTkFrame(row, fg_color="transparent")
        words.pack(side="left", fill="x", expand=True, padx=(SPACE["lg"], 0))
        ClampLabel(words, title, "exam_name", height=SIZE["title_h"],
                   text_color=C["heading"]).pack(fill="x")
        ctk.CTkLabel(words, text=f"{datetime.strptime(date, '%Y-%m-%d'):%a, %d %b}", anchor="w",
                     height=SIZE["line_h"], **text("meta", "secondary")).pack(anchor="w")
