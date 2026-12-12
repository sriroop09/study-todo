"""Scrollable list of task cards."""
import customtkinter as ctk

from config.theme import C, PAD, font
from views.task_card import TaskCard

EMPTY_MESSAGES = {
    "today": "All caught up! 🌸 Enjoy your break.",
    "upcoming": "Nothing due in the next 7 days ✨",
    "all": "No tasks yet. Click ＋ New task to add one 🌱",
    "completed": "Nothing completed yet. You've got this 💪",
}


class TaskListView(ctk.CTkScrollableFrame):
    def __init__(self, master, on_toggle, on_edit, on_delete):
        super().__init__(master, fg_color="transparent",
                         scrollbar_button_color=C["border"],
                         scrollbar_button_hover_color=C["accent"])
        self.grid_columnconfigure(0, weight=1)
        self.callbacks = dict(on_toggle=on_toggle, on_edit=on_edit, on_delete=on_delete)

    def render(self, tasks, categories_by_id: dict, view: str) -> None:
        # destroy old cards before redrawing (avoids slowdown)
        for child in self.winfo_children():
            child.destroy()

        if not tasks:
            ctk.CTkLabel(self, text=EMPTY_MESSAGES.get(view, ""), font=font("section"),
                         text_color=C["text_2"]).grid(row=0, column=0, pady=80)
            return

        for i, task in enumerate(tasks):
            card = TaskCard(self, task, categories_by_id.get(task.category_id), **self.callbacks)
            card.grid(row=i, column=0, sticky="ew", padx=(0, PAD["sm"]), pady=PAD["xs"])
