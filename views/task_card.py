"""Rows of the task list: a card for a pending task, a compact row for a completed one."""
from datetime import datetime

import customtkinter as ctk

from config.theme import (BORDER, C, PRIORITY_COLOURS, SIZE, SPACE, font, icon_button, resolve,
                          subject_style, text)
from views.animations import blend, cancel, fade_color
from views.components import Button, Card, ClampLabel, FlowRow, Pill, RoundCheck, make_clickable

FADE_STEPS = 8
FADE_MS = 35
STRIKE_HOLD_MS = 250     # lets the check finish popping
FADE_HOVER_MS = 120


def due_text(due: datetime, now: datetime) -> str:
    delta = (due.date() - now.date()).days
    time = due.strftime("%I:%M %p").lstrip("0")
    day = {0: "Today", 1: "Tomorrow", -1: "Yesterday"}.get(delta)
    if day is None:
        day = due.strftime("%a" if 1 < delta < 7 else "%d %b")
    return f"{day} {time}"


def format_due(due: datetime, now: datetime) -> str:
    """due_text with the icon that says how near it is."""
    delta = (due.date() - now.date()).days
    icon = {0: "⏰", 1: "⏰", -1: "⚠"}.get(delta, "📅")
    return f"{icon} {due_text(due, now)}"


class _Row(Card):
    """What both kinds of row share: selection, hover, the hidden actions and the check."""

    def __init__(self, master, task, radius, padding, fill, edge):
        self._fill, self._edge = fill, edge
        self._selected = self._hovered = False
        super().__init__(master, radius=radius, padding=padding, fg_color=fill,
                         border_color=edge)
        self.task = task
        self.stale = False      # set once faded, so it is never reused
        self.tag = self._actions = None     # what rests in the action slot until hover
        self.bg = fill
        self._shown, self._border = fill, edge
        self.body.grid_columnconfigure(1, weight=1)

    def _finish(self, on_select, on_edit, on_delete, holder) -> None:
        """Add the hover actions to `holder` and make the whole row clickable."""
        self._actions = holder
        self._buttons = [
            Button(holder, text=icon, width=SIZE["icon_w"],
                          command=lambda f=cb: f(self.task.id), **icon_button("meta"))
            for icon, cb in (("✏", on_edit), ("🗑", on_delete))]
        for button in self._buttons:
            button.pack(side="left", padx=SPACE["xs"])
        make_clickable(self, lambda: on_select(self.task.id), self._hover_on, self._hover_off,
                       skip=(RoundCheck, ctk.CTkButton))
        self._hover_off()

    def _paint(self, colour, ms: int = 0) -> None:
        """Change the fill, fading if `ms`. The check's canvas has to follow."""
        previous, self._shown = self._shown, colour
        if ms and previous != colour:
            fade_color(self, previous, colour, ms, on_step=self.check.set_background)
        else:
            cancel(self, "fg_color")
            self.__dict__.get("_shades", {}).pop("fg_color", None)
            self.configure(fg_color=colour)
            self.check.set_background(colour)

    def _outline(self, ms: int = FADE_HOVER_MS) -> None:
        highlight = self._selected or self._hovered
        colour = C["selected_border"] if highlight else self._edge
        previous, self._border = self._border, colour
        if previous != colour:
            if ms and self.winfo_ismapped():
                fade_color(self, previous, colour, ms, option="border_color")
            else:
                self.configure(border_color=colour)

    def set_selected(self, selected: bool) -> None:
        if self.stale:
            return
        self._selected = selected
        self.bg = C["selected_bg"] if selected else self._fill
        self._paint(self.bg, FADE_HOVER_MS if self.winfo_ismapped() else 0)
        self._outline()

    def _hover_on(self):
        self._hovered = True
        self._outline()
        if self.tag:
            self.tag.pack_forget()
        self._actions.pack(side="right")
        for button in self._buttons:
            button.pack(side="left", padx=SPACE["xs"])

    def _hover_off(self):
        self._hovered = False
        self._outline()
        for button in self._buttons:
            button.pack_forget()
        if self.tag:
            self._actions.pack_forget()
            self.tag.pack(side="right", fill="x", expand=True)


