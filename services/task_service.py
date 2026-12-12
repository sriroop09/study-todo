"""Business logic for tasks and categories. Testable without the UI."""
from datetime import datetime, timedelta
from typing import Optional

from config.theme import DATE_FMT, PRIORITIES
from database.models import Category, Task
from database.repository import Repository

VIEWS = ("today", "upcoming", "all", "completed")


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

    def toggle(self, task_id: int) -> Task:
        task = self._require(task_id)
        if task.is_done:
            self.repo.update_status(task_id, "pending", None)
        else:
            self.repo.update_status(task_id, "done", datetime.now().strftime(DATE_FMT))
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
            # due today, or overdue and still pending
            return [t for t in tasks if t.due_dt and t.due_dt <= end_of_today
                    and (not t.is_done or t.due_dt.date() == now.date())]
        if view == "upcoming":
            limit = end_of_today + timedelta(days=7)
            return [t for t in tasks if not t.is_done and t.due_dt
                    and end_of_today < t.due_dt <= limit]
        raise ValueError(f"Unknown view {view!r}")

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
        cat.id = self.repo.add_category(cat)
        return cat
