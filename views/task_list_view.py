"""Scrollable list of task cards.

Building a card costs tens of milliseconds, so cards are kept and reused until the
task they show changes, and long lists are revealed one page at a time.
"""
from datetime import date

import customtkinter as ctk

from config.theme import C, PAD, RADIUS, font
from views.task_card import TaskCard

PAGE_SIZE = 25
CACHE_LIMIT = 100

EMPTY_MESSAGES = {
    "today": "All caught up! 🌸 Enjoy your break.",
    "upcoming": "Nothing due in the next 7 days ✨",
    "all": "No tasks yet. Use quick add above to create one 🌱",
    "completed": "Nothing completed yet. You've got this 💪",
}


def empty_message(view: str, subject: str | None, search: str) -> str:
    if search:
        return f"No matches for “{search}” 🔍"
    if subject:
        return f"Nothing here for #{subject} 🌿"
    return EMPTY_MESSAGES.get(view, "")


def signature(task, category, subtasks) -> tuple:
    """Everything that affects how a card looks."""
    return (task.title, task.priority, task.due_date, task.status, bool(task.notes),
            task.recurrence, category and (category.name, category.colour), subtasks,
            task.is_overdue(), date.today())


class TaskListView(ctk.CTkScrollableFrame):
    def __init__(self, master, on_toggle, on_edit, on_delete, on_select):
        super().__init__(master, fg_color="transparent",
                         scrollbar_button_color=C["border"],
                         scrollbar_button_hover_color=C["accent"])
        self.grid_columnconfigure(0, weight=1)
        self.callbacks = dict(on_toggle=on_toggle, on_edit=on_edit, on_delete=on_delete,
                              on_select=on_select)
        self.cards: dict[int, TaskCard] = {}    # on screen, in order
        self._cache: dict[int, tuple] = {}      # id -> (signature, card)
        self._extras = []                       # empty message / "show more"
        self._page_key = None
        self._limit = PAGE_SIZE

    def render(self, tasks, categories_by_id: dict, subtask_counts: dict,
               selected_id: int | None, empty_text: str, page_key=None) -> None:
        if page_key != self._page_key:      # a different list: start from the top again
            self._page_key, self._limit = page_key, PAGE_SIZE
            self._parent_canvas.yview_moveto(0)
        self._last = (tasks, categories_by_id, subtask_counts, selected_id, empty_text, page_key)
        position = next((i for i, t in enumerate(tasks) if t.id == selected_id), 0)
        self._limit = max(self._limit, position + 1)

        for widget in self._extras:
            widget.destroy()
        self._extras = []

        shown = {}
        for row, task in enumerate(tasks[:self._limit]):
            category = categories_by_id.get(task.category_id)
            card = self._card(task, category, subtask_counts.get(task.id))
            card.set_selected(task.id == selected_id)
            card.grid(row=row, column=0, sticky="ew", padx=(0, PAD["sm"]), pady=PAD["xs"])
            shown[task.id] = card
        for task_id, card in self.cards.items():
            if task_id not in shown and card.winfo_exists():
                card.grid_remove()
        self.cards = shown
        self._trim_cache()

        if not tasks:
            self._extra(ctk.CTkLabel(self, text=empty_text, font=font("section"), wraplength=380,
                                     text_color=C["text_2"]), row=0, pady=80)
        elif len(tasks) > self._limit:
            more = min(PAGE_SIZE, len(tasks) - self._limit)
            self._extra(ctk.CTkButton(
                self, text=f"Show {more} more  ({len(tasks) - self._limit} hidden)", height=34,
                corner_radius=RADIUS["button"], fg_color="transparent", hover_color=C["border"],
                text_color=C["text_2"], font=font("body"), command=self._show_more),
                row=self._limit, pady=PAD["sm"])

    def _card(self, task, category, subtasks) -> TaskCard:
        key = signature(task, category, subtasks)
        cached = self._cache.get(task.id)
        if cached and cached[0] == key and not cached[1].stale:
            return cached[1]
        if cached:
            cached[1].destroy()
        card = TaskCard(self, task, category, subtasks, False, **self.callbacks)
        self._cache[task.id] = (key, card)
        return card

    def _trim_cache(self) -> None:
        hidden = [i for i in self._cache if i not in self.cards]
        for task_id in hidden[:max(0, len(self._cache) - CACHE_LIMIT)]:
            self._cache.pop(task_id)[1].destroy()

    def _extra(self, widget, row: int, pady: int) -> None:
        widget.grid(row=row, column=0, pady=pady)
        self._extras.append(widget)

    def _show_more(self) -> None:
        self._limit += PAGE_SIZE
        self.render(*self._last)

    def set_selected(self, task_id: int | None) -> None:
        for card_id, card in self.cards.items():
            card.set_selected(card_id == task_id)

    def animate_completion(self, task_id: int, on_done) -> None:
        card = self.cards.get(task_id)
        if card:
            card.animate_completion(self, on_done)
        else:
            on_done()
