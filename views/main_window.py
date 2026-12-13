"""Main window: sidebar | task list | detail panel."""
import tkinter
from datetime import datetime

import customtkinter as ctk

from config.paths import resource_path
from config.theme import C, SIZE, SPACE, text
from views.components import SearchBox
from views.confirm_dialog import ConfirmDialog
from views.detail_panel import DetailPanel
from views.exams_view import ExamsView
from views.quick_add import QuickAdd
from views.settings_view import SettingsView
from views.sidebar import Sidebar
from views.stats_view import StatsView
from views.summary_cards import SummaryCards
from views.task_list_view import ListHeader, TaskListView, empty_message
from views.toast import Toast

VIEW_TITLES = {"today": "Today", "upcoming": "Upcoming", "all": "All tasks", "completed": "Completed"}
SORT_LABELS = {"Due date": "due", "Priority": "priority", "Newest": "created"}
SEARCH_DEBOUNCE_MS = 180


class MainWindow(ctk.CTk):
    def __init__(self, controller):
        super().__init__(fg_color=C["bg"])
        self.attributes("-alpha", 0.0)      # shown once painted, to avoid a white first frame
        self.after(120, lambda: self.attributes("-alpha", 1.0))
        self.controller = controller
        self.title("Study To-Do")
        try:
            self.iconbitmap(resource_path("assets", "icon.ico"))
        except tkinter.TclError:    # missing icon or a platform without .ico support
            pass
        self.geometry("{}x{}".format(*SIZE["window"]))
        self.minsize(*SIZE["window_min"])
        self._search_job = None

        self.grid_columnconfigure(1, weight=1)
        self.grid_rowconfigure(0, weight=1)

        # --- left: sidebar ---
        self.sidebar = Sidebar(self, on_select_view=controller.set_view,
                               on_select_subject=controller.toggle_subject,
                               on_add_subject=controller.open_subject_dialog,
                               on_delete_subject=controller.delete_subject)
        self.sidebar.grid(row=0, column=0, sticky="nsw", padx=(SPACE["outer"], 0),
                          pady=SPACE["outer"])

        # --- centre: header + task list ---
        centre = ctk.CTkFrame(self, fg_color="transparent")
        # everything above the list stops short of its scrollbar, so right edges line up
        aligned = (0, SIZE["gutter"])
        centre.grid(row=0, column=1, sticky="nsew", padx=(SPACE["column"], 0),
                    pady=SPACE["outer"])
        centre.grid_columnconfigure(0, weight=1)
        centre.grid_rowconfigure(4, weight=1)
        self._build_header(centre)
        self.summary = SummaryCards(centre)
        self.summary.grid(row=1, column=0, sticky="ew", padx=aligned, pady=(0, SPACE["main"]))
        self.quick_add = QuickAdd(centre, on_preview=controller.preview_quick_add,
                                  on_submit=controller.quick_add,
                                  on_empty=controller.open_add_dialog)
        self.quick_add.grid(row=2, column=0, sticky="ew", padx=aligned, pady=(0, SPACE["main"]))
        self.list_header = ListHeader(
            centre, on_filter=lambda chosen: self.task_list.set_filter(chosen))
        self.list_header.grid(row=3, column=0, sticky="ew", padx=aligned,
                              pady=(0, SPACE["main"] - SPACE["task_gap"] // 2))

        self.task_list = TaskListView(centre, on_toggle=controller.toggle_task,
                                      on_edit=controller.open_edit_dialog,
                                      on_delete=controller.delete_task,
                                      on_select=controller.select_task,
                                      on_count=self._show_count)
        self.task_list.grid(row=4, column=0, sticky="nsew")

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
            page.grid(row=0, column=0, rowspan=5, sticky="nsew")
            page.grid_remove()

        # --- right: detail panel ---
        self.detail = DetailPanel(self, on_save_notes=controller.save_notes,
                                  on_add_subtask=controller.add_subtask,
                                  on_toggle_subtask=controller.toggle_subtask,
                                  on_delete_subtask=controller.delete_subtask,
                                  on_timer_toggle=controller.toggle_timer,
                                  on_timer_stop=controller.stop_timer,
                                  on_timer_phase=controller.set_timer_phase)
        self.detail.grid(row=0, column=2, sticky="nse",
                         padx=(SPACE["column"] - SIZE["gutter"], SPACE["outer"] - SIZE["gutter"]),
                         pady=SPACE["outer"])

        self.toast = Toast(self)
        self.bind("<Configure>", self._on_resize, "+")
        self._bind_shortcuts()
        self.protocol("WM_DELETE_WINDOW", controller.close)

    def _on_resize(self, event) -> None:
        if event.widget is self:    # children report here too
            height = event.height / ctk.ScalingTracker.get_window_scaling(self)
            compact = height < SIZE["compact_below"]
            self.summary.set_compact(compact)
            self.quick_add.set_compact(compact)

    def confirm(self, title: str, message: str, action: str) -> bool:
        """Ask before doing something that can't be undone."""
        return ConfirmDialog(self, title, message, action).ask()

    def _build_header(self, centre) -> None:
        header = ctk.CTkFrame(centre, fg_color="transparent")
        header.grid(row=0, column=0, sticky="ew", padx=(0, SIZE["gutter"]),
                    pady=(0, SPACE["main"]))
        header.grid_columnconfigure(1, weight=1)     # the search box gives way when narrow

        self.date_label = ctk.CTkLabel(header, text="", anchor="w", height=SIZE["line_h"],
                                       **text("date", "secondary"))
        self.date_label.grid(row=0, column=0, sticky="w")
        self.heading = ctk.CTkLabel(header, text="", anchor="w", **text("h1", "heading"))
        self.heading.grid(row=1, column=0, sticky="w")
        search = SearchBox(header, "Search tasks", SORT_LABELS,
                           lambda label: self.controller.set_sort(SORT_LABELS[label]))
        search.grid(row=0, column=1, rowspan=2, sticky="e", padx=(SPACE["card_gap"], 0))
        self.search_entry = search.entry
        self.search_entry.bind("<KeyRelease>", self._on_search_key)
        self.search_entry.bind("<Escape>", self._clear_search)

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
        self._list_title = VIEW_TITLES[view]
        if subject:
            self._list_title = f"#{subject if len(subject) <= 10 else subject[:9] + '…'}"
        now = datetime.now()
        part = "morning" if now.hour < 12 else "afternoon" if now.hour < 17 else "evening"
        self.date_label.configure(text=f"{now:%A}, {now.day} {now:%B}")
        self.heading.configure(text=f"Good {part}")
        self.summary.set_progress(*progress)
        self.sidebar.set_active(view)
        self.sidebar.set_subjects(categories, subject_id)
        self.task_list.render(tasks, by_id, subtask_counts, selected_id,
                              empty_message(view, subject, search.strip()),
                              page_key=(view, subject_id, search, sort))

    def _show_count(self, count: int, what: str) -> None:
        self.list_header.section.set(self._list_title, f"{count} {what}")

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
