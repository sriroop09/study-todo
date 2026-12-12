"""Quick smoke test for the data + service layers (no UI).

Run from the project root:  python tests/quick_test.py
"""
import os
import sys
from datetime import datetime, timedelta

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from config.theme import DATE_FMT
from database.db import connect
from database.repository import Repository
from services.task_service import TaskService


def main():
    svc = TaskService(Repository(connect(":memory:")))
    now = datetime(2026, 12, 12, 10, 0)
    fmt = lambda d: d.strftime(DATE_FMT)

    cats = svc.categories()
    assert [c.name for c in cats] == ["DBMS", "DSA", "OS"], cats
    os_id = next(c.id for c in cats if c.name == "OS")

    a = svc.add("OS assignment", category_id=os_id, priority="high", due_date=fmt(now + timedelta(hours=7)))
    b = svc.add("DSA sheet", due_date=fmt(now + timedelta(days=2)))
    c = svc.add("Read ch.4", priority="low")
    d = svc.add("Old lab", due_date=fmt(now - timedelta(days=1)))
    assert a.id and a.status == "pending" and a.created_at

    assert {t.title for t in svc.list_view("today", now)} == {"OS assignment", "Old lab"}
    assert [t.title for t in svc.list_view("upcoming", now)] == ["DSA sheet"]
    assert len(svc.list_view("all", now)) == 4
    assert d.is_overdue(now) and not a.is_overdue(now)

    svc.edit(c.id, title="Read chapter 4", notes="pages 80-120")
    assert svc.get(c.id).title == "Read chapter 4"

    done = svc.toggle(b.id)
    assert done.is_done and done.completed_at
    assert [t.title for t in svc.list_view("completed", now)] == ["DSA sheet"]
    assert svc.list_view("all", now)[-1].title == "DSA sheet"   # done tasks sink to bottom
    assert not svc.toggle(b.id).is_done

    svc.delete(d.id)
    assert svc.get(d.id) is None

    for bad in (dict(title="  "), dict(title="x", priority="urgent"), dict(title="x", due_date="tomorrow")):
        try:
            svc.add(**bad)
        except ValueError:
            pass
        else:
            raise AssertionError(f"expected ValueError for {bad}")

    print("All quick tests passed ✅")


if __name__ == "__main__":
    main()
