"""Floating sidebar: brand, navigation, subjects (click to filter) and the streak card."""
import customtkinter as ctk

from config.theme import (C, RADIUS, SIZE, SPACE, font, icon_button, pill, scroll_style,
                          subject_style, text)
from views.animations import cancel, fade_color
from views.components import Button, ClampLabel, pressed, Card, CompactScroll, Dot, IconTile, Pill, make_clickable

NAV_ITEMS = [("today", "☀", "Today"), ("upcoming", "📅", "Upcoming"), ("all", "📋", "All tasks"),
             ("completed", "✅", "Completed"), ("exams", "🎓", "Exams"), ("stats", "📊", "Stats"),
             ("settings", "⚙", "Settings")]
STREAK_BARS = 7


class NavItem(ctk.CTkFrame):
    def __init__(self, master, icon: str, label: str, command):
        super().__init__(master, height=SIZE["nav_h"], corner_radius=RADIUS["button"],
                         fg_color=C["sidebar"])
        self.pack_propagate(False)
        self.active = False
        self.count = None
        self._shown = C["sidebar"]
        self.icon = ctk.CTkLabel(self, text=icon, width=SIZE["nav_icon_w"], **text("nav", "nav_text"))
        self.icon.pack(side="left", padx=(SPACE["lg"], SPACE["md"]))
        self.label = ctk.CTkLabel(self, text=label, **text("nav", "nav_text"))
        self.label.pack(side="left")
        self.command = command
        make_clickable(self, self._release, self._enter, self._leave, on_press=self._press)

    def _press(self) -> None:
        cancel(self, "fg_color")
        self.__dict__.get("_shades", {}).pop("fg_color", None)
        self._shown = pressed(C["card"] if self.active else C["sidebar"])
        self.configure(fg_color=self._shown)

    def _release(self) -> None:
        self._enter() if not self.active else self._fade(C["card"])
        self.command()

    def _fade(self, colour) -> None:
        previous, self._shown = self._shown, colour
        if previous != colour:
            fade_color(self, previous, colour)

    def _enter(self):
        if not self.active:
            self._fade(C["nav_hover"])

    def _leave(self):
        self._fade(C["card"] if self.active else C["sidebar"])

    def set_active(self, active: bool) -> None:
        self.active = active
        colour = C["accent_text"] if active else C["nav_text"]
        self.icon.configure(text_color=colour)
        self.label.configure(text_color=colour)
        self._leave()
        self._paint_count()

    def set_count(self, count: int) -> None:
        if not count:
            if self.count:
                self.count.pack_forget()
            return
        if not self.count:
            self.count = Pill(self, "", C["nav_hover"], C["secondary"])
            make_clickable(self.count, self._release, on_press=self._press)
        self.count.label.configure(text=str(count))
        if not self.count.winfo_manager():
            self.count.pack(side="right", padx=SPACE["lg"])
        self._paint_count()

    def _paint_count(self):
        if self.count:
            self.count.configure(fg_color=C["track"] if self.active else C["nav_hover"])
            self.count.label.configure(
                text_color=C["accent_text"] if self.active else C["secondary"])


