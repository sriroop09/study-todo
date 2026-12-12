"""Numbers for the Stats page and the streak counter."""
from dataclasses import dataclass
from datetime import date, timedelta
from typing import Optional

from database.repository import Repository


@dataclass
class Summary:
    done: int                                   # all-time completed tasks
    total: int
    streak: int
    done_by_day: list[tuple[date, int]]         # last 7 days, oldest first
    focus_by_subject: list[tuple[str, int]]     # (subject, minutes) last 7 days

    @property
    def completion(self) -> float:
        return self.done / self.total if self.total else 0.0

    @property
    def done_this_week(self) -> int:
        return sum(n for _, n in self.done_by_day)

    @property
    def focus_minutes(self) -> int:
        return sum(minutes for _, minutes in self.focus_by_subject)


class StatsService:
    def __init__(self, repo: Repository):
        self.repo = repo

    def streak(self, today: Optional[date] = None) -> int:
        """Consecutive days with at least one completion, ending today or yesterday."""
        days = self.repo.completed_per_day()
        day = today or date.today()
        if day.isoformat() not in days:
            day -= timedelta(days=1)    # today isn't over, so the streak is still alive
        count = 0
        while day.isoformat() in days:
            count += 1
            day -= timedelta(days=1)
        return count

    def summary(self, today: Optional[date] = None) -> Summary:
        today = today or date.today()
        per_day = self.repo.completed_per_day()
        week = [today - timedelta(days=n) for n in range(6, -1, -1)]
        done, total = self.repo.task_totals()
        return Summary(
            done=done, total=total, streak=self.streak(today),
            done_by_day=[(d, per_day.get(d.isoformat(), 0)) for d in week],
            focus_by_subject=self.repo.focus_by_subject(week[0].isoformat()))
