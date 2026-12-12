"""Smoke tests for quick add, recurrence, undo, Pomodoro and exams (no UI).

Run from the project root:  python tests/day3_test.py
"""
import os
import sys
from datetime import date, datetime, timedelta

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from database.db import connect
from database.repository import Repository
from services.exam_service import ExamService, countdown, days_left, urgency
from services.parser_service import parse
from services.task_service import TaskService
from services.timer_service import PomodoroTimer

NOW = datetime(2026, 12, 12, 10, 0)     # a Saturday


def check_parser():
    p = parse("DBMS lab report fri 5pm #DBMS !high", NOW)
    assert (p.title, p.due_date, p.subject, p.priority) == (
        "DBMS lab report", "2026-12-18 17:00", "DBMS", "high"), p
    cases = {
        "OS assignment tomorrow": ("OS assignment", "2026-12-13 23:59"),
        "Submit on 15 dec at 9:30am": ("Submit", "2026-12-15 09:30"),
        "Fees by Jan 3rd": ("Fees", "2027-01-03 23:59"),
        "Viva 20/12 14:00": ("Viva", "2026-12-20 14:00"),
        "Revise in 2 weeks": ("Revise", "2026-12-26 23:59"),
        "Gym 7am": ("Gym", "2026-12-13 07:00"),             # already passed today
        "Call mom 6 pm": ("Call mom", "2026-12-12 18:00"),
        "Quiz sat": ("Quiz", "2026-12-12 23:59"),
        "Quiz next sat": ("Quiz", "2026-12-19 23:59"),
        "Read ch 4 pages 80-120": ("Read ch 4 pages 80-120", None),
        "Solve 31 feb puzzle": ("Solve 31 feb puzzle", None),
        "Learn C# basics!": ("Learn C# basics!", None),
    }
    for text, expected in cases.items():
        got = parse(text, NOW)
        assert (got.title, got.due_date) == expected, (text, got)
    assert parse("Water plants *daily !med", NOW).recurrence == "daily"


def check_tasks(svc, repo):
    t = svc.add_parsed(parse("Heat notes #thermo !low", NOW))
    assert svc.find_category("Thermo").id == t.category_id
    count = len(svc.categories())
    assert svc.add_parsed(parse("More #THERMO", NOW)).category_id == t.category_id
    try:
        svc.add_parsed(parse("#Ghost tomorrow", NOW))
    except ValueError:
        pass
    else:
        raise AssertionError("empty title accepted")
    assert len(svc.categories()) == count       # no subject left behind

    # recurrence: overdue weekly task jumps to the next future slot
    lab = svc.add("Lab record", due_date="2026-11-30 17:00", recurrence="weekly")
    svc.add_subtask(lab.id, "Graphs")
    done = svc.complete(lab.id, NOW)
    nxt = svc.get(done.next_id)
    assert (nxt.due_date, nxt.recurrence, nxt.status) == ("2026-12-14 17:00", "weekly", "pending")
    assert [s.title for s in svc.subtasks(nxt.id)] == ["Graphs"]
    before = len(svc.list_view("all", NOW))
    svc.toggle(lab.id, NOW)
    svc.toggle(lab.id, NOW)
    assert len(svc.list_view("all", NOW)) == before     # re-ticking does not duplicate
    svc.undo_complete(done)
    assert svc.get(done.next_id) is None
    assert svc.get(lab.id).recurrence == "weekly" and not svc.get(lab.id).is_done

    # undo delete brings back subtasks and focus history
    sub = svc.subtasks(lab.id)[0]
    svc.log_focus(lab.id, "2026-12-12 09:00", 25)
    deleted = svc.delete(lab.id)
    assert svc.get(sub.id) is None
    svc.restore(deleted)
    assert svc.get(lab.id).actual_minutes == 25 and svc.get(sub.id).parent_id == lab.id
    assert repo.conn.execute("SELECT task_id FROM focus_sessions").fetchone()[0] == lab.id


def check_timer():
    clock, jobs, logged, ended = [0.0], [], [], []
    timer = PomodoroTimer(lambda ms, f: jobs.append(f) or f, lambda j: jobs.remove(j),
                          lambda *a: logged.append(a), on_phase_end=ended.append,
                          clock=lambda: clock[0])

    def advance(seconds):
        clock[0] += seconds
        if jobs:
            jobs.pop(0)()

    timer.toggle(7)
    advance(600)
    assert timer.remaining == 900
    timer.toggle()                  # pause
    clock[0] += 5000
    assert timer.remaining == 900 and not jobs
    timer.toggle(99)                # resume keeps the original task
    advance(900)
    assert ended == ["focus"] and logged[0][0] == 7 and logged[0][2] == 25
    assert (timer.phase, timer.state, timer.remaining) == ("break", "running", 300)
    advance(300)
    assert ended == ["focus", "break"] and timer.state == "idle" and not jobs
    timer.toggle(8)
    advance(150)
    timer.stop()
    assert logged[-1][2] == 2 and not jobs
    timer.toggle(8)
    advance(30)
    timer.stop()
    assert len(logged) == 2         # under a minute is not recorded


def check_exams(repo):
    exams = ExamService(repo)
    today = date(2026, 12, 12)
    for title, offset in (("Far", 30), ("Old", -3), ("Soon", 6)):
        exams.add(title, str(today + timedelta(days=offset)))
    assert [e.title for e in exams.list(today)] == ["Soon", "Far", "Old"]
    soon = exams.next_exam(today)
    assert days_left(soon, today) == 6 and countdown(6) == "in 6 days"
    assert [urgency(d) for d in (-1, 6, 7, 14, 15)] == ["past", "high", "medium", "medium", "low"]
    gone = exams.delete(soon.id)
    exams.restore(gone)
    assert exams.next_exam(today).id == soon.id


def main():
    repo = Repository(connect(":memory:"))
    check_parser()
    check_tasks(TaskService(repo), repo)
    check_timer()
    check_exams(repo)
    print("All day 3 tests passed")


def test_day3():
    """pytest entry point."""
    main()


if __name__ == "__main__":
    main()
