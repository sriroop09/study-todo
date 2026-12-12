"""Business logic for tasks and categories. Testable without the UI."""
import sqlite3
from datetime import datetime, timedelta
from typing import Optional

from config.theme import DATE_FMT, PRIORITIES
from database.models import Category, Task
from database.repository import Repository

VIEWS = ("today", "upcoming", "all", "completed")
SORTS = ("due", "priority", "created")


class TaskService:
    def __init__(self, repo: Repository):
        self.repo = repo

    # ---------- validation ----------
    @staticmethod
    def _clean(title: str, priority: str, due_date: Optional[str]) -> tuple[str, str, Optional[str]]:
        title = (title or "").strip()
        if not title:
            raise ValueError("Title cannot be empty")
        if priority not in PRIORITIES:
            raise ValueError(f"Priority must be one of {PRIORITIES}")
        if due_date:
            datetime.strptime(due_date, DATE_FMT)  # raises ValueError if malformed
        return title, priority, due_date or None

    # ---------- task CRUD ----------
    def add(self, title: str, notes: str = "", category_id: Optional[int] = None,
            priority: str = "medium", due_date: Optional[str] = None) -> Task:
        title, priority, due_date = self._clean(title, priority, due_date)
        task = Task(title=title, notes=notes or None, category_id=category_id,
                    priority=priority, due_date=due_date)
        task.id = self.repo.add_task(task)
        return self.repo.get_task(task.id)

    def edit(self, task_id: int, **changes) -> Task:
        task = self._require(task_id)
        for key, value in changes.items():
            if not hasattr(task, key) or key in ("id", "created_at"):
                raise ValueError(f"Cannot edit field {key!r}")
            setattr(task, key, value)
        task.title, task.priority, task.due_date = self._clean(task.title, task.priority, task.due_date)
        task.notes = task.notes or None
        self.repo.update_task(task)
        return task

    def delete(self, task_id: int) -> Task:
        """Delete and return the removed task (kept for undo later)."""
        task = self._require(task_id)
        self.repo.delete_task(task_id)
        return task

    def toggle(self, task_id: int, now: Optional[datetime] = None) -> Task:
        task = self._require(task_id)
        if task.is_done:
            self.repo.update_status(task_id, "pending", None)
        else:
            done_at = (now or datetime.now()).strftime(DATE_FMT)
            self.repo.update_status(task_id, "done", done_at)
        return self.repo.get_task(task_id)

    def get(self, task_id: int) -> Optional[Task]:
        return self.repo.get_task(task_id)

    def list_view(self, view: str = "all", now: Optional[datetime] = None) -> list[Task]:
        """Tasks for a sidebar view: today / upcoming / all / completed."""
        now = now or datetime.now()
        if view == "completed":
            return self.repo.list_tasks(status="done")
        tasks = self.repo.list_tasks()
        if view == "all":
            return tasks
        end_of_today = now.replace(hour=23, minute=59, second=59)
        if view == "today":
            # due today, overdue and still pending, or an overdue one finished today
            today = now.strftime("%Y-%m-%d")
            return [t for t in tasks if t.due_dt and t.due_dt <= end_of_today
                    and (not t.is_done or t.due_dt.date() == now.date()
                         or (t.completed_at or "").startswith(today))]
        if view == "upcoming":
            limit = end_of_today + timedelta(days=7)
            return [t for t in tasks if not t.is_done and t.due_dt
                    and end_of_today < t.due_dt <= limit]
        raise ValueError(f"Unknown view {view!r}")

    def query(self, view: str = "all", category_id: Optional[int] = None, search: str = "",
              sort: str = "due", now: Optional[datetime] = None) -> list[Task]:
        """A view, narrowed by subject and search text, sorted with done tasks last."""
        if sort not in SORTS:
            raise ValueError(f"Unknown sort {sort!r}")
        tasks = self.list_view(view, now)
        if category_id is not None:
            tasks = [t for t in tasks if t.category_id == category_id]
        needle = search.strip().casefold()
        if needle:
            names = {c.id: c.name for c in self.categories()}
            tasks = [t for t in tasks if needle in " ".join(
                (t.title, t.notes or "", names.get(t.category_id, ""))).casefold()]

        # sorts are stable, so apply the tie-breaker first
        tasks.sort(key=lambda t: t.due_date or "9999")
        if sort == "priority":
            tasks.sort(key=lambda t: PRIORITIES.index(t.priority))
        elif sort == "created":
            tasks.sort(key=lambda t: (t.created_at or "", t.id), reverse=True)
        tasks.sort(key=lambda t: t.is_done)
        return tasks

    def today_progress(self, now: Optional[datetime] = None) -> tuple[int, int]:
        """(done, total) for today's tasks, across all subjects."""
        tasks = self.list_view("today", now)
        return sum(t.is_done for t in tasks), len(tasks)

    # ---------- notes + subtasks ----------
    def set_notes(self, task_id: int, notes: str) -> None:
        self.edit(task_id, notes=notes.strip())

    def subtasks(self, parent_id: int) -> list[Task]:
        return self.repo.list_subtasks(parent_id)

    def subtask_counts(self) -> dict[int, tuple[int, int]]:
        return self.repo.subtask_counts()

    def add_subtask(self, parent_id: int, title: str) -> Task:
        parent = self._require(parent_id)
        if parent.parent_id is not None:
            raise ValueError("Subtasks cannot have their own subtasks")
        title = (title or "").strip()
        if not title:
            raise ValueError("Title cannot be empty")
        task_id = self.repo.add_task(Task(title=title, parent_id=parent_id,
                                          category_id=parent.category_id))
        return self.repo.get_task(task_id)

    def _require(self, task_id: int) -> Task:
        task = self.repo.get_task(task_id)
        if task is None:
            raise LookupError(f"Task {task_id} not found")
        return task

    # ---------- categories ----------
    def categories(self) -> list[Category]:
        return self.repo.list_categories()

    def add_category(self, name: str, colour: str) -> Category:
        name = name.strip()
        if not name:
            raise ValueError("Subject name cannot be empty")
        cat = Category(name=name, colour=colour)
        if any(c.name.casefold() == name.casefold() for c in self.categories()):
            raise ValueError(f"“{name}” already exists")
        try:
            cat.id = self.repo.add_category(cat)
        except sqlite3.IntegrityError:
            raise ValueError(f"“{name}” already exists") from None
        return cat

    def delete_category(self, cat_id: int) -> None:
        """Remove a subject; its tasks are kept without one."""
        self.repo.delete_category(cat_id)