class Sidebar(ctk.CTkFrame):
    def __init__(self, master, on_select_view, on_select_subject, on_add_subject,
                 on_delete_subject):
        super().__init__(master, fg_color=C["sidebar"], corner_radius=RADIUS["sidebar"],
                         width=SIZE["sidebar_w"])
        self.pack_propagate(False)
        self.on_select_view = on_select_view
        self.on_select_subject = on_select_subject
        self.on_delete_subject = on_delete_subject
        self.nav_items: dict[str, NavItem] = {}
        self.subject_counts: dict[int, int] = {}
        self._rows: dict[int, tuple] = {}       # id -> (look, row, count label)

        inner = ctk.CTkFrame(self, fg_color="transparent")
        inner.pack(fill="both", expand=True, padx=SPACE["sidebar_x"], pady=SPACE["sidebar_y"])
        self._build_brand(inner)

        for key, icon, label in NAV_ITEMS:
            item = NavItem(inner, icon, label, lambda k=key: self.on_select_view(k))
            item.pack(fill="x", pady=SPACE["hair"])
            self.nav_items[key] = item

        heading = ctk.CTkFrame(inner, fg_color="transparent")
        heading.pack(fill="x", pady=(SPACE["lg"], SPACE["sm"]))
        ctk.CTkLabel(heading, text=" ".join("SUBJECTS"), **text("overline", "secondary")).pack(
            side="left", padx=SPACE["lg"])
        Button(heading, text="＋", width=SIZE["icon_sm_w"], command=on_add_subject,
                      **icon_button(hover="nav_hover")).pack(side="right", padx=SPACE["md"])

        # packed before the list so it stays pinned to the bottom
        self._build_streak(inner)
        self.subjects_frame = CompactScroll(
            inner, height=SIZE["subjects_h"],
            **(scroll_style() | {"scrollbar_button_color": C["selected_border"]}))
        self.subjects_frame.pack(fill="both", expand=True)
        self._hint = ctk.CTkLabel(
            self.subjects_frame, text="No subjects yet.\nPress ＋ to add one.", anchor="w",
            justify="left", **text("meta", "secondary"))

    def _build_brand(self, master) -> None:
        brand = ctk.CTkFrame(master, fg_color="transparent")
        brand.pack(fill="x", pady=(0, SPACE["xl"]))
        IconTile(brand, "✓", C["accent"], fg=C["on_accent"], size=SIZE["brand_tile"],
                 radius=RADIUS["brand_tile"], role="h2").pack(side="left")
        words = ctk.CTkFrame(brand, fg_color="transparent")
        words.pack(side="left", padx=(SPACE["lg"], 0))
        ctk.CTkLabel(words, text="Study To-Do", height=SIZE["brand_line_h"],
                     **text("brand", "heading")).pack(anchor="w")
        ctk.CTkLabel(words, text="Plan · Focus · Finish", height=SIZE["line_h"],
                     **text("tagline", "secondary")).pack(anchor="w")

    def _build_streak(self, master) -> None:
        card = Card(master, radius="task", padding=SPACE["lg"])
        card.pack(side="bottom", fill="x", pady=(SPACE["lg"], 0))
        title = ctk.CTkFrame(card.body, fg_color="transparent")
        title.pack(fill="x")
        ctk.CTkLabel(title, text="🔥", **text("streak", "streak_text")).pack(side="left")
        self.streak_label = ctk.CTkLabel(title, text="", **text("streak", "streak_text"))
        self.streak_label.pack(side="left", padx=(SPACE["md"], 0))

        bars = ctk.CTkFrame(card.body, fg_color="transparent")
        bars.pack(fill="x", pady=SPACE["md"])
        self.bars = []
        for i in range(STREAK_BARS):
            bars.grid_columnconfigure(i, weight=1, uniform="bars")
            bar = ctk.CTkFrame(bars, height=SIZE["bar_h"], width=0,
                               corner_radius=pill(SIZE["bar_h"]), fg_color=C["bar_off"])
            bar.grid(row=0, column=i, sticky="ew", padx=SPACE["hair"])
            self.bars.append(bar)

        ctk.CTkLabel(card.body, text="Finish today's tasks to keep it going.", anchor="w",
                     justify="left", wraplength=SIZE["wrap_streak"],
                     **text("tagline", "secondary")).pack(fill="x")

    def set_summary(self, nav_counts: dict, subject_counts: dict, streak: int) -> None:
        """Numbers for the count pills, subject rows and streak card."""
        for key, item in self.nav_items.items():
            item.set_count(nav_counts.get(key, 0))
        self.subject_counts = subject_counts
        self.streak_label.configure(text=f"{streak}-day streak")
        for i, bar in enumerate(self.bars):
            bar.configure(fg_color=C["bar_on"] if i < streak else C["bar_off"])

    def set_active(self, view: str) -> None:
        for key, item in self.nav_items.items():
            item.set_active(key == view)

    def set_subjects(self, categories, active_id: int | None) -> None:
        """Rebuild only the rows whose look changed; otherwise just update the number."""
        wanted = {c.id: (c.name, c.colour, c.id == active_id) for c in categories}
        for cat_id, (look, row, _count) in list(self._rows.items()):
            if wanted.get(cat_id) != look:
                row.destroy()
                del self._rows[cat_id]
        for cat in categories:
            if cat.id not in self._rows:
                self._rows[cat.id] = (wanted[cat.id], *self._subject_row(cat, cat.id == active_id))
            self._rows[cat.id][2].configure(text=str(self.subject_counts.get(cat.id, 0)))
        if categories:
            self._hint.pack_forget()
        else:
            self._hint.pack(fill="x", padx=SPACE["lg"], pady=SPACE["sm"])
        order = [self._rows[c.id][1] for c in categories]
        if order != self.subjects_frame.pack_slaves():
            for row in order:
                row.pack_forget()
                row.pack(fill="x", pady=SPACE["hair"])

    def _subject_row(self, cat, active: bool):
        _fill, _ink, dot_colour = subject_style(cat.name, cat.colour)
        base = C["card"] if active else C["sidebar"]
        row = ctk.CTkFrame(self.subjects_frame, height=SIZE["subject_h"], fg_color=base,
                           corner_radius=RADIUS["button"])
        row.pack_propagate(False)
        dot = Dot(row, dot_colour, base)
        dot.pack(side="left", padx=(SPACE["xl"], SPACE["lg"]))
        name = ClampLabel(row, cat.name, "subject",
                          text_color=C["accent_text"] if active else C["nav_text"])

        # the pending count makes way for the delete button while hovered
        slot = ctk.CTkFrame(row, fg_color="transparent", width=SIZE["delete_slot"],
                            height=SIZE["delete_slot"])
        slot.pack(side="right", padx=SPACE["md"])
        slot.pack_propagate(False)
        name.pack(side="left", fill="x", expand=True)   # after the slot, which keeps its room
        count = ctk.CTkLabel(slot, text="", **text("count", "secondary"))
        remove = Button(slot, text="✕", width=SIZE["delete_slot"],
                               command=lambda: self.on_delete_subject(cat.id),
                               **icon_button("meta", hover="track", height=SIZE["delete_slot"]))

        def enter():
            if not active:
                fade_color(row, base, C["nav_hover"], on_step=dot.set_background)
            count.pack_forget()
            remove.pack()

        def leave():
            if not active:
                fade_color(row, C["nav_hover"], base, on_step=dot.set_background)
            remove.pack_forget()
            count.pack(expand=True)

        def press():
            cancel(row, "fg_color")
            row.__dict__.get("_shades", {}).pop("fg_color", None)
            shade = pressed(base)
            row.configure(fg_color=shade)
            dot.set_background(shade)

        def release():
            row.configure(fg_color=base)
            dot.set_background(base)
            self.on_select_subject(cat.id)

        remove.pack()       # packed first so hover and cursor bindings cover it
        make_clickable(row, release, enter, leave, skip=(Button,), on_press=press)
        remove.pack_forget()
        count.pack(expand=True)
        return row, count
