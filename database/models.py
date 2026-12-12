"""Plain dataclasses mirroring the database tables."""
from dataclasses import dataclass, fields
from datetime import datetime
from typing import Optional

from config.theme import DATE_FMT


class _RowMixin:
    @classmethod
    def from_row(cls, row):
        names = {f.name for f in fields(cls)}
        return cls(**{k: row[k] for k in row.keys() if k in names})


@dataclass
class Category(_RowMixin):
    name: str
    colour: str
    icon: Optional[str] = None
    id: Optional[int] = None


@dataclass
class Task(_RowMixin):
    title: str
    notes: Optional[str] = None
    category_id: Optional[int] = None
    priority: str = "medium"
    due_date: Optional[str] = None          # "YYYY-MM-DD HH:MM"
    status: str = "pending"
    parent_id: Optional[int] = None
    recurrence: Optional[str] = None
    est_minutes: Optional[int] = None
    actual_minutes: int = 0
    position: int = 0
    created_at: Optional[str] = None
    completed_at: Optional[str] = None
    id: Optional[int] = None

    @property
    def is_done(self) -> bool:
        return self.status == "done"

    @property
    def due_dt(self) -> Optional[datetime]:
        return datetime.strptime(self.due_date, DATE_FMT) if self.due_date else None

    def is_overdue(self, now: Optional[datetime] = None) -> bool:
        due = self.due_dt
        return bool(due and not self.is_done and due < (now or datetime.now()))


@dataclass
class Exam(_RowMixin):
    title: str
    exam_date: str
    category_id: Optional[int] = None
    id: Optional[int] = None


@dataclass
class FocusSession(_RowMixin):
    started_at: str
    duration_min: int
    task_id: Optional[int] = None
    id: Optional[int] = None
