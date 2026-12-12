"""Main window: sidebar | task list | detail panel."""
import tkinter

import customtkinter as ctk

from config.paths import resource_path
from config.theme import C, PAD, RADIUS, font
from views.detail_panel import DetailPanel
from views.exams_view import ExamsView
from views.quick_add import QuickAdd
from views.settings_view import SettingsView
from views.sidebar import Sidebar
from views.stats_view import StatsView
from views.task_list_view import TaskListView, empty_message
from views.toast import Toast

VIEW_TITLES = {"today": "Today", "upcoming": "Upcoming", "all": "All tasks", "completed": "Completed"}
SORT_LABELS = {"Due date": "due", "Priority": "priority", "Newest": "created"}
SEARCH_DEBOUNCE_MS = 180


class MainWindow(ctk.CTk):
    def __init__(self, controller):
        super().__init__(fg_color=C["bg"])
        self.controller = controller
        self.title("Study To-Do")
        try:
            self.iconbitmap(resource_path("assets", "icon.ico"))
        except tkinter.TclError:    # missing icon or a platform without .ico support
            pass
        self.geometry("1180x720")
        self.minsize(960, 660)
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
        centre.grid_rowconfigure(2, weight=1)
        self.quick_add = QuickAdd(centre, on_preview=controller.preview_quick_add,
                                  on_submit=controller.quick_add)
        self.quick_add.grid(row=0, column=0, sticky="ew", pady=(0, PAD["md"]))
        self.header = self._build_header(centre)

        self.task_list = TaskListView(centre, on_toggle=controller.toggle_task,
                                      on_edit=controller.open_edit_dialog,
                                      on_delete=controller.delete_task,
                                      on_select=controller.select_task)
        self.task_list.grid(row=2, column=0, sticky="nsew")

        # the other pages sit on top of the task page when selected
        self.pages = {
            "exams": ExamsView(centre, on_add=controller.open_exam_dialog,
                               on_delete=controller.delete_exam),
            "stats": StatsView(centre),
            "settings": SettingsView(centre, get=controller.settings.get,
                                     on_change=controller.change_setting,
                                     on_test_notification=controller.test_notification),
        }
        for page in self.pages.values():
            page.grid(row=0, column=0, rowspan=3, sticky="nsew")
            page.grid_remove()

        # --- right: detail panel ---
        self.detail = DetailPanel(self, on_save_notes=controller.save_notes,
                                  on_add_subtask=controller.add_subtask,
                                  on_toggle_subtask=controller.toggle_subtask,
                                  on_delete_subtask=controller.delete_subtask,
                                  on_timer_toggle=controller.toggle_timer,
                                  on_timer_stop=controller.stop_timer)
        self.detail.grid(row=0, column=2, sticky="nse", padx=(0, PAD["lg"]), pady=PAD["xl"])

        self.toast = Toast(self)
        self._bind_shortcuts()
        self.protocol("WM_DELETE_WINDOW", controller.close)

    def _build_header(self, centre) -> None:
        header = ctk.CTkFrame(centre, fg_color="transparent")
        header.grid(row=1, column=0, sticky="ew", pady=(0, PAD["md"]))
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
        return header

    # ---------- keyboard ----------
    def typing(self) -> bool:
        """True while a text field has the keyboard, so plain keys belong to it."""
        try:
            return isinstance(self.focus_get(), (tkinter.Entry, tkinter.Text))
        except KeyError:        # focus is inside a popdown menu
            return False

    def _bind_shortcuts(self) -> None:
        ctl = self.controller

        def anywhere(action):
            return lambda event: action()

        def unless_typing(action):
            return lambda event: None if self.typing() else action()

        for key, action in (("n", ctl.focus_quick_add), ("f", ctl.focus_search),
                            ("p", ctl.toggle_timer)):
            self.bind(f"<Control-{key}>", anywhere(action))
            self.bind(f"<Control-{key.upper()}>", anywhere(action))     # Caps Lock
        for number, view in (("1", "today"), ("2", "upcoming"), ("3", "all")):
            self.bind(f"<Control-Key-{number}>", anywhere(lambda v=view: ctl.set_view(v)))
        self.bind("<Control-z>", unless_typing(ctl.undo))
        self.bind("<Control-Z>", unless_typing(ctl.undo))
        self.bind("<space>", unless_typing(ctl.toggle_selected))
        self.bind("<Delete>", unless_typing(ctl.delete_selected))
        self.bind("<Escape>", lambda e: self.focus_set())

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
             selected_id, sort, streak) -> None:
        self._hide_pages()
        by_id = {c.id: c for c in categories}
        subject = by_id[subject_id].name if subject_id in by_id else None
        title = VIEW_TITLES[view] + (f" · #{subject}" if subject else "")
        self.heading.configure(text=title)
        pending = sum(not t.is_done for t in tasks)
        noun = "task" if len(tasks) == 1 else "tasks"
        fire = f" · 🔥 {streak}-day streak" if streak else ""
        self.subheading.configure(text=f"{len(tasks)} {noun} · {pending} pending{fire}")
        self._show_progress(*progress)
        self.sidebar.set_active(view)
        self.sidebar.set_subjects(categories, subject_id)
        self.task_list.render(tasks, by_id, subtask_counts, selected_id,
                              empty_message(view, subject, search.strip()),
                              page_key=(view, subject_id, search, sort))

    def _hide_pages(self) -> None:
        for page in self.pages.values():
            page.grid_remove()

    def show_page(self, name, categories, subject_id, *data) -> None:
        """Show the exams, stats or settings page; `data` goes to its render()."""
        self._hide_pages()
        self.sidebar.set_active(name)
        self.sidebar.set_subjects(categories, subject_id)
        page = self.pages[name]
        page.render(*data)
        page.grid()
        page.lift()

    def _show_progress(self, done: int, total: int) -> None:
        ratio = done / total if total else 0
        self.progress_label.configure(
            text=f"{done} of {total} done today" if total else "Nothing due today")
        self.percent_label.configure(text=f"{ratio:.0%}" if total else "")
        # CTk draws a dot even at zero, so hide the fill colour until there is progress
        self.progress_bar.configure(progress_color=C["success"] if done else C["border"])
        self.progress_bar.set(ratio)
