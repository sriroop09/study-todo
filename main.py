"""Entry point: build the database, service, controller and window."""
import customtkinter as ctk

from controllers.app_controller import AppController
from database.db import connect
from database.repository import Repository
from services.exam_service import ExamService
from services.task_service import TaskService
from views.main_window import MainWindow


def main() -> None:
    ctk.set_appearance_mode("light")
    conn = connect()
    repo = Repository(conn)
    controller = AppController(TaskService(repo), ExamService(repo))
    window = MainWindow(controller)
    controller.attach(window)
    try:
        window.mainloop()
    finally:
        conn.close()


if __name__ == "__main__":
    main()
