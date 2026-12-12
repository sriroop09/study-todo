"""Exam countdowns."""
from datetime import date, datetime
from typing import Optional

from database.models import Exam
from database.repository import Repository

DATE_ONLY = "%Y-%m-%d"


def days_left(exam: Exam, today: Optional[date] = None) -> int:
    return (datetime.strptime(exam.exam_date, DATE_ONLY).date() - (today or date.today())).days


def urgency(days: int) -> str:
    """low (> 14 days), medium (7-14), high (< 7) or past."""
    if days < 0:
        return "past"
    if days > 14:
        return "low"
    return "medium" if days >= 7 else "high"


def countdown(days: int) -> str:
    if days < 0:
        return "finished"
    return {0: "today", 1: "tomorrow"}.get(days, f"in {days} days")


class ExamService:
    def __init__(self, repo: Repository):
        self.repo = repo

    def add(self, title: str, exam_date: str, category_id: Optional[int] = None) -> Exam:
        title = (title or "").strip()
        if not title:
            raise ValueError("Exam name cannot be empty")
        datetime.strptime(exam_date, DATE_ONLY)     # raises ValueError if malformed
        exam = Exam(title=title, exam_date=exam_date, category_id=category_id)
        exam.id = self.repo.add_exam(exam)
        return exam

    def list(self, today: Optional[date] = None) -> list[Exam]:
        """Upcoming exams soonest first, then finished ones, most recent first."""
        exams = self.repo.list_exams()
        upcoming = [e for e in exams if days_left(e, today) >= 0]
        past = [e for e in exams if days_left(e, today) < 0]
        return upcoming + past[::-1]

    def next_exam(self, today: Optional[date] = None) -> Optional[Exam]:
        return next((e for e in self.list(today) if days_left(e, today) >= 0), None)

    def delete(self, exam_id: int) -> Optional[Exam]:
        exam = next((e for e in self.repo.list_exams() if e.id == exam_id), None)
        if exam:
            self.repo.delete_exam(exam_id)
        return exam

    def restore(self, exam: Exam) -> None:
        if exam.category_id and not self.repo.get_category(exam.category_id):
            exam.category_id = None
        self.repo.add_exam(exam)