class TaskCard(_Row):
    def __init__(self, master, task, category, subtasks, selected,
                 on_toggle, on_edit, on_delete, on_select):
        super().__init__(master, task, "task", (SPACE["task_y"], SPACE["task_x"]), C["card"],
                         C["card_border"])
        overdue = task.is_overdue()
        self._faders = []   # (widget, option, start colour) used by the completion animation

        self.check = RoundCheck(self.body, False, lambda: on_toggle(task.id), C["card"],
                                high=task.priority == "high")
        self.check.grid(row=0, column=0, rowspan=2, padx=(0, SPACE["card_gap"]))

        self.title_label = ClampLabel(self.body, task.title, "body_bold", lines=2,
                                      height=SIZE["title_h"], text_color=C["heading"])
        self.title_label.grid(row=0, column=1, sticky="sew")
        self._faders.append((self.title_label, "text_color", C["heading"]))

        meta = FlowRow(self.body)
        meta.grid(row=1, column=1, sticky="new", pady=(SPACE["sm"], 0))
        if category:
            fill, ink, _dot = subject_style(category.name, category.colour)
            chip = Pill(meta, f"#{category.name}", fill, ink)
            meta.add(chip)
            self._faders += [(chip, "fg_color", fill), (chip.label, "text_color", ink)]
        details = []
        if task.due_dt:
            icon = "⚠" if overdue else "🕒"
            late = PRIORITY_COLOURS["high"][1]
            details.append((f"{icon} {due_text(task.due_dt, datetime.now())}",
                            late if overdue else C["secondary"]))
        if subtasks:
            details.append((f"{subtasks[0]}/{subtasks[1]} subtasks", C["secondary"]))
        for words, colour in details:
            label = ctk.CTkLabel(meta, text=words, width=0, height=SIZE["meta_h"],
                                 font=font("meta"), text_color=colour)
            meta.add(label)
            self._faders.append((label, "text_color", colour))

        # priority on the right, with room underneath for the actions so nothing shifts
        side = ctk.CTkFrame(self.body, fg_color="transparent", width=SIZE["side_w"],
                            height=SIZE["pill_h"] + SIZE["icon_h"])
        side.grid(row=0, column=2, rowspan=2, padx=(SPACE["card_gap"], 0))
        side.pack_propagate(False)
        fill, ink = PRIORITY_COLOURS[task.priority]
        priority = Pill(side, task.priority.capitalize(), fill, ink)
        priority.pack(anchor="e")
        self._faders += [(priority, "fg_color", fill), (priority.label, "text_color", ink)]
        slot = ctk.CTkFrame(side, fg_color="transparent", width=SIZE["side_w"],
                            height=SIZE["icon_h"])
        slot.pack(side="bottom", fill="x")
        slot.pack_propagate(False)
        markers = ("🔁" if task.recurrence else "") + ("📝" if task.notes else "")
        if markers:
            self.tag = ctk.CTkLabel(slot, text=markers, anchor="e", **text("meta", "secondary"))
        actions = ctk.CTkFrame(slot, fg_color="transparent", height=SIZE["icon_h"])
        actions.pack(side="right")

        self.set_selected(selected)
        self._finish(on_select, on_edit, on_delete, actions)

    def animate_completion(self, scheduler, on_done) -> None:
        """Strike through, then fade into the background. `scheduler` outlives the card."""
        self.stale = True
        for option in ("fg_color", "border_color"):
            cancel(self, option)
        self.check.set_done(True)
        self.check.disable()
        self.title_label.configure(font=font("body_bold", overstrike=True),
                                   text_color=C["muted"])
        self._faders = [(w, o, C["muted"] if w is self.title_label else c)
                        for w, o, c in self._faders]

        def step(i: int):
            if not self.winfo_exists():     # list was redrawn meanwhile
                return
            if i > FADE_STEPS:
                on_done()
                return
            t = i / FADE_STEPS
            page = resolve(C["bg"])
            self._paint(blend(resolve(self.bg), page, t))
            self.configure(border_color=blend(resolve(C["card_border"]), page, t))
            for widget, option, start in self._faders:
                widget.configure(**{option: blend(resolve(start), page, t)})
            scheduler.after(FADE_MS, lambda: step(i + 1))

        scheduler.after(STRIKE_HOLD_MS, lambda: step(1))


class DoneRow(_Row):
    def __init__(self, master, task, category, subtasks, selected,
                 on_toggle, on_edit, on_delete, on_select):
        super().__init__(master, task, "row", (SPACE["row_y"], SPACE["row_x"]), C["done_row"],
                         C["done_row"])
        self.check = RoundCheck(self.body, True, lambda: on_toggle(task.id), C["done_row"])
        self.check.grid(row=0, column=0, padx=(0, SPACE["card_gap"]))
        ClampLabel(self.body, task.title, "body", overstrike=True, height=SIZE["title_h"],
                   text_color=C["muted"]).grid(row=0, column=1, sticky="ew")

        # the tag gives way to the actions while hovered
        side = ctk.CTkFrame(self.body, fg_color="transparent", width=SIZE["side_w"],
                            height=SIZE["icon_h"])
        side.grid(row=0, column=2, padx=(SPACE["card_gap"], 0))
        side.pack_propagate(False)
        name = category.name if category else ""
        tag = f"#{name if len(name) <= 9 else name[:8] + '…'}" if name else ""
        self.tag = ctk.CTkLabel(side, text=tag, anchor="e", **text("meta", "muted"))
        actions = ctk.CTkFrame(side, fg_color="transparent", height=SIZE["icon_h"])
        actions.pack(side="right")

        self.set_selected(selected)
        self._finish(on_select, on_edit, on_delete, actions)
