"""Right column: three stacked cards (task details, focus timer, exam countdown)."""
from datetime import datetime

import customtkinter as ctk

from config.theme import (C, PRIORITY_COLOURS, RADIUS, SIZE, SPACE, entry_style, font, icon_button,
                          pill, scroll_style, subject_style, text)
from views.animations import animate_value, fade_color
from views.components import (Button, Card, ClampLabel, CompactScroll, Pill, SquareCheck,
                              make_clickable)
from views.exam_countdown import ExamCountdown
from views.pomodoro_widget import PomodoroWidget
from views.task_card import due_text

AUTOSAVE_MS = 800


class _SubtaskRow(ctk.CTkFrame):
    def __init__(self, master, sub, on_toggle, on_delete):
        super().__init__(master, height=SIZE["sub_row_h"], corner_radius=RADIUS["sub_row"],
                         fg_color=C["soft"])
        self.pack_propagate(False)
        self.title, self.done = sub.title, None
        self.check = SquareCheck(self, sub.is_done, lambda: on_toggle(sub.id), C["soft"])
        self.check.pack(side="left", padx=(SPACE["lg"], SPACE["md"]))
        Button(self, text="✕", width=SIZE["icon_sm_w"], command=lambda: on_delete(sub.id),
                      **icon_button("meta")).pack(side="right", padx=SPACE["md"])
        self.label = ClampLabel(self, sub.title, "note")
        self.label.pack(side="left", fill="x", expand=True)
        self.set_done(sub.is_done)
        make_clickable(self, lambda: on_toggle(sub.id), lambda: self._shade(C["selected_bg"]),
                       lambda: self._shade(C["soft"]), skip=(ctk.CTkButton, SquareCheck))

    def _shade(self, colour) -> None:
        fade_color(self, C["soft"] if colour == C["selected_bg"] else C["selected_bg"], colour,
                   on_step=self.check.set_background)

    def set_done(self, done: bool) -> None:
        if done == self.done:
            return
        self.done = done
        self.check.set_done(done)
        self.label.configure(text_color=C["muted"] if done else C["body"],
                             font=font("note", overstrike=done))


