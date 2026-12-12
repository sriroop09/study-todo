"""Decides which tasks deserve a notification. The controller calls check() every minute."""
from datetime import datetime, timedelta
from typing import Optional

from database.models import Task
from database.repository import Repository

STALE_AFTER = timedelta(hours=24)   # don't nag about things that are long overdue


class ReminderService:
    def __init__(self, repo: Repository):
        self.repo = repo
        self._sent = set()          # (task_id, due_date, kind); resets when the app restarts

    def check(self, now: Optional[datetime] = None, lead_min: int = 60) -> list[tuple[Task, str]]:
        """New reminders as (task, "soon" | "due"). Each is returned only once."""
        now = now or datetime.now()
        found = []
        for task in self.repo.list_tasks(status="pending"):
            due = task.due_dt
            if due is None:
                continue
            if due - timedelta(minutes=lead_min) <= now < due:
                kind = "soon"
            elif due <= now < due + STALE_AFTER:
                kind = "due"
            else:
                continue
            key = (task.id, task.due_date, kind)
            if key not in self._sent:
                self._sent.add(key)
                found.append((task, kind))
        return found

    @staticmethod
    def message(reminders: list[tuple[Task, str]]) -> str:
        """One short message covering every reminder, to avoid a burst of popups."""
        def line(task, kind):
            when = "is due at" if kind == "soon" else "was due at"
            return f"{task.title} {when} {task.due_dt.strftime('%I:%M %p').lstrip('0')}"

        if len(reminders) == 1:
            return line(*reminders[0])
        return f"{len(reminders)} tasks need attention, including: {line(*reminders[0])}"
