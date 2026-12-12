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

    # --- Day 2: subjects, search, sort, progress, subtasks ---
    assert [t.title for t in svc.query(category_id=os_id, now=now)] == ["OS assignment"]
    assert [t.title for t in svc.query(search="PAGES", now=now)] == ["Read chapter 4"]
    assert [t.title for t in svc.query(search="os", now=now)] == ["OS assignment"]
    assert [t.title for t in svc.query(sort="priority", now=now)] == [
        "OS assignment", "DSA sheet", "Read chapter 4"]
    assert [t.title for t in svc.query(sort="created", now=now)][0] == "Read chapter 4"

    late = svc.add("Late lab", due_date=fmt(now - timedelta(days=2)))
    assert svc.today_progress(now) == (0, 2)
    svc.toggle(late.id, now)
    assert svc.today_progress(now) == (1, 2)   # finishing an overdue task counts today
    assert svc.query("today", now=now)[-1].title == "Late lab"

    q1 = svc.add_subtask(a.id, "Q1")
    svc.add_subtask(a.id, "Q2")
    svc.toggle(q1.id, now)
    assert svc.subtask_counts()[a.id] == (1, 2)
    assert all(t.parent_id is None for t in svc.query(now=now))
    try:
        svc.add_subtask(q1.id, "nested")
    except ValueError:
        pass
    else:
        raise AssertionError("nested subtask allowed")
    svc.delete(a.id)
    assert svc.get(q1.id) is None   # cascade

    maths = svc.add_category("Maths", "#D7C6F2")
    for dup in ("Maths", "maths"):
        try:
            svc.add_category(dup, "#D7C6F2")
        except ValueError:
            pass
        else:
            raise AssertionError("duplicate subject allowed")
    m = svc.add("Integrals", category_id=maths.id)
    svc.delete_category(maths.id)
    assert svc.get(m.id).category_id is None

    print("All quick tests passed")


def test_core():
    """pytest entry point."""
    main()


if __name__ == "__main__":
    main()
