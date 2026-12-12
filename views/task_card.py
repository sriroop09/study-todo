"""Reusable task card: priority stripe, checkbox, title, due date, subject chip, actions."""
from datetime import datetime

import customtkinter as ctk

from config.theme import C, PAD, RADIUS, font


def format_due(due: datetime, now: datetime) -> str:
    delta = (due.date() - now.date()).days
    time = due.strftime("%I:%M %p").lstrip("0")
    if delta == 0:
        return f"⏰ Today {time}"
    if delta == 1:
        return f"⏰ Tomorrow {time}"
    if delta == -1:
        return f"⚠ Yesterday {time}"
    if 1 < delta < 7:
        return f"📅 {due.strftime('%a')} {time}"
    return f"📅 {due.strftime('%d %b')} {time}"


class TaskCard(ctk.CTkFrame):
    def __init__(self, master, task, category, on_toggle, on_edit, on_delete):
        overdue = task.is_overdue()
        bg = C["overdue_bg"] if overdue else C["card"]
        super().__init__(master, fg_color=bg, corner_radius=RADIUS["card"],
                         border_width=1, border_color=C["border"])
        self.task = task
        self.grid_columnconfigure(2, weight=1)

        # priority stripe
        ctk.CTkFrame(self, width=6, height=10, corner_radius=3, fg_color=C[task.priority]).grid(
            row=0, column=0, rowspan=2, sticky="ns", padx=(PAD["sm"], 0), pady=PAD["sm"])

        # checkbox
        self.check = ctk.CTkCheckBox(
            self, text="", width=24, checkbox_width=22, checkbox_height=22,
            corner_radius=6, border_color=C["accent"], fg_color=C["accent"],
            hover_color=C["accent_hover"], command=lambda: on_toggle(task.id))
        if task.is_done:
            self.check.select()
        self.check.grid(row=0, column=1, rowspan=2, padx=(PAD["md"], PAD["xs"]))

        # title
        ctk.CTkLabel(
            self, text=task.title, anchor="w", justify="left",
            font=font("body", "bold", overstrike=task.is_done),
            text_color=C["text_done"] if task.is_done else C["text"]
        ).grid(row=0, column=2, sticky="ew", pady=(PAD["md"], 0))

        # meta row: subject chip
        meta = ctk.CTkFrame(self, fg_color="transparent", height=4)
        meta.grid(row=1, column=2, sticky="w", pady=(2, PAD["md"]))
        if category:
            ctk.CTkLabel(meta, text=f"#{category.name}", fg_color=category.colour,
                         corner_radius=8, text_color=C["text"], font=font("caption"),
                         height=20, padx=PAD["sm"]).pack(side="left", padx=(0, PAD["sm"]))
        if task.notes:
            ctk.CTkLabel(meta, text="📝", font=font("caption"),
                         text_color=C["text_2"]).pack(side="left")

        # due label
        if task.due_dt:
            colour = C["overdue_text"] if overdue else (C["text_done"] if task.is_done else C["text_2"])
            ctk.CTkLabel(self, text=format_due(task.due_dt, datetime.now()),
                         font=font("caption"), text_color=colour).grid(
                row=0, column=3, sticky="e", padx=PAD["md"], pady=(PAD["md"], 0))

        # actions
        actions = ctk.CTkFrame(self, fg_color="transparent")
        actions.grid(row=1, column=3, sticky="e", padx=PAD["sm"], pady=(0, PAD["sm"]))
        for icon, cb in (("✏️", on_edit), ("🗑️", on_delete)):
            ctk.CTkButton(actions, text=icon, width=30, height=26, corner_radius=RADIUS["button"],
                          fg_color="transparent", hover_color=C["border"], text_color=C["text_2"],
                          command=lambda f=cb: f(task.id)).pack(side="left", padx=1)
