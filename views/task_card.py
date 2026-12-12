"""Reusable task card: priority stripe, checkbox, title, due date, subject chip, actions."""
from datetime import datetime

import customtkinter as ctk

from config.theme import C, INK, PAD, RADIUS, font, resolve
from views.hover import bind_hover, bind_tree

FADE_STEPS = 8
FADE_MS = 35
STRIKE_HOLD_MS = 250


def format_due(due: datetime, now: datetime) -> str:
    delta = (due.date() - now.date()).days
    time = due.strftime("%I:%M %p").lstrip("0")
    if delta == 0:
        return f"⏰ Today {time}"
    if delta == 1:
        return f"⏰ Tomorrow {time}"
    if delta == -1:
        return f"⚠ Yesterday {time}"
    if 1 < delta < 7:
        return f"📅 {due.strftime('%a')} {time}"
    return f"📅 {due.strftime('%d %b')} {time}"


def blend(start: str, end: str, t: float) -> str:
    """Mix two #RRGGBB colours; t=0 gives start, t=1 gives end."""
    a, b = (tuple(int(c[i:i + 2], 16) for i in (1, 3, 5)) for c in (start, end))
    return "#" + "".join(f"{round(x + (y - x) * t):02X}" for x, y in zip(a, b))


class TaskCard(ctk.CTkFrame):
    def __init__(self, master, task, category, subtasks, selected,
                 on_toggle, on_edit, on_delete, on_select):
        overdue = task.is_overdue()
        self.bg = C["overdue_bg"] if overdue else C["card"]
        super().__init__(master, fg_color=self.bg, corner_radius=RADIUS["card"], border_width=1)
        self.task = task
        self.stale = False      # set once faded, so it is never reused
        self.set_selected(selected)
        self.grid_columnconfigure(2, weight=1)
        self._faders = []   # (widget, option, start colour) used by the completion animation

        # priority stripe
        stripe = ctk.CTkFrame(self, width=6, height=10, corner_radius=3, fg_color=C[task.priority])
        stripe.grid(row=0, column=0, rowspan=2, sticky="ns", padx=(PAD["sm"], 0), pady=PAD["sm"])
        self._faders.append((stripe, "fg_color", C[task.priority]))

        # checkbox
        self.check = ctk.CTkCheckBox(
            self, text="", width=24, checkbox_width=22, checkbox_height=22,
            corner_radius=6, border_color=C["accent"], fg_color=C["accent"],
            hover_color=C["accent_hover"], command=lambda: on_toggle(task.id))
        if task.is_done:
            self.check.select()
        self.check.grid(row=0, column=1, rowspan=2, padx=(PAD["md"], PAD["xs"]))

        # title
        title_colour = C["text_done"] if task.is_done else C["text"]
        self.title_label = ctk.CTkLabel(
            self, text=task.title, anchor="w", justify="left", wraplength=360,
            font=font("body", "bold", overstrike=task.is_done), text_color=title_colour)
        self.title_label.grid(row=0, column=2, sticky="ew", pady=(PAD["md"], 0))
        self._faders.append((self.title_label, "text_color", title_colour))

        # meta row: subject chip, subtask count, notes marker
        meta = ctk.CTkFrame(self, fg_color="transparent", height=4)
        meta.grid(row=1, column=2, sticky="w", pady=(2, PAD["md"]))
        if category:
            chip = ctk.CTkLabel(meta, text=f"#{category.name}", fg_color=category.colour,
                                corner_radius=8, text_color=INK, font=font("caption"),
                                height=20, padx=PAD["sm"])
            chip.pack(side="left", padx=(0, PAD["sm"]))
            self._faders.append((chip, "fg_color", category.colour))
        extras = []
        if subtasks:
            extras.append(f"☑ {subtasks[0]}/{subtasks[1]} subtasks")
        if task.recurrence:
            extras.append(f"🔁 {task.recurrence}")
        if task.notes:
            extras.append("📝")
        if extras:
            ctk.CTkLabel(meta, text="   ".join(extras), font=font("caption"), height=20,
                         text_color=C["text_2"]).pack(side="left")

        # due label
        if task.due_dt:
            colour = C["overdue_text"] if overdue else (C["text_done"] if task.is_done else C["text_2"])
            due = ctk.CTkLabel(self, text=format_due(task.due_dt, datetime.now()),
                               font=font("caption"), text_color=colour)
            due.grid(row=0, column=3, sticky="e", padx=PAD["md"], pady=(PAD["md"], 0))
            self._faders.append((due, "text_color", colour))

        # actions: fixed-size slot, buttons only appear on hover
        actions = ctk.CTkFrame(self, fg_color="transparent", width=84, height=28)
        actions.grid(row=1, column=3, sticky="e", padx=PAD["sm"], pady=(0, PAD["sm"]))
        actions.pack_propagate(False)
        self._buttons = [
            ctk.CTkButton(actions, text=icon, width=36, height=26, corner_radius=6,
                          fg_color="transparent", hover_color=C["border"], text_color=C["text_2"],
                          command=lambda f=cb: f(task.id))
            for icon, cb in (("✏️", on_edit), ("🗑️", on_delete))]

        bind_tree(self, "<Button-1>", lambda e: on_select(task.id),
                  skip=(ctk.CTkCheckBox, ctk.CTkButton))
        for button in self._buttons:
            button.pack(side="left", padx=1)
        bind_hover(self, self._hover_on, self._hover_off)
        self._hover_off()

    def set_selected(self, selected: bool) -> None:
        self.configure(border_color=C["accent"] if selected else C["border"],
                       border_width=2 if selected else 1)

    def _hover_on(self):
        if self.bg == C["card"]:
            self.configure(fg_color=C["card_hover"])
        for button in self._buttons:
            button.pack(side="left", padx=1)

    def _hover_off(self):
        self.configure(fg_color=self.bg)
        for button in self._buttons:
            button.pack_forget()

    def animate_completion(self, scheduler, on_done) -> None:
        """Strike through, then fade into the background. `scheduler` outlives the card."""
        self.stale = True
        self.check.configure(state="disabled")
        self.title_label.configure(font=font("body", "bold", overstrike=True),
                                   text_color=C["text_done"])
        self._faders = [(w, o, C["text_done"] if w is self.title_label else c)
                        for w, o, c in self._faders]

        def step(i: int):
            if not self.winfo_exists():     # list was redrawn meanwhile
                return
            if i > FADE_STEPS:
                on_done()
                return
            t = i / FADE_STEPS
            page = resolve(C["bg"])
            self.configure(fg_color=blend(resolve(self.bg), page, t),
                           border_color=blend(resolve(C["border"]), page, t))
            for widget, option, start in self._faders:
                widget.configure(**{option: blend(resolve(start), page, t)})
            scheduler.after(FADE_MS, lambda: step(i + 1))

        scheduler.after(STRIKE_HOLD_MS, lambda: step(1))
