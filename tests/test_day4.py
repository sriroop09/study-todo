"""pytest tests for settings, reminders, stats and timer length changes."""
from datetime import date, datetime, timedelta

import pytest

from database.db import connect
from database.repository import Repository
from services.reminder_service import ReminderService
from services.settings_service import SettingsService
from services.stats_service import StatsService
from services.task_service import TaskService
from services.timer_service import PomodoroTimer

NOW = datetime(2026, 12, 12, 10, 0)


def at(**delta) -> str:
    return (NOW + timedelta(**delta)).strftime("%Y-%m-%d %H:%M")


@pytest.fixture
def repo():
    return Repository(connect(":memory:"))


@pytest.fixture
def tasks(repo):
    return TaskService(repo)


def test_settings_default_persist_and_validate(repo):
    settings = SettingsService(repo)
    assert settings.get("focus_min") == 25 and settings.get("reminders") is True
    settings.set("focus_min", 45)
    settings.set("reminders", False)
    again = SettingsService(repo)
    assert again.get("focus_min") == 45 and again.get("reminders") is False
    with pytest.raises(ValueError):
        settings.set("appearance", "neon")
    repo.set_setting("focus_min", "garbage")
    assert settings.get("focus_min") == 25


def test_reminders_fire_once_per_stage(repo, tasks):
    tasks.add("Soon", due_date=at(minutes=30))
    tasks.add("Later", due_date=at(hours=3))
    tasks.add("Ancient", due_date=at(days=-3))
    tasks.add("Undated")
    reminders = ReminderService(repo)
    assert [(t.title, k) for t, k in reminders.check(NOW, 60)] == [("Soon", "soon")]
    assert reminders.check(NOW, 60) == []
    later = reminders.check(NOW + timedelta(minutes=31), 60)
    assert [(t.title, k) for t, k in later] == [("Soon", "due")]
    assert "was due at 10:30 AM" in reminders.message(later)


def test_done_tasks_are_not_reminded(repo, tasks):
    task = tasks.add("Done already", due_date=at(minutes=5))
    tasks.toggle(task.id, NOW)
    assert ReminderService(repo).check(NOW, 60) == []


def test_streak_and_summary(repo, tasks):
    stats = StatsService(repo)
    today = date(2026, 12, 12)
    assert stats.streak(today) == 0 and stats.summary(today).completion == 0
    subject = tasks.add_category("DSA", "#A28BE6").id
    for days_ago in (1, 2, 3, 5):
        task = tasks.add(f"t{days_ago}", category_id=subject)
        tasks.toggle(task.id, NOW - timedelta(days=days_ago))
    assert stats.streak(today) == 3                 # nothing yet today: still alive
    open_task = tasks.add("open", category_id=subject)
    tasks.log_focus(open_task.id, at(hours=-1), 25)
    tasks.log_focus(None, at(hours=-1), 10)
    tasks.log_focus(open_task.id, at(days=-30), 99)  # outside the week
    summary = stats.summary(today)
    assert (summary.done, summary.total, summary.done_this_week) == (4, 5, 4)
    assert summary.focus_minutes == 35 and summary.focus_by_subject[0][1] == 25
    assert stats.streak(today + timedelta(days=2)) == 0


def test_timer_length_change_keeps_running_session(tasks):
    clock, logged = [0.0], []
    timer = PomodoroTimer(lambda ms, f: f, lambda job: None, lambda *a: logged.append(a),
                          clock=lambda: clock[0])
    timer.set_lengths(45, 10)
    assert timer.remaining == 45 * 60
    timer.toggle(None)
    timer.set_lengths(15, 5)
    clock[0] += 20 * 60
    timer.stop()
    assert logged[0][2] == 20 and timer.remaining == 15 * 60
