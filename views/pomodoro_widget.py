"""Pomodoro clock and controls, plus the next-exam reminder underneath."""
import customtkinter as ctk

from config.theme import C, PAD, RADIUS, font


class PomodoroWidget(ctk.CTkFrame):
    def __init__(self, master, on_toggle, on_stop):
        super().__init__(master, fg_color=C["bg"], corner_radius=RADIUS["card"])
        self.clock = ctk.CTkLabel(self, text="🍅 25:00", font=font("title", "bold"),
                                  text_color=C["text"])
        self.clock.pack(pady=(PAD["sm"], 0))
        self.caption = ctk.CTkLabel(self, text="", font=font("caption"), height=16,
                                    text_color=C["text_2"], wraplength=230)
        self.caption.pack()
        row = ctk.CTkFrame(self, fg_color="transparent")
        row.pack(pady=PAD["sm"])
        self.start = ctk.CTkButton(
            row, text="Start", width=90, height=30, corner_radius=RADIUS["button"],
            fg_color=C["accent"], hover_color=C["accent_hover"], text_color="white",
            font=font("body", "bold"), command=on_toggle)
        self.start.pack(side="left", padx=PAD["xs"])
        self.stop = ctk.CTkButton(
            row, text="Reset", width=70, height=30, corner_radius=RADIUS["button"],
            fg_color="transparent", hover_color=C["border"], text_color=C["text_2"],
            font=font("body"), command=on_stop)
        self.stop.pack(side="left", padx=PAD["xs"])
        self.exam = ctk.CTkLabel(self, text="", font=font("caption"), height=16,
                                 text_color=C["text_2"], wraplength=230)

    def update_timer(self, remaining: int, state: str, phase: str, title: str | None) -> None:
        minutes, seconds = divmod(remaining, 60)
        icon = "☕" if phase == "break" else "🍅"
        self.clock.configure(text=f"{icon} {minutes:02d}:{seconds:02d}")
        if phase == "break":
            caption = "Break time, stretch a little"
        elif title:
            caption = f"Focusing on {title}" if state == "running" else f"Linked to {title}"
        else:
            caption = "Ctrl+P to start or pause"
        self.caption.configure(text=caption)
        self.start.configure(text={"idle": "Start", "running": "Pause", "paused": "Resume"}[state])
        self.stop.configure(state="disabled" if state == "idle" else "normal")

    def set_exam(self, text: str) -> None:
        if text:
            self.exam.configure(text=text)
            self.exam.pack(pady=(0, PAD["sm"]))
        else:
            self.exam.pack_forget()
