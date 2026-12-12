"""Main window: sidebar | task list | detail panel."""
import customtkinter as ctk

from config.theme import C, PAD, RADIUS, font
from views.sidebar import Sidebar
from views.task_list_view import TaskListView

VIEW_TITLES = {"today": "Today", "upcoming": "Upcoming", "all": "All tasks", "completed": "Completed"}


class MainWindow(ctk.CTk):
    def __init__(self, controller):
        super().__init__(fg_color=C["bg"])
        self.controller = controller
        self.title("Study To-Do")
        self.geometry("1180x720")
        self.minsize(900, 560)

        self.grid_columnconfigure(1, weight=1)
        self.grid_rowconfigure(0, weight=1)

        # --- left: sidebar ---
        self.sidebar = Sidebar(self, on_select_view=controller.set_view)
        self.sidebar.grid(row=0, column=0, sticky="nsw")

        # --- centre: header + task list ---
        centre = ctk.CTkFrame(self, fg_color="transparent")
        centre.grid(row=0, column=1, sticky="nsew", padx=PAD["xl"], pady=PAD["xl"])
        centre.grid_columnconfigure(0, weight=1)
        centre.grid_rowconfigure(1, weight=1)

        header = ctk.CTkFrame(centre, fg_color="transparent")
        header.grid(row=0, column=0, sticky="ew", pady=(0, PAD["lg"]))
        header.grid_columnconfigure(0, weight=1)
        self.heading = ctk.CTkLabel(header, text="", font=font("title", "bold"), text_color=C["text"])
        self.heading.grid(row=0, column=0, sticky="w")
        self.subheading = ctk.CTkLabel(header, text="", font=font("caption"), text_color=C["text_2"])
        self.subheading.grid(row=1, column=0, sticky="w")
        ctk.CTkButton(header, text="＋  New task", height=38, corner_radius=RADIUS["button"],
                      fg_color=C["accent"], hover_color=C["accent_hover"], text_color="white",
                      font=font("body", "bold"), command=controller.open_add_dialog).grid(
            row=0, column=1, rowspan=2, sticky="e")

        self.task_list = TaskListView(centre, on_toggle=controller.toggle_task,
                                      on_edit=controller.open_edit_dialog,
                                      on_delete=controller.delete_task)
        self.task_list.grid(row=1, column=0, sticky="nsew")

        # --- right: detail panel (filled in on Day 2) ---
        detail = ctk.CTkFrame(self, fg_color=C["card"], corner_radius=RADIUS["card"],
                              border_width=1, border_color=C["border"], width=260)
        detail.grid(row=0, column=2, sticky="nse", padx=(0, PAD["xl"]), pady=PAD["xl"])
        detail.grid_propagate(False)
        ctk.CTkLabel(detail, text="Select a task\nto see details 🌷", font=font("body"),
                     text_color=C["text_2"], justify="center").place(relx=0.5, rely=0.5, anchor="center")

        self.bind("<Control-n>", lambda e: controller.open_add_dialog())

    def show(self, view: str, tasks, categories) -> None:
        self.heading.configure(text=VIEW_TITLES[view])
        pending = sum(not t.is_done for t in tasks)
        self.subheading.configure(text=f"{len(tasks)} tasks · {pending} pending")
        self.sidebar.set_active(view)
        self.sidebar.set_subjects(categories)
        self.task_list.render(tasks, {c.id: c for c in categories}, view)