class TaskDetails(Card):
    """Built once and updated in place, so a refresh only touches what changed."""

    def __init__(self, master, on_save_notes, on_add_subtask, on_toggle_subtask,
                 on_delete_subtask):
        super().__init__(master)
        self.on_save_notes = on_save_notes
        self.on_add_subtask = on_add_subtask
        self.on_toggle_subtask = on_toggle_subtask
        self.on_delete_subtask = on_delete_subtask
        self.task_id = None
        self._saved_notes = ""
        self._save_job = None
        self._pills = None
        self._rows: dict[int, _SubtaskRow] = {}
        self._ratio = 0.0

        self.placeholder = ctk.CTkLabel(self.body, text="Select a task\nto see details 🌷",
                                        justify="center", height=SIZE["empty_h"],
                                        **text("body", "secondary"))
        self.content = ctk.CTkFrame(self.body, fg_color="transparent")

        self.pill_row = ctk.CTkFrame(self.content, fg_color="transparent",
                                     height=SIZE["pill_h"])
        self.pill_row.pack(fill="x")
        self.title = ClampLabel(self.content, "", "task_title", lines=3,
                                text_color=C["heading"])
        self.title.pack(fill="x", pady=(SPACE["md"], 0))
        self.due = ctk.CTkLabel(self.content, text="", anchor="w", justify="left",
                                wraplength=SIZE["wrap_detail"], font=font("meta_lg"))
        self.due.pack(fill="x", pady=(SPACE["sm"], 0))

        self.notes_box = ctk.CTkTextbox(
            self.content, height=SIZE["notes_h"], wrap="word", border_width=0,
            corner_radius=RADIUS["input"], fg_color=C["soft"], text_color=C["note"],
            font=font("note"), spacing2=SPACE["sm"], spacing3=SPACE["sm"])
        self.notes_box.pack(fill="x", pady=(SPACE["lg"], 0))
        self.notes_box.bind("<KeyRelease>", self._schedule_save)
        self.notes_box.bind("<FocusOut>", lambda e: self.flush())

        head = ctk.CTkFrame(self.content, fg_color="transparent")
        head.pack(fill="x", pady=(SPACE["xl"], 0))
        ctk.CTkLabel(head, text="SUBTASKS", height=SIZE["line_h"],
                     **text("pill", "secondary")).pack(side="left")
        self.count = ctk.CTkLabel(head, text="", height=SIZE["line_h"],
                                  **text("pill", "secondary"))
        self.count.pack(side="right")
        self.bar = ctk.CTkProgressBar(
            self.content, height=SIZE["sub_bar_h"], corner_radius=pill(SIZE["sub_bar_h"]),
            fg_color=C["track"], progress_color=C["track"])
        self.bar.pack(fill="x", pady=(SPACE["md"], SPACE["md"]))
        self.bar.set(0)
        self.rows = ctk.CTkFrame(self.content, fg_color="transparent", height=SIZE["chip_row_h"])
        self.rows.pack(fill="x")
        self.sub_entry = ctk.CTkEntry(
            self.content, placeholder_text="＋ Add subtask, press Enter", **entry_style("soft"))
        self.sub_entry.pack(fill="x", pady=(SPACE["md"], 0))
        self.sub_entry.bind("<Return>", lambda e: self._add_subtask())

    def show(self, task, category=None, subtasks=()) -> None:
        """Update for `task` (None shows the placeholder). Call flush() before reading data."""
        self._cancel_save()
        if not task:
            self.task_id = None
            self.content.pack_forget()
            self.placeholder.pack(fill="x")
            return
        switched = task.id != self.task_id
        self.task_id = task.id
        self.placeholder.pack_forget()
        self.content.pack(fill="x")

        self._show_pills(task, category)
        self.title.set_text(task.title)
        self._show_due(task)

        notes = (task.notes or "").strip()
        if switched or notes != self._saved_notes:
            self.notes_box.delete("1.0", "end")
            self.notes_box.insert("1.0", task.notes or "")
            self._saved_notes = self._notes_text()
        if switched and self.sub_entry.get():
            self.sub_entry.delete(0, "end")
        self._show_subtasks(subtasks, animate=not switched)

    def _show_pills(self, task, category) -> None:
        look = (category and (category.name, category.colour), task.priority)
        if look == self._pills:
            return
        self._pills = look
        for child in self.pill_row.winfo_children():
            child.destroy()
        if category:
            fill, ink, _dot = subject_style(category.name, category.colour)
            Pill(self.pill_row, f"#{category.name}", fill, ink).pack(side="left")
        Pill(self.pill_row, task.priority.capitalize(),
             *PRIORITY_COLOURS[task.priority]).pack(side="right")

    def _show_due(self, task) -> None:
        due = f"📅 Due {due_text(task.due_dt, datetime.now())}" if task.due_dt else "No due date"
        parts = []      # repeat and focus time get a line of their own
        if task.recurrence:
            parts.append(f"🔁 {task.recurrence}")
        if task.actual_minutes:
            parts.append(f"🍅 {task.actual_minutes} min")
        late = PRIORITY_COLOURS["high"][1]
        self.due.configure(text="\n".join([due, " · ".join(parts)]) if parts else due,
                           text_color=late if task.is_overdue() else C["secondary"])

    def _show_subtasks(self, subtasks, animate: bool) -> None:
        wanted = {s.id: s for s in subtasks}
        for sub_id, row in list(self._rows.items()):
            if sub_id not in wanted or wanted[sub_id].title != row.title:
                row.destroy()
                del self._rows[sub_id]
        for sub in subtasks:
            if sub.id not in self._rows:
                self._rows[sub.id] = _SubtaskRow(self.rows, sub, self.on_toggle_subtask,
                                                 self.on_delete_subtask)
            self._rows[sub.id].set_done(sub.is_done)
        order = [self._rows[s.id] for s in subtasks]
        if order != self.rows.pack_slaves():
            for row in order:
                row.pack_forget()
                row.pack(fill="x", pady=SPACE["sm"])

        done = sum(s.is_done for s in subtasks)
        self.count.configure(text=f"{done}/{len(subtasks)}" if subtasks else "")
        ratio = done / len(subtasks) if subtasks else 0.0
        # CTk draws a dot even at zero, so hide the fill colour until there is progress
        self.bar.configure(progress_color=C["accent"] if ratio or self._ratio else C["track"])
        if animate:
            animate_value(self._set_bar, self._ratio, ratio, widget=self.bar)
        else:
            self._set_bar(ratio)
        if not ratio and not animate:
            self.bar.configure(progress_color=C["track"])

    def _set_bar(self, ratio: float) -> None:
        self._ratio = ratio
        self.bar.set(ratio)
        if not ratio:
            self.bar.configure(progress_color=C["track"])

    def focus_subtask_entry(self) -> None:
        if self.task_id:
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
        if self.task_id:
            text = self._notes_text()
            if text != self._saved_notes:
                self._saved_notes = text
                self.on_save_notes(self.task_id, text)


class DetailPanel(ctk.CTkFrame):
    def __init__(self, master, on_save_notes, on_add_subtask, on_toggle_subtask, on_delete_subtask,
                 on_timer_toggle, on_timer_stop, on_timer_phase):
        super().__init__(master, width=SIZE["detail_w"] + SIZE["gutter"], fg_color="transparent")
        self.grid_propagate(False)
        self.pack_propagate(False)
        column = CompactScroll(self, **scroll_style())
        column.pack(fill="both", expand=True)
        self.details = TaskDetails(column, on_save_notes, on_add_subtask, on_toggle_subtask,
                                   on_delete_subtask)
        self.pomodoro = PomodoroWidget(column, on_timer_toggle, on_timer_stop, on_timer_phase)
        self.exams = ExamCountdown(column)
        for i, card in enumerate((self.details, self.pomodoro, self.exams)):
            card.pack(fill="x", padx=(0, SPACE["sm"]), pady=(SPACE["section"] if i else 0, 0))

    def show(self, task, category=None, subtasks=()) -> None:
        self.details.show(task, category, subtasks)

    def flush(self) -> None:
        self.details.flush()

    def focus_subtask_entry(self) -> None:
        self.details.focus_subtask_entry()
