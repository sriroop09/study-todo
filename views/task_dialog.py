"""Add / edit task popup with a calendar date picker."""
from datetime import datetime

import customtkinter as ctk

from config.theme import (BORDER, C, DATE_FMT, DIALOG, PRIORITIES, PRIORITY_COLOURS, SIZE, SPACE,
                          entry_style, font, input_style, menu_style,
                          segmented_style, text)
from views.components import AccentButton, Dialog, OutlineButton, Segmented, SquareCheck
from views.popup import DateField, Menu

NO_SUBJECT = "— none —"
REPEATS = {"Never": None, "Daily": "daily", "Weekly": "weekly"}
HOURS = [f"{h:02d}" for h in range(24)]
MINUTES = ["00", "15", "30", "45", "59"]


class TaskDialog(Dialog):
    """Calls on_save(dict): title, notes, category_id, priority, due_date, recurrence."""

    def __init__(self, master, categories, on_save, task=None, default_category_id=None):
        super().__init__(master, "Edit task" if task else "New task", DIALOG["task"])
        self.on_save = on_save
        self.cat_by_name = {c.name: c.id for c in categories}

        label_style = dict(anchor="w", **text("meta", "secondary"))
        gap = (0, SPACE["md"])
        body = ctk.CTkFrame(self, fg_color="transparent")
        body.pack(fill="both", expand=True, padx=SPACE["outer"], pady=SPACE["card"])

        buttons = ctk.CTkFrame(body, fg_color="transparent")
        buttons.pack(fill="x", side="bottom")
        AccentButton(buttons, "Save", self._save, width=SIZE["save_w"]).pack(side="right")
        OutlineButton(buttons, "Cancel", self.destroy, width=SIZE["cancel_w"]).pack(
            side="right", padx=SPACE["md"])

        ctk.CTkLabel(body, text="Edit task" if task else "New task",
                     **text("h2", "heading")).pack(anchor="w", pady=gap)

        ctk.CTkLabel(body, text="TITLE", **label_style).pack(fill="x")
        self.title_entry = ctk.CTkEntry(body, placeholder_text="e.g. OS assignment",
                                        **entry_style())
        self.title_entry.pack(fill="x", pady=gap)

        ctk.CTkLabel(body, text="NOTES", **label_style).pack(fill="x")
        self.notes_box = ctk.CTkTextbox(body, height=SIZE["notes_h"],
                                        border_width=BORDER["thick"], **input_style())
        self.notes_box.pack(fill="x", pady=gap)

        ctk.CTkLabel(body, text="SUBJECT", **label_style).pack(fill="x")
        self.subject = Menu(
            body, values=[NO_SUBJECT, *self.cat_by_name], **menu_style())
        self.subject.pack(fill="x", pady=gap)

        ctk.CTkLabel(body, text="PRIORITY", **label_style).pack(fill="x")
        self.priority = Segmented(
            body, values=[p.capitalize() for p in PRIORITIES], **segmented_style())
        self.priority.pack(fill="x", pady=gap)

        ctk.CTkLabel(body, text="DUE", **label_style).pack(fill="x")
        due_row = ctk.CTkFrame(body, fg_color="transparent")
        due_row.pack(fill="x", pady=gap)
        self.has_due = ctk.BooleanVar(value=True)
        self.due_check = SquareCheck(due_row, True, self._on_due_check, C["bg"])
        self.due_check.pack(side="left")
        self.date_entry = DateField(due_row, width=SIZE["date_w"])
        self.date_entry.pack(side="left", padx=SPACE["md"])
        time_style = menu_style(SIZE["time_w"])
        self.hour = Menu(due_row, values=HOURS, **time_style)
        self.hour.pack(side="left", padx=(SPACE["md"], SPACE["xs"]))
        ctk.CTkLabel(due_row, text=":", **text()).pack(side="left")
        self.minute = Menu(due_row, values=MINUTES, **time_style)
        self.minute.pack(side="left", padx=(SPACE["xs"], 0))

        ctk.CTkLabel(body, text="REPEAT", **label_style).pack(fill="x")
        self.repeat = Segmented(body, values=list(REPEATS), **segmented_style())
        self.repeat.pack(fill="x", pady=(0, SPACE["sm"]))

        self.error = ctk.CTkLabel(
            body, text="", font=font("meta"),
            text_color=PRIORITY_COLOURS["high"][1])
        self.error.pack(fill="x")

        self._load(task, categories, default_category_id)
        self.bind("<Return>", lambda e: self._save() if e.widget != self.notes_box._textbox else None)
        self.bind("<Escape>", lambda e: self.destroy())
        self.focus_first(self.title_entry)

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

    def _on_due_check(self):
        self.has_due.set(self.due_check.done)
        self._toggle_due()

    def _toggle_due(self):
        self.due_check.set_done(self.has_due.get())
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
