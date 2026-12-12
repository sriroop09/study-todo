"""Glue between views and services: handles UI events and refreshes the view."""
from tkinter import messagebox

from services.task_service import TaskService
from views.task_dialog import TaskDialog


class AppController:
    def __init__(self, task_service: TaskService):
        self.tasks = task_service
        self.view = None            # MainWindow, attached after construction
        self.current_view = "all"

    def attach(self, view) -> None:
        self.view = view
        self.refresh()

    def refresh(self) -> None:
        tasks = self.tasks.list_view(self.current_view)
        self.view.show(self.current_view, tasks, self.tasks.categories())

    # ---------- navigation ----------
    def set_view(self, name: str) -> None:
        self.current_view = name
        self.refresh()

    # ---------- task actions ----------
    def open_add_dialog(self) -> None:
        TaskDialog(self.view, self.tasks.categories(), on_save=self._add)

    def open_edit_dialog(self, task_id: int) -> None:
        task = self.tasks.get(task_id)
        if task:
            TaskDialog(self.view, self.tasks.categories(),
                       on_save=lambda data: self._edit(task_id, data), task=task)

    def _add(self, data: dict) -> None:
        self.tasks.add(**data)
        self.refresh()

    def _edit(self, task_id: int, data: dict) -> None:
        self.tasks.edit(task_id, **data)
        self.refresh()

    def toggle_task(self, task_id: int) -> None:
        self.tasks.toggle(task_id)
        self.refresh()

    def delete_task(self, task_id: int) -> None:
        task = self.tasks.get(task_id)
        # Day 3 replaces this confirm with an Undo toast
        if task and messagebox.askyesno("Delete task", f"Delete “{task.title}”?", parent=self.view):
            self.tasks.delete(task_id)
            self.refresh()
