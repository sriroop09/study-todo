"""Right panel: the selected task's notes (autosaved) and subtasks."""
from datetime import datetime

import customtkinter as ctk

from config.theme import C, PAD, RADIUS, font
from views.pomodoro_widget import PomodoroWidget
from views.task_card import format_due

AUTOSAVE_MS = 800


class DetailPanel(ctk.CTkFrame):
    def __init__(self, master, on_save_notes, on_add_subtask, on_toggle_subtask, on_delete_subtask,
                 on_timer_toggle, on_timer_stop):
        super().__init__(master, fg_color=C["card"], corner_radius=RADIUS["card"],
                         border_width=1, border_color=C["border"], width=280)
        self.grid_propagate(False)
        self.pack_propagate(False)
        self.on_save_notes = on_save_notes
        self.on_add_subtask = on_add_subtask
        self.on_toggle_subtask = on_toggle_subtask
        self.on_delete_subtask = on_delete_subtask
        self.task_id = None
        self.notes_box = None
        self.sub_entry = None
        self._saved_notes = ""
        self._save_job = None
        # packed first so it keeps its place however long the task details get
        self.pomodoro = PomodoroWidget(self, on_timer_toggle, on_timer_stop)
        self.pomodoro.pack(side="bottom", fill="x", padx=PAD["md"], pady=PAD["md"])
        self.content = ctk.CTkFrame(self, fg_color="transparent")
        self.content.pack(fill="both", expand=True, padx=2, pady=(2, 0))

    def show(self, task, category=None, subtasks=()) -> None:
        """Rebuild for `task` (None shows the placeholder). Call flush() before reading data."""
        draft = ""
        if task and task.id == self.task_id and self.sub_entry:
            draft = self.sub_entry.get()
        self._cancel_save()
        for child in self.content.winfo_children():
            child.destroy()
        self.notes_box = self.sub_entry = None
        self.task_id = task.id if task else None

        if not task:
            ctk.CTkLabel(self.content, text="Select a task\nto see details 🌷", font=font("body"),
                         text_color=C["text_2"], justify="center").place(
                relx=0.5, rely=0.5, anchor="center")
            return

        body = ctk.CTkFrame(self.content, fg_color="transparent")
        body.pack(fill="both", expand=True, padx=PAD["md"], pady=(PAD["md"], 0))
        heading = dict(font=font("caption", "bold"), text_color=C["text_2"], anchor="w")

        ctk.CTkLabel(body, text=task.title, font=font("section", "bold"), text_color=C["text"],
                     anchor="w", justify="left", wraplength=240).pack(fill="x")
        meta = [f"#{category.name}"] if category else []
        meta.append(f"{task.priority.capitalize()} priority")
        if task.recurrence:
            meta.append(f"🔁 {task.recurrence}")
        if task.actual_minutes:
            meta.append(f"🍅 {task.actual_minutes} min")
        ctk.CTkLabel(body, text=" · ".join(meta), font=font("caption"),
                     text_color=C["text_2"], anchor="w").pack(fill="x")
        if task.due_dt:
            ctk.CTkLabel(body, text=format_due(task.due_dt, datetime.now()),
                         font=font("caption"), anchor="w",
                         text_color=C["overdue_text"] if task.is_overdue() else C["text_2"]
                         ).pack(fill="x")

        ctk.CTkLabel(body, text="NOTES", **heading).pack(fill="x", pady=(PAD["md"], 2))
        self.notes_box = ctk.CTkTextbox(
            body, height=80, corner_radius=RADIUS["input"], border_width=1,
            border_color=C["border"], fg_color=C["bg"], text_color=C["text"],
            font=font("body"), wrap="word")
        self.notes_box.pack(fill="x")
        self.notes_box.insert("1.0", task.notes or "")
        self._saved_notes = self._notes_text()
        self.notes_box.bind("<KeyRelease>", self._schedule_save)
        self.notes_box.bind("<FocusOut>", lambda e: self.flush())

        done = sum(s.is_done for s in subtasks)
        title = f"SUBTASKS  {done}/{len(subtasks)}" if subtasks else "SUBTASKS"
        ctk.CTkLabel(body, text=title, **heading).pack(fill="x", pady=(PAD["md"], 2))

        # the entry is packed at the bottom first so a long list can't push it off screen
        self.sub_entry = ctk.CTkEntry(
            body, height=32, placeholder_text="＋ Add subtask, press Enter",
            corner_radius=RADIUS["input"], border_color=C["border"], fg_color=C["bg"],
            text_color=C["text"], font=font("body"))
        self.sub_entry.pack(side="bottom", fill="x", pady=(PAD["sm"], 0))
        if draft:
            self.sub_entry.insert(0, draft)
        self.sub_entry.bind("<Return>", lambda e: self._add_subtask())

        rows = ctk.CTkScrollableFrame(body, fg_color="transparent", height=40,
                                      scrollbar_button_color=C["border"],
                                      scrollbar_button_hover_color=C["accent"])
        rows.pack(fill="both", expand=True)
        rows.grid_columnconfigure(0, weight=1)
        for i, sub in enumerate(subtasks):
            box = ctk.CTkCheckBox(
                rows, text=sub.title, checkbox_width=18, checkbox_height=18, corner_radius=5,
                border_color=C["accent"], fg_color=C["accent"], hover_color=C["accent_hover"],
                text_color=C["text_done"] if sub.is_done else C["text"],
                font=font("body", overstrike=sub.is_done),
                command=lambda s=sub.id: self.on_toggle_subtask(s))
            if sub.is_done:
                box.select()
            box.grid(row=i, column=0, sticky="w", pady=3)
            ctk.CTkButton(rows, text="✕", width=24, height=22, fg_color="transparent",
                          hover_color=C["border"], text_color=C["text_2"],
                          command=lambda s=sub.id: self.on_delete_subtask(s)).grid(row=i, column=1)

    def focus_subtask_entry(self) -> None:
        if self.sub_entry:
            self.sub_entry.focus_set()

    def _add_subtask(self):
        title = self.sub_entry.get().strip()
        if title:
            self.sub_entry.delete(0, "end")
            self.on_add_subtask(self.task_id, title)

    # ---------- notes autosave ----------
    def _notes_text(self) -> str:
        return self.notes_box.get("1.0", "end").strip()

    def _schedule_save(self, _event=None):
        self._cancel_save()
        self._save_job = self.after(AUTOSAVE_MS, self.flush)

    def _cancel_save(self):
        if self._save_job:
            self.after_cancel(self._save_job)
            self._save_job = None

    def flush(self) -> None:
        """Save notes now, but only if they were actually changed here."""
        self._cancel_save()
        if self.notes_box and self.notes_box.winfo_exists():
            text = self._notes_text()
            if text != self._saved_notes:
                self._saved_notes = text
                self.on_save_notes(self.task_id, text)
