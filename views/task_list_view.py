"""Scrollable list of task cards.

Building a card costs tens of milliseconds, so cards are kept and reused until the
task they show changes, and long lists are revealed one page at a time.
"""
from datetime import date, datetime, timedelta

import customtkinter as ctk

from config.theme import C, SIZE, SPACE, scroll_style, text
from views.components import (Chevron, Chip, CompactScroll, DashedCard, OutlineButton,
                              SectionHeader, make_clickable)
from views.task_card import DoneRow, TaskCard

PAGE_SIZE = 25
CACHE_LIMIT = 100
DUE_SOON = timedelta(days=2)
FILTERS = {"all": "All", "high": "High priority", "soon": "Due soon"}


def empty_message(view: str, subject: str | None, search: str) -> tuple[str, str]:
    """(title, line) for the empty card."""
    if search:
        return "No matches", f"Nothing matches “{search}”."
    if view == "completed":
        return "Nothing completed yet", "You've got this."
    return "All caught up!", "Nothing left here. Enjoy your break."


def keeps(task, chosen: str, now: datetime) -> bool:
    if chosen == "high":
        return task.priority == "high"
    if chosen == "soon":
        return not task.is_done and task.due_dt is not None and task.due_dt <= now + DUE_SOON
    return True


class ListHeader(ctk.CTkFrame):
    """View name and count on the left, filter chips on the right."""

    def __init__(self, master, on_filter):
        super().__init__(master, fg_color="transparent")
        self.on_filter = on_filter
        self.section = SectionHeader(self, "")
        self.section.pack(side="left")
        row = ctk.CTkFrame(self, fg_color="transparent")
        row.pack(side="right")
        self.chips = {}
        for key, label in FILTERS.items():
            chip = Chip(row, label, lambda k=key: self._choose(k))
            chip.pack(side="left", padx=(SPACE["sm"], 0))
            self.chips[key] = chip
        self.chips["all"].set_selected(True)

    def _choose(self, chosen: str) -> None:
        for key, chip in self.chips.items():
            chip.set_selected(key == chosen)
        self.on_filter(chosen)


def signature(task, category, subtasks) -> tuple:
    """Everything that affects how a card looks."""
    return (task.title, task.priority, task.due_date, task.status, bool(task.notes),
            task.recurrence, category and (category.name, category.colour), subtasks,
            task.is_overdue(), date.today())


