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


def empty_message(view: str, subject: str | None, search: str) -> str:
    if search:
        return f"No matches for “{search}” 🔍"
    if subject:
        return f"Nothing here for #{subject} 🌿"
    return EMPTY_MESSAGES.get(view, "")


class TaskListView(ctk.CTkScrollableFrame):
    def __init__(self, master, on_toggle, on_edit, on_delete, on_select):
        super().__init__(master, fg_color="transparent",
                         scrollbar_button_color=C["border"],
                         scrollbar_button_hover_color=C["accent"])
        self.grid_columnconfigure(0, weight=1)
        self.callbacks = dict(on_toggle=on_toggle, on_edit=on_edit, on_delete=on_delete,
                              on_select=on_select)
        self.cards: dict[int, TaskCard] = {}

    def render(self, tasks, categories_by_id: dict, subtask_counts: dict,
               selected_id: int | None, empty_text: str) -> None:
        # destroy old cards before redrawing (avoids slowdown)
        for child in self.winfo_children():
            child.destroy()
        self.cards = {}

        if not tasks:
            ctk.CTkLabel(self, text=empty_text, font=font("section"), wraplength=380,
                         text_color=C["text_2"]).grid(row=0, column=0, pady=80)
            return

        for i, task in enumerate(tasks):
            card = TaskCard(self, task, categories_by_id.get(task.category_id),
                            subtask_counts.get(task.id), task.id == selected_id, **self.callbacks)
            card.grid(row=i, column=0, sticky="ew", padx=(0, PAD["sm"]), pady=PAD["xs"])
            self.cards[task.id] = card

    def set_selected(self, task_id: int | None) -> None:
        for card_id, card in self.cards.items():
            card.set_selected(card_id == task_id)

    def animate_completion(self, task_id: int, on_done) -> None:
        card = self.cards.get(task_id)
        if card:
            card.animate_completion(self, on_done)
        else:
            on_done()
