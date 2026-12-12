"""Stats page: headline tiles and two bar charts."""
import customtkinter as ctk

from config.theme import C, PAD, RADIUS, font, resolve


class StatsView(ctk.CTkFrame):
    def __init__(self, master):
        super().__init__(master, fg_color="transparent")
        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(1, weight=1)
        ctk.CTkLabel(self, text="Stats", font=font("title", "bold"), text_color=C["text"]).grid(
            row=0, column=0, sticky="w")
        self.body = ctk.CTkScrollableFrame(self, fg_color="transparent",
                                           scrollbar_button_color=C["border"],
                                           scrollbar_button_hover_color=C["accent"])
        self.body.grid(row=1, column=0, sticky="nsew", pady=(PAD["lg"], 0))
        self.body.grid_columnconfigure((0, 1), weight=1, uniform="tiles")

    def render(self, summary) -> None:
        for child in self.body.winfo_children():
            child.destroy()
        hours, minutes = divmod(summary.focus_minutes, 60)
        tiles = (
            ("Tasks completed", f"{summary.completion:.0%}", f"{summary.done} of {summary.total}"),
            ("Streak", f"{summary.streak} 🔥", "days in a row"),
            ("Done this week", str(summary.done_this_week), "last 7 days"),
            ("Focus this week", f"{hours}h {minutes}m" if hours else f"{minutes}m", "Pomodoro time"),
        )
        for i, (label, value, note) in enumerate(tiles):
            tile = self._panel(i // 2, i % 2)
            ctk.CTkLabel(tile, text=label, font=font("caption", "bold"), height=16,
                         text_color=C["text_2"]).pack(anchor="w", padx=PAD["lg"], pady=(PAD["md"], 0))
            ctk.CTkLabel(tile, text=value, font=font("title", "bold"),
                         text_color=C["text"]).pack(anchor="w", padx=PAD["lg"])
            ctk.CTkLabel(tile, text=note, font=font("caption"), height=16,
                         text_color=C["text_2"]).pack(anchor="w", padx=PAD["lg"], pady=(0, PAD["md"]))

        days = [d.strftime("%a") for d, _ in summary.done_by_day]
        self._chart(2, "Tasks completed per day", days, [n for _, n in summary.done_by_day],
                    horizontal=False, empty="Complete a task to start the chart 🌱")
        focus = summary.focus_by_subject
        self._chart(3, "Focus minutes by subject, last 7 days", [name for name, _ in focus],
                    [m for _, m in focus], horizontal=True,
                    empty="Run a Pomodoro to see where your time goes 🍅")

    def _panel(self, row: int, column: int, span: int = 1) -> ctk.CTkFrame:
        panel = ctk.CTkFrame(self.body, fg_color=C["card"], corner_radius=RADIUS["card"],
                             border_width=1, border_color=C["border"])
        panel.grid(row=row, column=column, columnspan=span, sticky="nsew",
                   padx=PAD["xs"], pady=PAD["xs"])
        return panel

    def _chart(self, row, title, labels, values, horizontal: bool, empty: str) -> None:
        panel = self._panel(row, 0, span=2)
        ctk.CTkLabel(panel, text=title, font=font("body", "bold"), text_color=C["text"]).pack(
            anchor="w", padx=PAD["lg"], pady=(PAD["md"], 0))
        if not any(values):
            ctk.CTkLabel(panel, text=empty, font=font("body"), text_color=C["text_2"]).pack(
                pady=PAD["xl"])
            return
        try:    # imported here: it is slow to load and only this page needs it
            from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
            from matplotlib.figure import Figure
        except ImportError:
            text = "\n".join(f"{label}: {value}" for label, value in zip(labels, values))
            ctk.CTkLabel(panel, text=text, font=font("body"), text_color=C["text"],
                         justify="left").pack(pady=PAD["md"])
            return

        surface, ink = resolve(C["card"]), resolve(C["text"])
        height = max(1.6, 0.42 * len(values) + 0.3) if horizontal else 2.2
        figure = Figure(figsize=(5.2, height), dpi=100, facecolor=surface, layout="constrained")
        axes = figure.add_subplot(facecolor=surface)
        positions = range(len(values))
        # one hue for every bar: the axis labels already say which is which
        style = dict(color=resolve(C["chart"]))
        if horizontal:
            bars = axes.barh(positions, values, height=0.55, **style)
            axes.set_yticks(positions, labels)
            axes.invert_yaxis()
            axes.set_xticks([])
            axes.set_xlim(0, max(values) * 1.15)
        else:
            bars = axes.bar(positions, values, width=0.5, **style)
            axes.set_xticks(positions, labels)
            axes.set_yticks([])
            axes.set_ylim(0, max(values) * 1.2)
        # values are written on the bars, so no value axis or gridlines are needed
        axes.bar_label(bars, labels=[str(v) if v else "" for v in values], padding=3,
                       color=ink, fontsize=9)
        axes.tick_params(length=0, colors=ink, labelsize=9)
        for side, spine in axes.spines.items():
            spine.set_visible(side == ("left" if horizontal else "bottom"))
            spine.set_color(resolve(C["border"]))

        canvas = FigureCanvasTkAgg(figure, master=panel)
        widget = canvas.get_tk_widget()
        widget.configure(background=surface, highlightthickness=0, height=int(height * 100))
        widget.pack(fill="x", padx=PAD["md"], pady=PAD["sm"])
        canvas.draw_idle()
