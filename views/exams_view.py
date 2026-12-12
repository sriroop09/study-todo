"""Exam countdown cards and the add-exam popup."""
from datetime import datetime

import customtkinter as ctk
from tkcalendar import DateEntry

from config.theme import C, FONT, INK, PAD, RADIUS, SIZES, font, resolve

NO_SUBJECT = "— none —"


class ExamsView(ctk.CTkFrame):
    def __init__(self, master, on_add, on_delete):
        super().__init__(master, fg_color="transparent")
        self.on_delete = on_delete
        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(1, weight=1)
        ctk.CTkLabel(self, text="Exams", font=font("title", "bold"), text_color=C["text"]).grid(
            row=0, column=0, sticky="w")
        ctk.CTkButton(self, text="＋  Add exam", height=38, corner_radius=RADIUS["button"],
                      fg_color=C["accent"], hover_color=C["accent_hover"], text_color="white",
                      font=font("body", "bold"), command=on_add).grid(row=0, column=1, sticky="e")
        self.rows = ctk.CTkScrollableFrame(self, fg_color="transparent",
                                           scrollbar_button_color=C["border"],
                                           scrollbar_button_hover_color=C["accent"])
        self.rows.grid(row=1, column=0, columnspan=2, sticky="nsew", pady=(PAD["lg"], 0))
        self.rows.grid_columnconfigure(0, weight=1)

    def render(self, cards) -> None:
        """cards: dicts with id, title, date, subject (Category|None), countdown, urgency."""
        for child in self.rows.winfo_children():
            child.destroy()
        if not cards:
            ctk.CTkLabel(self.rows, text="No exams added. Enjoy the calm 🌿", font=font("section"),
                         text_color=C["text_2"]).grid(row=0, column=0, pady=80)
        for i, data in enumerate(cards):
            self._card(data).grid(row=i, column=0, sticky="ew", padx=(0, PAD["sm"]), pady=PAD["xs"])

    def _card(self, data: dict) -> ctk.CTkFrame:
        past = data["urgency"] == "past"
        ink = C["text_2"] if past else INK
        card = ctk.CTkFrame(self.rows, corner_radius=RADIUS["card"],
                            fg_color=C["border"] if past else C[data["urgency"]])
        card.grid_columnconfigure(0, weight=1)
        ctk.CTkLabel(card, text=data["title"], font=font("section", "bold"), anchor="w",
                     text_color=ink, wraplength=300,
                     justify="left").grid(row=0, column=0, sticky="w", padx=PAD["lg"],
                                          pady=(PAD["md"], 0))
        date_text = f"{datetime.strptime(data['date'], '%Y-%m-%d'):%a, %d %b %Y}"
        if data["subject"]:
            date_text = f"#{data['subject'].name}  ·  {date_text}"
        ctk.CTkLabel(card, text=date_text, font=font("caption"), text_color=ink).grid(
            row=1, column=0, sticky="w", padx=PAD["lg"], pady=(0, PAD["md"]))
        ctk.CTkLabel(card, text=data["countdown"], font=font("section", "bold"),
                     text_color=ink).grid(
            row=0, column=1, rowspan=2, padx=PAD["md"])
        ctk.CTkButton(card, text="✕", width=28, height=28, fg_color="transparent",
                      hover_color=C["card"] if past else "#FFFFFF", text_color=ink,
                      command=lambda: self.on_delete(data["id"])).grid(
            row=0, column=2, rowspan=2, padx=(0, PAD["md"]))
        return card


class ExamDialog(ctk.CTkToplevel):
    """Calls on_save(title, "YYYY-MM-DD", category_id); shows a ValueError it raises."""

    def __init__(self, master, categories, on_save):
        super().__init__(master, fg_color=C["bg"])
        self.title("New exam")
        self.geometry("360x300")
        self.resizable(False, False)
        self.transient(master)
        self.on_save = on_save
        self.cat_by_name = {c.name: c.id for c in categories}

        body = ctk.CTkFrame(self, fg_color="transparent")
        body.pack(fill="both", expand=True, padx=PAD["xl"], pady=PAD["lg"])
        self.name_entry = ctk.CTkEntry(
            body, height=36, placeholder_text="e.g. DBMS Mid-sem", corner_radius=RADIUS["input"],
            border_color=C["border"], fg_color=C["card"], text_color=C["text"], font=font("body"))
        self.name_entry.pack(fill="x")
        self.subject = ctk.CTkOptionMenu(
            body, values=[NO_SUBJECT, *self.cat_by_name], fg_color=C["card"],
            button_color=C["accent"], button_hover_color=C["accent_hover"],
            text_color=C["text"], corner_radius=RADIUS["input"], font=font("body"))
        self.subject.pack(fill="x", pady=PAD["md"])
        self.date_entry = DateEntry(
            body, date_pattern="yyyy-mm-dd", font=(FONT, SIZES["body"]),
            background=resolve(C["accent"]), foreground="white",
            headersbackground=resolve(C["sidebar"]), headersforeground=resolve(C["text"]),
            selectbackground=resolve(C["accent_hover"]), borderwidth=0, firstweekday="monday")
        self.date_entry.pack(fill="x", ipady=3)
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

    def _save(self):
        try:
            self.on_save(self.name_entry.get(), f"{self.date_entry.get_date():%Y-%m-%d}",
                         self.cat_by_name.get(self.subject.get()))
        except ValueError as exc:
            self.error.configure(text=str(exc))
            return
        self.destroy()
