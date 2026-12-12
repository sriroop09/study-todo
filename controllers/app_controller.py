"""Glue between views and services: handles UI events and refreshes the view."""
from tkinter import messagebox

from services.task_service import TaskService
from views.subject_dialog import SubjectDialog
from views.task_dialog import TaskDialog


class AppController:
    def __init__(self, task_service: TaskService):
        self.tasks = task_service
        self.view = None            # MainWindow, attached after construction
        self.current_view = "all"
        self.subject_id = None      # sidebar filter
        self.search = ""
        self.sort = "due"
        self.selected_id = None     # task shown in the detail panel

    def attach(self, view) -> None:
        self.view = view
        self.refresh()

    def refresh(self) -> None:
        self.view.detail.flush()    # save pending notes before re-reading data
        tasks = self.tasks.query(self.current_view, self.subject_id, self.search, self.sort)
        self.view.show(
            self.current_view, tasks, self.tasks.categories(), self.subject_id, self.search,
            self.tasks.today_progress(), self.tasks.subtask_counts(), self.selected_id)
        self._show_detail()

    def _show_detail(self) -> None:
        task = self.tasks.get(self.selected_id) if self.selected_id else None
        if task is None:
            self.selected_id = None
            self.view.detail.show(None)
            return
        category = next((c for c in self.tasks.categories() if c.id == task.category_id), None)
        self.view.detail.show(task, category, self.tasks.subtasks(task.id))

    def close(self) -> None:
        self.view.detail.flush()
        self.view.destroy()

    # ---------- navigation ----------
    def set_view(self, name: str) -> None:
        self.current_view = name
        self.refresh()

    def toggle_subject(self, cat_id: int) -> None:
        self.subject_id = None if self.subject_id == cat_id else cat_id
        self.refresh()

    def set_search(self, text: str) -> None:
        if text != self.search:
            self.search = text
            self.refresh()

    def set_sort(self, sort: str) -> None:
        self.sort = sort
        self.refresh()

    def select_task(self, task_id: int) -> None:
        if task_id == self.selected_id:
            return
        self.view.detail.flush()
        self.selected_id = task_id
        self.view.task_list.set_selected(task_id)
        self._show_detail()

    # ---------- subjects ----------
    def open_subject_dialog(self) -> None:
        SubjectDialog(self.view, on_save=self._add_subject)

    def _add_subject(self, name: str, colour: str) -> None:
        self.tasks.add_category(name, colour)
        self.refresh()

    def delete_subject(self, cat_id: int) -> None:
        cat = next((c for c in self.tasks.categories() if c.id == cat_id), None)
        if cat and messagebox.askyesno(
                "Delete subject", f"Delete “{cat.name}”?\nIts tasks are kept.", parent=self.view):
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
        # saved first, so the change survives even if the animation is interrupted
        if self.tasks.toggle(task_id).is_done:
            self.view.task_list.animate_completion(task_id, on_done=self.refresh)
        else:
            self.refresh()

    def delete_task(self, task_id: int) -> None:
        task = self.tasks.get(task_id)
        # Day 3 replaces this confirm with an Undo toast
        if task and messagebox.askyesno("Delete task", f"Delete “{task.title}”?", parent=self.view):
            self.view.detail.flush()
            self.tasks.delete(task_id)
            self.refresh()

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
        self.tasks.delete(task_id)
        self.refresh()
