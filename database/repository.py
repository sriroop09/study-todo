"""All SQL lives here. No widgets, no business rules."""
import sqlite3
from dataclasses import asdict
from typing import Optional

from database.models import Category, Exam, Task

_TASK_COLS = ("title", "notes", "category_id", "priority", "due_date", "status",
              "parent_id", "recurrence", "est_minutes", "actual_minutes", "position",
              "completed_at")


class Repository:
    def __init__(self, conn: sqlite3.Connection):
        self.conn = conn

    # ---------- tasks ----------
    def add_task(self, task: Task) -> int:
        data = {k: v for k, v in asdict(task).items() if k in _TASK_COLS}
        cols = ", ".join(data)
        marks = ", ".join("?" for _ in data)
        cur = self.conn.execute(f"INSERT INTO tasks ({cols}) VALUES ({marks})", tuple(data.values()))
        self.conn.commit()
        return cur.lastrowid

    def get_task(self, task_id: int) -> Optional[Task]:
        row = self.conn.execute("SELECT * FROM tasks WHERE id = ?", (task_id,)).fetchone()
        return Task.from_row(row) if row else None

    def list_tasks(self, status: Optional[str] = None, top_level_only: bool = True) -> list[Task]:
        sql = "SELECT * FROM tasks WHERE 1=1"
        args: list = []
        if status:
            sql += " AND status = ?"
            args.append(status)
        if top_level_only:
            sql += " AND parent_id IS NULL"
        # pending first, then by due date (NULLs last), then newest first
        sql += (" ORDER BY status = 'done', due_date IS NULL, due_date,"
                " created_at DESC, id DESC")
        return [Task.from_row(r) for r in self.conn.execute(sql, args)]

    def list_subtasks(self, parent_id: int) -> list[Task]:
        rows = self.conn.execute("SELECT * FROM tasks WHERE parent_id = ? ORDER BY position, id",
                                 (parent_id,))
        return [Task.from_row(r) for r in rows]

    def subtask_counts(self) -> dict[int, tuple[int, int]]:
        """{parent_id: (done, total)} for every task that has subtasks."""
        rows = self.conn.execute(
            "SELECT parent_id, SUM(status = 'done'), COUNT(*) FROM tasks"
            " WHERE parent_id IS NOT NULL GROUP BY parent_id")
        return {r[0]: (r[1], r[2]) for r in rows}

    def update_task(self, task: Task) -> None:
        if task.id is None:
            raise ValueError("Task has no id")
        data = {k: v for k, v in asdict(task).items() if k in _TASK_COLS}
        sets = ", ".join(f"{k} = ?" for k in data)
        self.conn.execute(f"UPDATE tasks SET {sets} WHERE id = ?", (*data.values(), task.id))
        self.conn.commit()

    def update_status(self, task_id: int, status: str, completed_at: Optional[str]) -> None:
        self.conn.execute("UPDATE tasks SET status = ?, completed_at = ? WHERE id = ?",
                          (status, completed_at, task_id))
        self.conn.commit()

    def delete_task(self, task_id: int) -> None:
        self.conn.execute("DELETE FROM tasks WHERE id = ?", (task_id,))
        self.conn.commit()

    def snapshot_task(self, task_id: int) -> tuple[list[dict], list[tuple[int, int]]]:
        """Everything a delete would destroy: the task, its subtasks and focus links."""
        rows = [dict(r) for r in self.conn.execute(
            "SELECT * FROM tasks WHERE id = ? OR parent_id = ? ORDER BY id != ?",
            (task_id, task_id, task_id))]
        marks = ", ".join("?" for _ in rows)
        links = [(r["id"], r["task_id"]) for r in self.conn.execute(
            f"SELECT id, task_id FROM focus_sessions WHERE task_id IN ({marks})",
            [row["id"] for row in rows])]
        return rows, links

    def restore_task(self, rows: list[dict], links: list[tuple[int, int]]) -> None:
        with self.conn:     # all or nothing
            for row in rows:
                if row["category_id"] and not self.get_category(row["category_id"]):
                    row = {**row, "category_id": None}
                marks = ", ".join("?" for _ in row)
                self.conn.execute(f"INSERT INTO tasks ({', '.join(row)}) VALUES ({marks})",
                                  tuple(row.values()))
            self.conn.executemany("UPDATE focus_sessions SET task_id = ? WHERE id = ?",
                                  [(task_id, session_id) for session_id, task_id in links])

    # ---------- focus sessions ----------
    def add_focus_session(self, task_id: Optional[int], started_at: str, minutes: int) -> None:
        with self.conn:
            self.conn.execute("INSERT INTO focus_sessions (task_id, started_at, duration_min)"
                              " VALUES (?, ?, ?)", (task_id, started_at, minutes))
            self.conn.execute("UPDATE tasks SET actual_minutes = actual_minutes + ? WHERE id = ?",
                              (minutes, task_id))

    # ---------- settings ----------
    def get_setting(self, key: str) -> Optional[str]:
        row = self.conn.execute("SELECT value FROM settings WHERE key = ?", (key,)).fetchone()
        return row[0] if row else None

    def set_setting(self, key: str, value: str) -> None:
        with self.conn:
            self.conn.execute("INSERT OR REPLACE INTO settings (key, value) VALUES (?, ?)",
                              (key, value))

    # ---------- stats ----------
    def completed_per_day(self) -> dict[str, int]:
        """{"YYYY-MM-DD": tasks completed that day}, subtasks excluded."""
        rows = self.conn.execute(
            "SELECT substr(completed_at, 1, 10), COUNT(*) FROM tasks WHERE status = 'done'"
            " AND parent_id IS NULL AND completed_at IS NOT NULL GROUP BY 1")
        return dict(rows.fetchall())

    def task_totals(self) -> tuple[int, int]:
        """(done, total) over all top-level tasks."""
        row = self.conn.execute("SELECT COALESCE(SUM(status = 'done'), 0), COUNT(*) FROM tasks"
                                " WHERE parent_id IS NULL").fetchone()
        return row[0], row[1]

    def focus_by_subject(self, since: str) -> list[tuple[str, int]]:
        rows = self.conn.execute(
            "SELECT COALESCE(c.name, 'No subject'), SUM(f.duration_min) AS minutes"
            " FROM focus_sessions f LEFT JOIN tasks t ON t.id = f.task_id"
            " LEFT JOIN categories c ON c.id = t.category_id"
            " WHERE f.started_at >= ? GROUP BY c.id ORDER BY minutes DESC", (since,))
        return [(r[0], r[1]) for r in rows]

    # ---------- exams ----------
    def add_exam(self, exam: Exam) -> int:
        cur = self.conn.execute(
            "INSERT INTO exams (id, category_id, title, exam_date) VALUES (?, ?, ?, ?)",
            (exam.id, exam.category_id, exam.title, exam.exam_date))
        self.conn.commit()
        return cur.lastrowid

    def list_exams(self) -> list[Exam]:
        rows = self.conn.execute("SELECT * FROM exams ORDER BY exam_date, id")
        return [Exam.from_row(r) for r in rows]

    def delete_exam(self, exam_id: int) -> None:
        self.conn.execute("DELETE FROM exams WHERE id = ?", (exam_id,))
        self.conn.commit()

    # ---------- categories ----------
    def add_category(self, cat: Category) -> int:
        cur = self.conn.execute("INSERT INTO categories (name, colour, icon) VALUES (?, ?, ?)",
                                (cat.name, cat.colour, cat.icon))
        self.conn.commit()
        return cur.lastrowid

    def get_category(self, cat_id: int) -> Optional[Category]:
        row = self.conn.execute("SELECT * FROM categories WHERE id = ?", (cat_id,)).fetchone()
        return Category.from_row(row) if row else None

    def list_categories(self) -> list[Category]:
        rows = self.conn.execute("SELECT * FROM categories ORDER BY name COLLATE NOCASE")
        return [Category.from_row(r) for r in rows]

    def update_category(self, cat: Category) -> None:
        self.conn.execute("UPDATE categories SET name = ?, colour = ?, icon = ? WHERE id = ?",
                          (cat.name, cat.colour, cat.icon, cat.id))
        self.conn.commit()

    def delete_category(self, cat_id: int) -> None:
        # tasks.category_id is ON DELETE SET NULL, so tasks survive
        self.conn.execute("DELETE FROM categories WHERE id = ?", (cat_id,))
        self.conn.commit()
