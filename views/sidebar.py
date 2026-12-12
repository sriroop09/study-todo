"""Left sidebar: navigation views + subject list."""
import customtkinter as ctk

from config.theme import C, PAD, RADIUS, font

NAV_ITEMS = [("today", "☀  Today"), ("upcoming", "📅  Upcoming"),
             ("all", "📋  All"), ("completed", "✅  Done")]


class Sidebar(ctk.CTkFrame):
    def __init__(self, master, on_select_view):
        super().__init__(master, fg_color=C["sidebar"], corner_radius=0, width=210)
        self.grid_propagate(False)
        self.on_select_view = on_select_view
        self.nav_buttons: dict[str, ctk.CTkButton] = {}

        ctk.CTkLabel(self, text="🌸 Study To-Do", font=font("section", "bold"),
                     text_color=C["text"]).pack(anchor="w", padx=PAD["lg"], pady=(PAD["xl"], PAD["lg"]))

        for key, label in NAV_ITEMS:
            btn = ctk.CTkButton(
                self, text=label, anchor="w", height=36, corner_radius=RADIUS["button"],
                font=font("body"), fg_color="transparent", text_color=C["text"],
                hover_color=C["border"], command=lambda k=key: self.on_select_view(k))
            btn.pack(fill="x", padx=PAD["sm"], pady=2)
            self.nav_buttons[key] = btn

        ctk.CTkLabel(self, text="SUBJECTS", font=font("caption", "bold"),
                     text_color=C["text_2"]).pack(anchor="w", padx=PAD["lg"], pady=(PAD["xl"], PAD["xs"]))
        self.subjects_frame = ctk.CTkFrame(self, fg_color="transparent")
        self.subjects_frame.pack(fill="x", padx=PAD["sm"])

    def set_active(self, view: str) -> None:
        for key, btn in self.nav_buttons.items():
            btn.configure(fg_color=C["accent"] if key == view else "transparent")

    def set_subjects(self, categories) -> None:
        for child in self.subjects_frame.winfo_children():
            child.destroy()
        for cat in categories:
            row = ctk.CTkFrame(self.subjects_frame, fg_color="transparent")
            row.pack(fill="x", pady=2, padx=PAD["sm"])
            ctk.CTkLabel(row, text="●", text_color=cat.colour, font=font("section"),
                         width=18).pack(side="left")
            ctk.CTkLabel(row, text=cat.name, text_color=C["text"],
                         font=font("body")).pack(side="left", padx=PAD["xs"])
