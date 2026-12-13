"""Glue between views and services: handles UI events and refreshes the view."""
import sqlite3
from collections import Counter
from datetime import date

import customtkinter as ctk

from services.exam_service import ExamService, countdown, days_left, urgency
from services.notifier import notify
from services.parser_service import parse
from services.reminder_service import ReminderService
from services.settings_service import SettingsService
from services.stats_service import StatsService
from services.task_service import TaskService
from services.timer_service import PomodoroTimer
from views.exams_view import ExamDialog
from views.subject_dialog import SubjectDialog
from views.task_dialog import TaskDialog

UNDO_LIMIT = 20
PAGES = ("exams", "stats", "settings")      # everything that isn't a task list
FIRST_CHECK_MS = 3000
CHECK_MS = 60_000


class AppController:
    def __init__(self, task_service: TaskService, exam_service: ExamService,
                 settings: SettingsService, stats: StatsService, reminders: ReminderService):
        self.tasks = task_service
        self.exams = exam_service
        self.settings = settings
        self.stats = stats
        self.reminders = reminders
        self._check_job = None
        self._seen = None           # (day, overdue ids) last drawn
        self.view = None            # MainWindow, attached after construction
        self.timer = None
        self.current_view = "all"
        self.subject_id = None      # sidebar filter
        self.search = ""
        self.sort = "due"
        self.selected_id = None     # task shown in the detail panel
        self._undo = []             # callables, newest last

    def attach(self, view) -> None:
        self.view = view
        self.timer = PomodoroTimer(view.after, view.after_cancel, on_log=self._log_focus,
                                   on_change=self._show_timer, on_phase_end=self._phase_ended,
                                   focus_min=self.settings.get("focus_min"),
                                   break_min=self.settings.get("break_min"))
        self.refresh()
        self._seen = self._time_state()
        self._check_job = view.after(FIRST_CHECK_MS, self._minute_check)

    def refresh(self) -> None:
        self.view.detail.flush()    # save pending notes before re-reading data
        categories = self.tasks.categories()
        self._update_sidebar()
        if self.current_view in PAGES:
            data = {"exams": lambda: [self._exam_cards(categories)],
                    "stats": lambda: [self.stats.summary()],
                    "settings": lambda: []}[self.current_view]()
            self.view.show_page(self.current_view, categories, self.subject_id, *data)
        else:
            tasks = self.tasks.query(self.current_view, self.subject_id, self.search, self.sort)
            self.view.show(
                self.current_view, tasks, categories, self.subject_id, self.search,
                self.tasks.today_progress(), self.tasks.subtask_counts(), self.selected_id,
                self.sort, self.stats.streak())
        self._show_detail()

    def _update_sidebar(self) -> None:
        """Read-only counts for the sidebar."""
        views = ("today", "upcoming", "all")
        lists = {view: [t for t in self.tasks.list_view(view) if not t.is_done] for view in views}
        counts = {view: len(tasks) for view, tasks in lists.items()}
        counts["completed"] = len(self.tasks.list_view("completed"))
        counts["exams"] = sum(days_left(e) >= 0 for e in self.exams.list())
        self.view.sidebar.set_summary(
            counts, Counter(t.category_id for t in lists["all"]), self.stats.streak())
        today = date.today().isoformat()
        self.view.summary.set_focus(
            sum(minutes for _, minutes in self.stats.repo.focus_by_subject(today)))
        exam = self.exams.next_exam()
        self.view.summary.set_exam((exam.title, days_left(exam)) if exam else None)

    def _show_detail(self) -> None:
        task = self.tasks.get(self.selected_id) if self.selected_id else None
        if task is None:
            self.selected_id = None
            self.view.detail.show(None)
        else:
            category = next((c for c in self.tasks.categories() if c.id == task.category_id), None)
            self.view.detail.show(task, category, self.tasks.subtasks(task.id))
        self._show_timer()
        self.view.detail.exams.set(
            (e.title, e.exam_date, days_left(e), urgency(days_left(e)))
            for e in self.exams.list() if days_left(e) >= 0)

    def close(self) -> None:
        self.view.detail.flush()
        self.timer.stop()           # keeps the focus minutes done so far
        if self._check_job:
            self.view.after_cancel(self._check_job)
        self.view.destroy()

    # ---------- navigation ----------
    def set_view(self, name: str) -> None:
        self.current_view = name
        self.refresh()

    def toggle_subject(self, cat_id: int) -> None:
        self.subject_id = None if self.subject_id == cat_id else cat_id
        if self.current_view in PAGES:
            self.current_view = "all"
        self.refresh()

    def set_search(self, text: str) -> None:
        if text != self.search:
            self.search = text
            self.refresh()

    def set_sort(self, sort: str) -> None:
        self.sort = sort
        self.refresh()

    def _ensure_task_page(self) -> None:
        if self.current_view in PAGES:
            self.set_view("all")

    def focus_quick_add(self) -> None:
        self._ensure_task_page()
        self.view.quick_add.focus()

    def focus_search(self) -> None:
        self._ensure_task_page()
        self.view.search_entry.focus_set()

    def select_task(self, task_id: int) -> None:
        self.view.focus_set()       # so Space / Delete act on the task, not a text field
        if task_id == self.selected_id:
            return
        self.view.detail.flush()
        self.selected_id = task_id
        self.view.task_list.set_selected(task_id)
        self._show_detail()

    # ---------- quick add ----------
    def preview_quick_add(self, text: str) -> str:
        parsed = parse(text)
        parts = [parsed.title or "(needs a title)"]
        if parsed.due_date:
            parts.append(f"📅 {parsed.due_date}")
        if parsed.subject:
            known = self.tasks.find_category(parsed.subject)
            parts.append(f"#{known.name}" if known else f"#{parsed.subject} (new subject)")
        if parsed.priority != "medium":
            parts.append(f"{parsed.priority} priority")
        if parsed.recurrence:
            parts.append(f"🔁 {parsed.recurrence}")
        return "  ·  ".join(parts)

    def quick_add(self, text: str) -> None:
        task = self.tasks.add_parsed(parse(text), default_category_id=self.subject_id)
        self.selected_id = task.id
        self.refresh()
        if task.id not in self.view.task_list.cards:
            self.view.toast.show(f"Added “{short(task.title)}” (not in this view)")

    # ---------- undo ----------
    def _offer_undo(self, message: str, action) -> None:
        self._undo.append(action)
        del self._undo[:-UNDO_LIMIT]
        self.view.toast.show(message, on_undo=self.undo)

    def undo(self) -> None:
        if not self._undo:
            return
        self.view.detail.flush()
        try:
            self._undo.pop()()
        except sqlite3.IntegrityError:
            self.view.toast.show("Sorry, that can no longer be undone")
        else:
            self.view.toast.hide()
        self.refresh()

    # ---------- subjects ----------
    def open_subject_dialog(self) -> None:
        SubjectDialog(self.view, on_save=self._add_subject)

    def _add_subject(self, name: str, colour: str) -> None:
        self.tasks.add_category(name, colour)
        self.refresh()

    def delete_subject(self, cat_id: int) -> None:
        cat = next((c for c in self.tasks.categories() if c.id == cat_id), None)
        if cat and self.view.confirm(
                "Delete subject", f"Delete “{cat.name}”?\nIts tasks are kept.", "Delete"):
            self.view.detail.flush()
            self.tasks.delete_category(cat_id)
            if self.subject_id == cat_id:
                self.subject_id = None
            self.refresh()

    # ---------- task actions ----------
    def open_add_dialog(self) -> None:
        TaskDialog(self.view, self.tasks.categories(), on_save=self._add,
                   default_category_id=self.subject_id)

    def open_edit_dialog(self, task_id: int) -> None:
        self.view.detail.flush()    # the dialog must start from the latest notes
        task = self.tasks.get(task_id)
        if task:
            TaskDialog(self.view, self.tasks.categories(),
                       on_save=lambda data: self._edit(task_id, data), task=task)

    def _add(self, data: dict) -> None:
        self.selected_id = self.tasks.add(**data).id
        self.refresh()

    def _edit(self, task_id: int, data: dict) -> None:
        self.tasks.edit(task_id, **data)
        self.refresh()

    def toggle_task(self, task_id: int) -> None:
        self.view.detail.flush()
        task = self.tasks.get(task_id)
        if task is None:
            return
        if task.is_done:
            self.tasks.toggle(task_id)
            self.refresh()
            return
        # saved first, so the change survives even if the animation is interrupted
        done = self.tasks.complete(task_id)
        message = "Nice! 🎉  Next one scheduled" if done.next_id else "Nice! 🎉"
        self._offer_undo(message, lambda: self.tasks.undo_complete(done))
        self.view.task_list.animate_completion(task_id, on_done=self.refresh)

    def delete_task(self, task_id: int) -> None:
        self.view.detail.flush()
        if self.tasks.get(task_id) is None:
            return
        deletion = self.tasks.delete(task_id)
        self._offer_undo(f"Deleted “{short(deletion.task.title)}”",
                         lambda: self.tasks.restore(deletion))
        self.refresh()

    def toggle_selected(self) -> None:
        if self.current_view not in PAGES and self.selected_id in self.view.task_list.cards:
            self.toggle_task(self.selected_id)

    def delete_selected(self) -> None:
        # only a card you can see can be deleted from the keyboard
        if self.current_view not in PAGES and self.selected_id in self.view.task_list.cards:
            self.delete_task(self.selected_id)

    # ---------- detail panel ----------
    def save_notes(self, task_id: int, notes: str) -> None:
        if self.tasks.get(task_id):
            self.tasks.set_notes(task_id, notes)

    def add_subtask(self, parent_id: int, title: str) -> None:
        self.tasks.add_subtask(parent_id, title)
        self.refresh()
        self.view.detail.focus_subtask_entry()

    def toggle_subtask(self, task_id: int) -> None:
        self.tasks.toggle(task_id)
        self.refresh()

    def delete_subtask(self, task_id: int) -> None:
        self.view.detail.flush()
        deletion = self.tasks.delete(task_id)
        self._offer_undo("Subtask deleted", lambda: self.tasks.restore(deletion))
        self.refresh()

    # ---------- Pomodoro ----------
    def toggle_timer(self) -> None:
        self.timer.toggle(self.selected_id)

    def stop_timer(self) -> None:
        self.timer.stop()
        if not self.view.typing():
            self.refresh()

    def set_timer_phase(self, phase: str) -> None:
        self.timer.set_phase(phase)

    def _show_timer(self) -> None:
        timer = self.timer
        task_id = self.selected_id if timer.state == "idle" else timer.task_id
        task = self.tasks.get(task_id) if task_id else None
        if timer.phase == "break":
            line = "Stretch and relax"
        elif task:
            subject = next((c.name for c in self.tasks.categories() if c.id == task.category_id),
                           None)
            line = f"on #{short(subject, 14)}" if subject else f"on {short(task.title, 18)}"
        else:
            line = "Ctrl+P to start"
        self.view.detail.pomodoro.update_timer(
            timer.remaining, timer.state, timer.phase, timer.length, line)

    def _log_focus(self, task_id, started_at: str, minutes: int) -> None:
        self.tasks.log_focus(task_id, started_at, minutes)

    def _phase_ended(self, phase: str) -> None:
        message = ("Focus session saved. Take a break ☕" if phase == "focus"
                   else "Break over. Ready for another round? 🍅")
        self._alert(message)
        self.view.toast.show(message)
        # redraw the focused-minutes total, but never pull the cursor out of a text field
        if not self.view.typing():
            self.refresh()

    # ---------- reminders ----------
    def _alert(self, message: str) -> None:
        if self.settings.get("sound"):
            self.view.bell()
        notify("Study To-Do", message)

    def _time_state(self) -> tuple:
        overdue = frozenset(t.id for t in self.tasks.list_view("all") if t.is_overdue())
        return date.today(), overdue

    def _minute_check(self) -> None:
        self._check_job = self.view.after(CHECK_MS, self._minute_check)
        if self.settings.get("reminders"):
            due = self.reminders.check(lead_min=self.settings.get("remind_before"))
            if due:
                message = self.reminders.message(due)
                self._alert(message)
                self.view.toast.show(f"⏰ {short(message, 70)}")
        # redraw when midnight passes or something becomes overdue, unless mid-typing
        state = self._time_state()
        if state != self._seen and not self.view.typing():
            self._seen = state
            self.refresh()

    # ---------- settings ----------
    def change_setting(self, key: str, value) -> None:
        self.settings.set(key, value)
        if key == "appearance":
            ctk.set_appearance_mode(value)
        elif key in ("focus_min", "break_min"):
            self.timer.set_lengths(self.settings.get("focus_min"), self.settings.get("break_min"))

    def test_notification(self) -> None:
        self._alert("Notifications are working 🌸")
        self.view.toast.show("Sent. Look for a popup near the clock")

    # ---------- exams ----------
    def _exam_cards(self, categories) -> list[dict]:
        by_id = {c.id: c for c in categories}
        return [dict(id=e.id, title=e.title, date=e.exam_date, subject=by_id.get(e.category_id),
                     countdown=countdown(days_left(e)), urgency=urgency(days_left(e)))
                for e in self.exams.list()]

    def open_exam_dialog(self) -> None:
        ExamDialog(self.view, self.tasks.categories(), on_save=self._add_exam)

    def _add_exam(self, title: str, exam_date: str, category_id) -> None:
        self.exams.add(title, exam_date, category_id)
        self.refresh()

    def delete_exam(self, exam_id: int) -> None:
        exam = self.exams.delete(exam_id)
        if exam:
            self._offer_undo(f"Deleted “{short(exam.title)}”", lambda: self.exams.restore(exam))
            self.refresh()


def short(text: str, limit: int = 32) -> str:
    return text if len(text) <= limit else text[:limit - 1] + "…"
