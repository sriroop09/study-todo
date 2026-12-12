"""Main window: sidebar | task list | detail panel."""
import customtkinter as ctk

from config.theme import C, PAD, RADIUS, font
from views.detail_panel import DetailPanel
from views.sidebar import Sidebar
from views.task_list_view import TaskListView, empty_message

VIEW_TITLES = {"today": "Today", "upcoming": "Upcoming", "all": "All tasks", "completed": "Completed"}
SORT_LABELS = {"Due date": "due", "Priority": "priority", "Newest": "created"}
SEARCH_DEBOUNCE_MS = 180


class MainWindow(ctk.CTk):
    def __init__(self, controller):
        super().__init__(fg_color=C["bg"])
        self.controller = controller
        self.title("Study To-Do")
        self.geometry("1180x720")
        self.minsize(960, 560)
        self._search_job = None

        self.grid_columnconfigure(1, weight=1)
        self.grid_rowconfigure(0, weight=1)

        # --- left: sidebar ---
        self.sidebar = Sidebar(self, on_select_view=controller.set_view,
                               on_select_subject=controller.toggle_subject,
                               on_add_subject=controller.open_subject_dialog,
                               on_delete_subject=controller.delete_subject)
        self.sidebar.grid(row=0, column=0, sticky="nsw")

        # --- centre: header + task list ---
        centre = ctk.CTkFrame(self, fg_color="transparent")
        centre.grid(row=0, column=1, sticky="nsew", padx=PAD["lg"], pady=PAD["xl"])
        centre.grid_columnconfigure(0, weight=1)
        centre.grid_rowconfigure(1, weight=1)
        self._build_header(centre)

        self.task_list = TaskListView(centre, on_toggle=controller.toggle_task,
                                      on_edit=controller.open_edit_dialog,
                                      on_delete=controller.delete_task,
                                      on_select=controller.select_task)
        self.task_list.grid(row=1, column=0, sticky="nsew")

        # --- right: detail panel ---
        self.detail = DetailPanel(self, on_save_notes=controller.save_notes,
                                  on_add_subtask=controller.add_subtask,
                                  on_toggle_subtask=controller.toggle_subtask,
                                  on_delete_subtask=controller.delete_subtask)
        self.detail.grid(row=0, column=2, sticky="nse", padx=(0, PAD["lg"]), pady=PAD["xl"])

        self.bind("<Control-n>", lambda e: controller.open_add_dialog())
        self.bind("<Control-f>", lambda e: self.search_entry.focus_set())
        self.protocol("WM_DELETE_WINDOW", controller.close)

    def _build_header(self, centre) -> None:
        header = ctk.CTkFrame(centre, fg_color="transparent")
        header.grid(row=0, column=0, sticky="ew", pady=(0, PAD["md"]))
        header.grid_columnconfigure(0, weight=1)

        self.heading = ctk.CTkLabel(header, text="", font=font("title", "bold"), text_color=C["text"])
        self.heading.grid(row=0, column=0, sticky="w")
        self.subheading = ctk.CTkLabel(header, text="", font=font("caption"),
                                       text_color=C["text_2"], height=16)
        self.subheading.grid(row=1, column=0, sticky="w")
        ctk.CTkButton(header, text="＋  New task", height=38, corner_radius=RADIUS["button"],
                      fg_color=C["accent"], hover_color=C["accent_hover"], text_color="white",
                      font=font("body", "bold"), command=self.controller.open_add_dialog).grid(
            row=0, column=1, rowspan=2, sticky="e")

        progress = ctk.CTkFrame(header, fg_color="transparent")
        progress.grid(row=2, column=0, columnspan=2, sticky="ew", pady=(PAD["md"], 0))
        progress.grid_columnconfigure(1, weight=1)
        self.progress_label = ctk.CTkLabel(progress, text="", font=font("body"),
                                           text_color=C["text"])
        self.progress_label.grid(row=0, column=0, padx=(0, PAD["md"]))
        self.progress_bar = ctk.CTkProgressBar(progress, height=10, corner_radius=5,
                                               fg_color=C["border"], progress_color=C["success"])
        self.progress_bar.grid(row=0, column=1, sticky="ew")
        self.percent_label = ctk.CTkLabel(progress, text="", width=44, font=font("caption"),
                                          text_color=C["text_2"], anchor="e")
        self.percent_label.grid(row=0, column=2)

        tools = ctk.CTkFrame(header, fg_color="transparent")
        tools.grid(row=3, column=0, columnspan=2, sticky="ew", pady=(PAD["md"], 0))
        tools.grid_columnconfigure(0, weight=1)
        self.search_entry = ctk.CTkEntry(
            tools, height=34, placeholder_text="🔍  Search tasks  (Ctrl+F)",
            corner_radius=RADIUS["input"], border_color=C["border"], fg_color=C["card"],
            text_color=C["text"], font=font("body"))
        self.search_entry.grid(row=0, column=0, sticky="ew", padx=(0, PAD["sm"]))
        self.search_entry.bind("<KeyRelease>", self._on_search_key)
        self.search_entry.bind("<Escape>", self._clear_search)
        ctk.CTkOptionMenu(
            tools, values=list(SORT_LABELS), width=120, height=34, fg_color=C["card"],
            button_color=C["accent"], button_hover_color=C["accent_hover"],
            text_color=C["text"], corner_radius=RADIUS["input"], font=font("body"),
            command=lambda label: self.controller.set_sort(SORT_LABELS[label])).grid(row=0, column=1)

    # ---------- search ----------
    def _on_search_key(self, _event=None):
        if self._search_job:
            self.after_cancel(self._search_job)
        self._search_job = self.after(
            SEARCH_DEBOUNCE_MS, lambda: self.controller.set_search(self.search_entry.get()))

    def _clear_search(self, _event=None):
        self.search_entry.delete(0, "end")
        self._on_search_key()

    # ---------- rendering ----------
    def show(self, view, tasks, categories, subject_id, search, progress, subtask_counts,
             selected_id) -> None:
        by_id = {c.id: c for c in categories}
        subject = by_id[subject_id].name if subject_id in by_id else None
        title = VIEW_TITLES[view] + (f" · #{subject}" if subject else "")
        self.heading.configure(text=title)
        pending = sum(not t.is_done for t in tasks)
        noun = "task" if len(tasks) == 1 else "tasks"
        self.subheading.configure(text=f"{len(tasks)} {noun} · {pending} pending")
        self._show_progress(*progress)
        self.sidebar.set_active(view)
        self.sidebar.set_subjects(categories, subject_id)
        self.task_list.render(tasks, by_id, subtask_counts, selected_id,
                              empty_message(view, subject, search.strip()))

    def _show_progress(self, done: int, total: int) -> None:
        ratio = done / total if total else 0
        self.progress_label.configure(
            text=f"{done} of {total} done today" if total else "Nothing due today")
        self.percent_label.configure(text=f"{ratio:.0%}" if total else "")
        # CTk draws a dot even at zero, so hide the fill colour until there is progress
        self.progress_bar.configure(progress_color=C["success"] if done else C["border"])
        self.progress_bar.set(ratio)
