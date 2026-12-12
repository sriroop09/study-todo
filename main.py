"""Entry point: build the database, services, controller and window."""
import customtkinter as ctk

from controllers.app_controller import AppController
from database.db import connect
from database.repository import Repository
from services.exam_service import ExamService
from services.reminder_service import ReminderService
from services.settings_service import SettingsService
from services.stats_service import StatsService
from services.task_service import TaskService
from views.main_window import MainWindow


def build_app(db_path: str | None = None):
    """Wire everything together; returns (window, controller, connection)."""
    conn = connect(db_path)
    repo = Repository(conn)
    settings = SettingsService(repo)
    ctk.set_appearance_mode(settings.get("appearance"))     # before any widget exists
    controller = AppController(TaskService(repo), ExamService(repo), settings,
                               StatsService(repo), ReminderService(repo))
    window = MainWindow(controller)
    controller.attach(window)
    return window, controller, conn


def main() -> None:
    window, _controller, conn = build_app()
    try:
        window.mainloop()
    finally:
        conn.close()


if __name__ == "__main__":
    main()
