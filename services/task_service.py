"""Business logic for tasks and categories. Testable without the UI."""
import sqlite3
from dataclasses import dataclass
from datetime import datetime, timedelta
from typing import Optional

from config.theme import DATE_FMT, PRIORITIES, SUBJECT_COLOURS
from database.models import Category, Task
from database.repository import Repository
from services.parser_service import ParsedTask

VIEWS = ("today", "upcoming", "all", "completed")
SORTS = ("due", "priority", "created")
RECURRENCE = {"daily": timedelta(days=1), "weekly": timedelta(weeks=1)}


@dataclass
class Completion:
    """What completing a task changed, so that it can be undone."""
    task: Task
    recurrence: Optional[str]
    next_id: Optional[int] = None


@dataclass
class Deletion:
    task: Task
    rows: list
    focus_links: list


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
    @staticmethod
    def _repeat_due(recurrence: Optional[str], due_date: Optional[str]) -> Optional[str]:
        """A repeating task needs a date to repeat from; default to tonight."""
        if recurrence and recurrence not in RECURRENCE:
            raise ValueError(f"Repeat must be one of {tuple(RECURRENCE)}")
        if recurrence and not due_date:
            return datetime.now().strftime("%Y-%m-%d 23:59")
        return due_date

    def add(self, title: str, notes: str = "", category_id: Optional[int] = None,
            priority: str = "medium", due_date: Optional[str] = None,
            recurrence: Optional[str] = None) -> Task:
        title, priority, due_date = self._clean(title, priority, due_date)
        task = Task(title=title, notes=notes or None, category_id=category_id,
                    priority=priority, due_date=self._repeat_due(recurrence, due_date),
                    recurrence=recurrence or None)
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
        task.recurrence = task.recurrence or None
        task.due_date = self._repeat_due(task.recurrence, task.due_date)
        self.repo.update_task(task)
        return task

    def delete(self, task_id: int) -> Deletion:
        """Delete, returning what restore() needs to bring it back."""
        task = self._require(task_id)
        deletion = Deletion(task, *self.repo.snapshot_task(task_id))
        self.repo.delete_task(task_id)
        return deletion

    def restore(self, deletion: Deletion) -> None:
        self.repo.restore_task(deletion.rows, deletion.focus_links)

    def toggle(self, task_id: int, now: Optional[datetime] = None) -> Task:
        task = self._require(task_id)
        if task.is_done:
            self.repo.update_status(task_id, "pending", None)
            return self.repo.get_task(task_id)
        return self.complete(task_id, now).task

    def complete(self, task_id: int, now: Optional[datetime] = None) -> Completion:
        """Mark done; a repeating task also creates its next occurrence."""
        now = now or datetime.now()
        task = self._require(task_id)
        done = Completion(task, task.recurrence)
        if task.recurrence and task.parent_id is None and not task.is_done:
            done.next_id = self._spawn_next(task, now)
            task.recurrence = None      # the new copy carries it, so re-ticking can't duplicate
        task.status, task.completed_at = "done", now.strftime(DATE_FMT)
        self.repo.update_task(task)
        done.task = self.repo.get_task(task_id)
        return done

    def undo_complete(self, done: Completion) -> None:
        task = self.repo.get_task(done.task.id)
        if task is None:
            return
        task.status, task.completed_at, task.recurrence = "pending", None, done.recurrence
        self.repo.update_task(task)
        if done.next_id:
            self.repo.delete_task(done.next_id)

    def _spawn_next(self, task: Task, now: datetime) -> int:
        step = RECURRENCE[task.recurrence]
        due = (task.due_dt or now) + step
        while due <= now:               # skip occurrences that were already missed
            due += step
        next_id = self.repo.add_task(Task(
            title=task.title, notes=task.notes, category_id=task.category_id,
            priority=task.priority, due_date=due.strftime(DATE_FMT),
            recurrence=task.recurrence, est_minutes=task.est_minutes))
        for sub in self.repo.list_subtasks(task.id):
            self.repo.add_task(Task(title=sub.title, parent_id=next_id,
                                    category_id=sub.category_id))
        return next_id

    # ---------- quick add + focus ----------
    def add_parsed(self, parsed: ParsedTask, default_category_id: Optional[int] = None) -> Task:
        """Add a quick-add result, creating its #subject if it is new."""
        self._clean(parsed.title, parsed.priority, parsed.due_date)  # before creating a subject
        category_id = default_category_id
        if parsed.subject:
            found = self.find_category(parsed.subject)
            category_id = (found or self.add_category(parsed.subject, self.next_colour())).id
        return self.add(parsed.title, category_id=category_id, priority=parsed.priority,
                        due_date=parsed.due_date, recurrence=parsed.recurrence)

    def find_category(self, name: str) -> Optional[Category]:
        return next((c for c in self.categories() if c.name.casefold() == name.casefold()), None)

    def next_colour(self) -> str:
        used = [c.colour for c in self.categories()]
        return min(SUBJECT_COLOURS.values(), key=used.count)

    def log_focus(self, task_id: Optional[int], started_at: str, minutes: int) -> None:
        if task_id is not None and self.repo.get_task(task_id) is None:
            task_id = None              # task was deleted while the timer ran
        self.repo.add_focus_session(task_id, started_at, minutes)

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
