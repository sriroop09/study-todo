"""Exam countdown cards and the add-exam popup."""
from datetime import datetime

import customtkinter as ctk

from config.theme import (C, DIALOG, PRIORITY_COLOURS, SIZE, SPACE, entry_style,
                          font, icon_button, menu_style, scroll_style, text)
from views.components import (AccentButton, Button, Card, ClampLabel, CompactScroll, Dialog,
                              IconTile, OutlineButton)
from views.popup import DateField, Menu

NO_SUBJECT = "— none —"


class ExamsView(ctk.CTkFrame):
    def __init__(self, master, on_add, on_delete):
        super().__init__(master, fg_color="transparent")
        self.on_delete = on_delete
        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(1, weight=1)
        ctk.CTkLabel(self, text="Exams", **text("h1", "heading")).grid(
            row=0, column=0, sticky="w")
        AccentButton(self, "＋  Add exam", on_add).grid(
            row=0, column=1, sticky="e", padx=(0, SIZE["gutter"]))
        self.rows = CompactScroll(self, **scroll_style())
        self.rows.grid(row=1, column=0, columnspan=2, sticky="nsew", pady=(SPACE["section"], 0))
        self.rows.grid_columnconfigure(0, weight=1)

    def render(self, cards) -> None:
        """cards: dicts with id, title, date, subject (Category|None), countdown, urgency."""
        for child in self.rows.winfo_children():
            child.destroy()
        if not cards:
            ctk.CTkLabel(self.rows, text="No exams added. Enjoy the calm 🌿",
                         **text("h2", "secondary")).grid(row=0, column=0, pady=SIZE["empty_pad"])
        for i, data in enumerate(cards):
            self._card(data).grid(row=i, column=0, sticky="ew", padx=(0, SPACE["sm"]),
                                  pady=SPACE["list"] // 2)

    def _card(self, data: dict) -> Card:
        past = data["urgency"] == "past"
        fill, ink = (C["track"], C["secondary"]) if past else PRIORITY_COLOURS[data["urgency"]]
        card = Card(self.rows, fg_color=fill, border_color=fill)
        body = card.body
        body.grid_columnconfigure(1, weight=1)
        IconTile(body, "🎓", C["card"], fg=ink).grid(
            row=0, column=0, rowspan=2, padx=(0, SPACE["lg"]))
        ClampLabel(body, data["title"], "h2", lines=2, text_color=ink).grid(
            row=0, column=1, sticky="ew")
        date_text = f"{datetime.strptime(data['date'], '%Y-%m-%d'):%a, %d %b %Y}"
        if data["subject"]:
            date_text = f"#{data['subject'].name}  ·  {date_text}"
        ctk.CTkLabel(body, text=date_text, font=font("meta"), text_color=ink).grid(
            row=1, column=1, sticky="w")
        ctk.CTkLabel(body, text=data["countdown"], font=font("number"),
                     text_color=ink).grid(row=0, column=2, rowspan=2, padx=SPACE["lg"])
        style = icon_button("meta", hover="card")
        style["text_color"] = ink
        if not past:
            style["hover_color"] = C["card"]
        Button(body, text="✕", width=SIZE["icon_sm_w"],
                      command=lambda: self.on_delete(data["id"]), **style).grid(
            row=0, column=3, rowspan=2)
        return card


class ExamDialog(Dialog):
    """Calls on_save(title, "YYYY-MM-DD", category_id); shows a ValueError it raises."""

    def __init__(self, master, categories, on_save):
        super().__init__(master, "New exam", DIALOG["exam"])
        self.on_save = on_save
        self.cat_by_name = {c.name: c.id for c in categories}

        body = ctk.CTkFrame(self, fg_color="transparent")
        body.pack(fill="both", expand=True, padx=SPACE["outer"], pady=SPACE["card"])
        self.name_entry = ctk.CTkEntry(
            body, placeholder_text="e.g. DBMS Mid-sem", **entry_style())
        self.name_entry.pack(fill="x")
        self.subject = Menu(
            body, values=[NO_SUBJECT, *self.cat_by_name], **menu_style())
        self.subject.pack(fill="x", pady=SPACE["lg"])
        self.date_entry = DateField(body)
        self.date_entry.set_date(datetime.now().date())
        self.date_entry.pack(fill="x")
        self.error = ctk.CTkLabel(body, text="", font=font("meta"),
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

    def _save(self):
        try:
            self.on_save(self.name_entry.get(), f"{self.date_entry.get_date():%Y-%m-%d}",
                         self.cat_by_name.get(self.subject.get()))
        except ValueError as exc:
            self.error.configure(text=str(exc))
            return
        self.destroy()
