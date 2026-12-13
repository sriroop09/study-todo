"""Stats page: headline tiles and two bar charts."""
import customtkinter as ctk

from config.theme import (C, CHART, FONT_ROLES, SPACE, SUBJECT_COLOURS, SUBJECT_STYLES, chart_font, resolve,
                          scroll_style, text)
from views.components import Card, IconTile, SectionHeader, CompactScroll


class StatsView(ctk.CTkFrame):
    def __init__(self, master):
        super().__init__(master, fg_color="transparent")
        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(1, weight=1)
        ctk.CTkLabel(self, text="Stats", **text("h1", "heading")).grid(
            row=0, column=0, sticky="w")
        self.body = CompactScroll(self, **scroll_style())
        self.body.grid(row=1, column=0, sticky="nsew", pady=(SPACE["section"], 0))
        self.body.grid_columnconfigure((0, 1), weight=1, uniform="tiles")

    def render(self, summary) -> None:
        for child in self.body.winfo_children():
            child.destroy()
        hours, minutes = divmod(summary.focus_minutes, 60)
        tiles = (
            ("✅", "Lab", "Tasks completed", f"{summary.completion:.0%}",
             f"{summary.done} of {summary.total}"),
            ("🔥", "Thermo", "Streak", str(summary.streak), "days in a row"),
            ("📅", "OS", "Done this week", str(summary.done_this_week), "last 7 days"),
            ("🍅", "DBMS", "Focus this week",
             f"{hours}h {minutes}m" if hours else f"{minutes}m", "Pomodoro time"),
        )
        for i, (icon, palette, label, value, note) in enumerate(tiles):
            tile = self._panel(i // 2, i % 2).body
            top = ctk.CTkFrame(tile, fg_color="transparent")
            top.pack(fill="x")
            fill, ink, _dot = SUBJECT_STYLES[palette]
            IconTile(top, icon, fill, fg=ink).pack(side="left")
            ctk.CTkLabel(top, text=label, **text("meta_lg", "secondary")).pack(
                side="left", padx=SPACE["md"])
            ctk.CTkLabel(tile, text=value, **text("number", "heading")).pack(
                anchor="w", pady=(SPACE["md"], 0))
            ctk.CTkLabel(tile, text=note, **text("meta", "secondary")).pack(anchor="w")

        days = [d.strftime("%a") for d, _ in summary.done_by_day]
        self._chart(2, ("Completed per day", "last 7 days"), days, [n for _, n in summary.done_by_day],
                    horizontal=False, empty="Complete a task to start the chart 🌱")
        focus = summary.focus_by_subject
        self._chart(3, ("Focus by subject", "minutes, last 7 days"), [name for name, _ in focus],
                    [m for _, m in focus], horizontal=True,
                    empty="Run a Pomodoro to see where your time goes 🍅")

    def _panel(self, row: int, column: int, span: int = 1) -> Card:
        panel = Card(self.body)
        gap = SPACE["list"] // 2
        panel.grid(row=row, column=column, columnspan=span, sticky="nsew", pady=gap,
                   padx=(gap if column else 0, SPACE["sm"] if column + span == 2 else gap))
        return panel

    def _chart(self, row, title, labels, values, horizontal: bool, empty: str) -> None:
        panel = self._panel(row, 0, span=2).body
        SectionHeader(panel, *title).pack(anchor="w")
        if not any(values):
            ctk.CTkLabel(panel, text=empty, **text("body", "secondary")).pack(pady=SPACE["section"])
            return
        try:    # imported here: it is slow to load and only this page needs it
            from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
            from matplotlib.figure import Figure
        except ImportError:
            lines = "\n".join(f"{label}: {value}" for label, value in zip(labels, values))
            ctk.CTkLabel(panel, text=lines, justify="left", **text()).pack(pady=SPACE["lg"])
            return

        surface, ink = resolve(C["card"]), resolve(C["body"])
        height = (max(CHART["min_height"], CHART["row_height"] * len(values) + CHART["row_extra"])
                  if horizontal else CHART["height"])
        figure = Figure(figsize=(CHART["width"], height), dpi=CHART["dpi"], facecolor=surface,
                        layout="constrained")
        axes = figure.add_subplot(facecolor=surface)
        positions = range(len(values))
        # one hue for every bar: the axis labels already say which is which
        style = dict(color=SUBJECT_COLOURS["DSA"])
        if horizontal:
            bars = axes.barh(positions, values, height=CHART["bar_h"], **style)
            axes.set_yticks(positions, labels)
            axes.invert_yaxis()
            axes.set_xticks([])
            axes.set_xlim(0, max(values) * CHART["room_x"])
        else:
            bars = axes.bar(positions, values, width=CHART["bar_w"], **style)
            axes.set_xticks(positions, labels)
            axes.set_yticks([])
            axes.set_ylim(0, max(values) * CHART["room_y"])
        # values are written on the bars, so no value axis or gridlines are needed
        family = chart_font()
        size = FONT_ROLES["meta"][0] * 72 / CHART["dpi"]     # the same px as other small text
        axes.bar_label(bars, labels=[str(v) if v else "" for v in values],
                       padding=CHART["label_pad"], color=ink, fontsize=size,
                       fontfamily=family)
        axes.tick_params(length=0, colors=ink, labelsize=size, labelfontfamily=family)
        for side, spine in axes.spines.items():
            spine.set_visible(side == ("left" if horizontal else "bottom"))
            spine.set_color(resolve(C["card_border"]))

        canvas = FigureCanvasTkAgg(figure, master=panel)
        widget = canvas.get_tk_widget()
        widget.configure(background=surface, highlightthickness=0,
                         height=int(height * CHART["dpi"]))
        widget.pack(fill="x", pady=(SPACE["lg"], 0))
        canvas.draw_idle()