class TaskListView(CompactScroll):
    def __init__(self, master, on_toggle, on_edit, on_delete, on_select, on_count):
        super().__init__(master, **scroll_style())
        self.grid_columnconfigure(0, weight=1)
        self.callbacks = dict(on_toggle=on_toggle, on_edit=on_edit, on_delete=on_delete,
                              on_select=on_select)
        self.on_count = on_count                # told (number, "to do" or "done")
        self.cards: dict[int, TaskCard] = {}    # on screen, in order
        self._cache: dict[int, tuple] = {}      # id -> (signature, card)
        self._more = None
        self._page_key = None
        self._limit = PAGE_SIZE
        self.filter = "all"
        self.show_done = False
        self._last = None
        self.empty = DashedCard(self, C["bg"])
        self.toggle = self._build_toggle()

    def _build_toggle(self) -> ctk.CTkFrame:
        holder = ctk.CTkFrame(self, fg_color="transparent")
        row = ctk.CTkFrame(holder, fg_color="transparent")
        row.pack(side="left")
        self.chevron = Chevron(row, C["bg"])
        self.chevron.pack(side="left", padx=SPACE["md"])
        label = ctk.CTkLabel(row, text="", **text("card_label", "secondary"))
        label.pack(side="left")
        self.toggle_label = label
        make_clickable(row, lambda: (label.configure(text_color=C["accent_text"]),
                                     self._toggle_done()),
                       lambda: label.configure(text_color=C["accent_text"]),
                       lambda: label.configure(text_color=C["secondary"]),
                       on_press=lambda: label.configure(text_color=C["heading"]))
        return holder

    def _toggle_done(self) -> None:
        self.show_done = not self.show_done
        self.chevron.turn(self.show_done)
        self.render(*self._last)

    def set_filter(self, chosen: str) -> None:
        self.filter = chosen
        self._limit = PAGE_SIZE
        self._parent_canvas.yview_moveto(0)
        self.render(*self._last)

    def render(self, tasks, categories_by_id: dict, subtask_counts: dict,
               selected_id: int | None, empty_text: tuple, page_key=None) -> None:
        if page_key != self._page_key:      # a different list: start from the top again
            self._page_key, self._limit = page_key, PAGE_SIZE
            self._parent_canvas.yview_moveto(0)
        self._last = (tasks, categories_by_id, subtask_counts, selected_id, empty_text, page_key)
        completed_view = bool(page_key) and page_key[0] == "completed"

        now = datetime.now()
        kept = [t for t in tasks if keeps(t, self.filter, now)]
        pending = [t for t in kept if not t.is_done]
        done = [t for t in kept if t.is_done]
        self.on_count(*((len(done), "done") if completed_view else (len(pending), "to do")))
        open_done = done if completed_view or self.show_done else []
        listed = pending + open_done
        position = next((i for i, t in enumerate(listed) if t.id == selected_id), 0)
        self._limit = max(self._limit, position + 1)

        if self._more:
            self._more.destroy()
            self._more = None

        row = 0
        if not (done if completed_view else pending):
            title, line = empty_text
            if self.filter != "all" and tasks:
                title, line = "No matches", "Nothing fits this filter."
            self.empty.set_text(title, line)
            self._place(self.empty, row, sticky="ew", padx=(0, SPACE["sm"]),
                        pady=SPACE["task_gap"] // 2)
            row += 1
        else:
            self._remove(self.empty)

        shown, toggled = {}, False
        for i, task in enumerate(listed[:self._limit]):
            if i == len(pending) and not completed_view:
                row, toggled = self._place_toggle(row, len(done)), True
            category = categories_by_id.get(task.category_id)
            card = self._card(task, category, subtask_counts.get(task.id))
            card.set_selected(task.id == selected_id)
            self._place(card, row, sticky="ew", padx=(0, SPACE["sm"]), pady=SPACE["task_gap"] // 2)
            shown[task.id] = card
            row += 1
        if done and not completed_view and not toggled:
            row, toggled = self._place_toggle(row, len(done)), True
        if not toggled:
            self._remove(self.toggle)
        for task_id, card in self.cards.items():
            if task_id not in shown and card.winfo_exists():
                self._remove(card)
        self.cards = shown
        self._trim_cache()

        if len(listed) > self._limit:
            more = min(PAGE_SIZE, len(listed) - self._limit)
            self._more = OutlineButton(
                self, f"Show {more} more  ({len(listed) - self._limit} hidden)", self._show_more)
            self._more.grid(row=row, column=0, pady=SPACE["md"])

    def _place(self, widget, row: int, **options) -> None:
        """grid() only when the position changes, so unchanged rows are not redrawn."""
        if widget.__dict__.get("_row") != row:
            widget._row = row
            widget.grid(row=row, column=0, **options)

    def _remove(self, widget) -> None:
        if widget.__dict__.get("_row") is not None:
            widget._row = None
            widget.grid_remove()

    def _place_toggle(self, row: int, count: int) -> int:
        self.toggle_label.configure(text=f"Completed ({count})")
        self._place(self.toggle, row, sticky="ew", pady=SPACE["md"])
        return row + 1

    def _card(self, task, category, subtasks):
        key = signature(task, category, subtasks)
        cached = self._cache.get(task.id)
        if cached and cached[0] == key and not cached[1].stale:
            return cached[1]
        if cached:
            cached[1].destroy()
        kind = DoneRow if task.is_done else TaskCard
        card = kind(self, task, category, subtasks, False, **self.callbacks)
        self._cache[task.id] = (key, card)
        return card

    def _trim_cache(self) -> None:
        hidden = [i for i in self._cache if i not in self.cards]
        for task_id in hidden[:max(0, len(self._cache) - CACHE_LIMIT)]:
            self._cache.pop(task_id)[1].destroy()

    def _show_more(self) -> None:
        self._limit += PAGE_SIZE
        self.render(*self._last)

    def set_selected(self, task_id: int | None) -> None:
        for card_id, card in self.cards.items():
            card.set_selected(card_id == task_id)

    def animate_completion(self, task_id: int, on_done) -> None:
        card = self.cards.get(task_id)
        if isinstance(card, TaskCard):
            card.animate_completion(self, on_done)
        else:
            on_done()
