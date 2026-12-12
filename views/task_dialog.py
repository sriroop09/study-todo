"""Add / edit task popup with a calendar date picker."""
from datetime import datetime

import customtkinter as ctk
from tkcalendar import DateEntry

from config.theme import C, DATE_FMT, FONT, PAD, PRIORITIES, RADIUS, SIZES, font, resolve

NO_SUBJECT = "— none —"
REPEATS = {"Never": None, "Daily": "daily", "Weekly": "weekly"}
HOURS = [f"{h:02d}" for h in range(24)]
MINUTES = ["00", "15", "30", "45", "59"]


class TaskDialog(ctk.CTkToplevel):
    """Calls on_save(dict): title, notes, category_id, priority, due_date, recurrence."""

    def __init__(self, master, categories, on_save, task=None, default_category_id=None):
        super().__init__(master, fg_color=C["bg"])
        self.title("Edit task" if task else "New task")
        self.geometry("440x630")
        self.resizable(False, False)
        self.transient(master)
        self.on_save = on_save
        self.cat_by_name = {c.name: c.id for c in categories}

        entry_style = dict(corner_radius=RADIUS["input"], border_color=C["border"],
                           fg_color=C["card"], text_color=C["text"], font=font("body"))
        label_style = dict(font=font("caption", "bold"), text_color=C["text_2"], anchor="w")
        body = ctk.CTkFrame(self, fg_color="transparent")
        body.pack(fill="both", expand=True, padx=PAD["xl"], pady=PAD["lg"])

        ctk.CTkLabel(body, text="Edit task" if task else "New task",
                     font=font("title", "bold"), text_color=C["text"]).pack(anchor="w", pady=(0, PAD["md"]))

        ctk.CTkLabel(body, text="TITLE", **label_style).pack(fill="x")
        self.title_entry = ctk.CTkEntry(body, height=36, placeholder_text="e.g. OS assignment",
                                        **entry_style)
        self.title_entry.pack(fill="x", pady=(2, PAD["md"]))

        ctk.CTkLabel(body, text="NOTES", **label_style).pack(fill="x")
        self.notes_box = ctk.CTkTextbox(body, height=80, border_width=2, **entry_style)
        self.notes_box.pack(fill="x", pady=(2, PAD["md"]))

        ctk.CTkLabel(body, text="SUBJECT", **label_style).pack(fill="x")
        self.subject = ctk.CTkOptionMenu(
            body, values=[NO_SUBJECT, *self.cat_by_name], fg_color=C["card"],
            button_color=C["accent"], button_hover_color=C["accent_hover"],
            text_color=C["text"], corner_radius=RADIUS["input"], font=font("body"))
        self.subject.pack(fill="x", pady=(2, PAD["md"]))

        ctk.CTkLabel(body, text="PRIORITY", **label_style).pack(fill="x")
        self.priority = ctk.CTkSegmentedButton(
            body, values=[p.capitalize() for p in PRIORITIES], font=font("body"),
            selected_color=C["selected"], selected_hover_color=C["selected"],
            unselected_color=C["card"], unselected_hover_color=C["border"],
            text_color=C["text"], fg_color=C["border"])
        self.priority.pack(fill="x", pady=(2, PAD["md"]))

        ctk.CTkLabel(body, text="DUE", **label_style).pack(fill="x")
        due_row = ctk.CTkFrame(body, fg_color="transparent")
        due_row.pack(fill="x", pady=(2, PAD["md"]))
        self.has_due = ctk.BooleanVar(value=True)
        ctk.CTkCheckBox(due_row, text="", width=24, variable=self.has_due,
                        fg_color=C["accent"], hover_color=C["accent_hover"],
                        border_color=C["accent"], command=self._toggle_due).pack(side="left")
        self.date_entry = DateEntry(
            due_row, date_pattern="yyyy-mm-dd", width=11, font=(FONT, SIZES["body"]),
            background=resolve(C["accent"]), foreground="white",
            headersbackground=resolve(C["sidebar"]), headersforeground=resolve(C["text"]),
            selectbackground=resolve(C["accent_hover"]), borderwidth=0, firstweekday="monday")
        self.date_entry.pack(side="left", padx=PAD["sm"], ipady=3)
        menu_style = dict(width=64, fg_color=C["card"], button_color=C["accent"],
                          button_hover_color=C["accent_hover"], text_color=C["text"],
                          corner_radius=RADIUS["input"], font=font("body"))
        self.hour = ctk.CTkOptionMenu(due_row, values=HOURS, **menu_style)
        self.hour.pack(side="left", padx=(PAD["sm"], 2))
        ctk.CTkLabel(due_row, text=":", text_color=C["text"]).pack(side="left")
        self.minute = ctk.CTkOptionMenu(due_row, values=MINUTES, **menu_style)
        self.minute.pack(side="left", padx=(2, 0))

        ctk.CTkLabel(body, text="REPEAT", **label_style).pack(fill="x")
        self.repeat = ctk.CTkSegmentedButton(
            body, values=list(REPEATS), font=font("body"),
            selected_color=C["selected"], selected_hover_color=C["selected"],
            unselected_color=C["card"], unselected_hover_color=C["border"],
            text_color=C["text"], fg_color=C["border"])
        self.repeat.pack(fill="x", pady=(2, PAD["xs"]))

        self.error = ctk.CTkLabel(body, text="", text_color=C["overdue_text"], font=font("caption"))
        self.error.pack(fill="x")

        buttons = ctk.CTkFrame(body, fg_color="transparent")
        buttons.pack(fill="x", side="bottom")
        ctk.CTkButton(buttons, text="Save", width=110, height=36, corner_radius=RADIUS["button"],
                      fg_color=C["accent"], hover_color=C["accent_hover"], text_color="white",
                      font=font("body", "bold"), command=self._save).pack(side="right")
        ctk.CTkButton(buttons, text="Cancel", width=90, height=36, corner_radius=RADIUS["button"],
                      fg_color="transparent", hover_color=C["border"], text_color=C["text_2"],
                      font=font("body"), command=self.destroy).pack(side="right", padx=PAD["sm"])

        self._load(task, categories, default_category_id)
        self.bind("<Return>", lambda e: self._save() if e.widget != self.notes_box._textbox else None)
        self.bind("<Escape>", lambda e: self.destroy())
        # CTkToplevel can open behind the main window on Windows; lift + grab after it maps
        self.after(150, self._focus)

    def _focus(self):
        self.lift()
        self.grab_set()
        self.title_entry.focus_set()

    def _load(self, task, categories, default_category_id):
        name_by_id = {c.id: c.name for c in categories}
        if task:
            self.title_entry.insert(0, task.title)
            self.notes_box.insert("1.0", task.notes or "")
            self.subject.set(name_by_id.get(task.category_id, NO_SUBJECT))
            self.priority.set(task.priority.capitalize())
            if task.due_dt:
                self.date_entry.set_date(task.due_dt.date())
                self.hour.set(f"{task.due_dt.hour:02d}")
                self.minute.set(f"{task.due_dt.minute:02d}")
            else:
                self.has_due.set(False)
        else:
            self.subject.set(name_by_id.get(default_category_id, NO_SUBJECT))
            self.priority.set("Medium")
            self.date_entry.set_date(datetime.now().date())
            self.hour.set("23")
            self.minute.set("59")
        self._toggle_due()
        current = task.recurrence if task else None
        self.repeat.set(next(label for label, value in REPEATS.items() if value == current))

    def _toggle_due(self):
        state = "normal" if self.has_due.get() else "disabled"
        self.date_entry.configure(state=state)
        self.hour.configure(state=state)
        self.minute.configure(state=state)

    def _save(self):
        due = None
        if self.has_due.get():
            due = f"{self.date_entry.get_date():%Y-%m-%d} {self.hour.get()}:{self.minute.get()}"
            datetime.strptime(due, DATE_FMT)
        data = dict(
            title=self.title_entry.get().strip(),
            notes=self.notes_box.get("1.0", "end").strip(),
            category_id=self.cat_by_name.get(self.subject.get()),
            priority=self.priority.get().lower(),
            due_date=due,
            recurrence=REPEATS[self.repeat.get()],
        )
        if not data["title"]:
            self.error.configure(text="Please give the task a title 🙂")
            self.title_entry.focus_set()
            return
        try:
            self.on_save(data)
        except ValueError as exc:
            self.error.configure(text=str(exc))
            return
        self.destroy()
