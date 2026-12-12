"""Left sidebar: navigation views + subject list (click a subject to filter)."""
import customtkinter as ctk

from config.theme import C, INK, PAD, RADIUS, font
from views.hover import bind_hover, bind_tree

NAV_ITEMS = [("today", "☀  Today"), ("upcoming", "📅  Upcoming"),
             ("all", "📋  All"), ("completed", "✅  Done"), ("exams", "🎓  Exams"), ("stats", "📊  Stats"),
             ("settings", "⚙  Settings")]


class Sidebar(ctk.CTkFrame):
    def __init__(self, master, on_select_view, on_select_subject, on_add_subject,
                 on_delete_subject):
        super().__init__(master, fg_color=C["sidebar"], corner_radius=0, width=210)
        self.pack_propagate(False)
        self.on_select_view = on_select_view
        self.on_select_subject = on_select_subject
        self.on_delete_subject = on_delete_subject
        self.nav_buttons: dict[str, ctk.CTkButton] = {}

        ctk.CTkLabel(self, text="🌸 Study To-Do", font=font("section", "bold"),
                     text_color=C["text"]).pack(anchor="w", padx=PAD["lg"], pady=(PAD["xl"], PAD["lg"]))

        for key, label in NAV_ITEMS:
            btn = ctk.CTkButton(
                self, text=label, anchor="w", height=34, corner_radius=RADIUS["button"],
                font=font("body"), fg_color="transparent", text_color=C["text"],
                hover_color=C["border"], command=lambda k=key: self.on_select_view(k))
            btn.pack(fill="x", padx=PAD["sm"], pady=2)
            self.nav_buttons[key] = btn

        ctk.CTkLabel(self, text="SUBJECTS", font=font("caption", "bold"),
                     text_color=C["text_2"]).pack(anchor="w", padx=PAD["lg"], pady=(PAD["xl"], PAD["xs"]))
        ctk.CTkButton(self, text="＋  Add subject", anchor="w", height=32, fg_color="transparent",
                      hover_color=C["border"], text_color=C["text_2"], font=font("body"),
                      corner_radius=RADIUS["button"], command=on_add_subject).pack(
            side="bottom", fill="x", padx=PAD["sm"], pady=PAD["md"])
        self.subjects_frame = ctk.CTkScrollableFrame(
            self, fg_color="transparent", scrollbar_button_color=C["border"],
            scrollbar_button_hover_color=C["accent"])
        self.subjects_frame.pack(fill="both", expand=True)

    def set_active(self, view: str) -> None:
        for key, btn in self.nav_buttons.items():
            btn.configure(fg_color=C["selected"] if key == view else "transparent")

    def set_subjects(self, categories, active_id: int | None) -> None:
        for child in self.subjects_frame.winfo_children():
            child.destroy()
        for cat in categories:
            self._subject_row(cat, cat.id == active_id)

    def _subject_row(self, cat, active: bool) -> None:
        base = cat.colour if active else C["sidebar"]
        row = ctk.CTkFrame(self.subjects_frame, fg_color=base, corner_radius=RADIUS["button"])
        row.pack(fill="x", pady=1)
        ctk.CTkLabel(row, text="●", text_color=INK if active else cat.colour,
                     font=font("section"), width=18).pack(side="left", padx=(PAD["sm"], 0))
        ctk.CTkLabel(row, text=cat.name, text_color=INK if active else C["text"],
                     font=font("body", "bold" if active else "normal")).pack(
            side="left", padx=PAD["xs"])
        slot = ctk.CTkFrame(row, fg_color="transparent", width=26, height=26)
        slot.pack(side="right", padx=PAD["xs"])
        slot.pack_propagate(False)
        remove = ctk.CTkButton(slot, text="✕", width=24, height=22, fg_color="transparent",
                               hover_color=C["card"], text_color=INK if active else C["text_2"],
                               command=lambda: self.on_delete_subject(cat.id))
        remove.pack()

        bind_tree(row, "<Button-1>", lambda e: self.on_select_subject(cat.id),
                  skip=(ctk.CTkButton,))

        def enter():
            if not active:
                row.configure(fg_color=C["border"])
            remove.pack()

        def leave():
            row.configure(fg_color=base)
            remove.pack_forget()

        bind_hover(row, enter, leave)
        leave()
