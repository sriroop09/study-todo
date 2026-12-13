"""Small animations driven by Tk's after(); nothing here ever sleeps or blocks."""
import tkinter
from time import perf_counter

from config.theme import resolve

FRAME_MS = 15
# (share of the duration, scale) for pop()
POP_FRAMES = ((0.0, 0.6), (0.6, 1.15), (1.0, 1.0))


def blend(start: str, end: str, t: float) -> str:
    """Mix two #RRGGBB colours; t=0 gives start, t=1 gives end."""
    a, b = (tuple(int(c[i:i + 2], 16) for i in (1, 3, 5)) for c in (start, end))
    return "#" + "".join(f"{round(x + (y - x) * t):02X}" for x, y in zip(a, b))


def cancel(widget, key: str) -> None:
    job = widget.__dict__.setdefault("_tweens", {}).pop(key, None)
    if job:
        widget.after_cancel(job)


def _run(widget, key: str, ms: int, step, done=None) -> None:
    """Call step(0..1) until `ms` has passed. A new run with the same key replaces the old."""
    cancel(widget, key)
    jobs = widget.__dict__["_tweens"]
    began = perf_counter()

    def tick():
        jobs.pop(key, None)
        try:
            if not widget.winfo_exists():
                return
        except tkinter.TclError:        # the window has gone
            return
        t = min(1.0, (perf_counter() - began) * 1000 / ms)
        step(t)
        if t < 1:
            jobs[key] = widget.after(FRAME_MS, tick)
        elif done:
            done()

    tick()


def _ease(t: float) -> float:
    return 1 - (1 - t) ** 2


def fade_color(widget, from_, to, ms: int = 120, option: str = "fg_color", on_step=None) -> None:
    """Fade one colour option. `from_` and `to` may be (light, dark) pairs."""
    shades = widget.__dict__.setdefault("_shades", {})
    start, end = shades.get(option) or resolve(from_), resolve(to)

    def put(colour):
        widget.configure(**{option: colour})
        if on_step:
            on_step(colour)

    def step(t):
        shades[option] = blend(start, end, _ease(t))
        put(shades[option])

    def finish():
        shades.pop(option, None)
        put(to)     # the pair again, so a change of appearance is still followed

    _run(widget, option, ms, step, finish)


def pop(widget, ms: int = 250) -> None:
    """Grow a check from 60% past full size and settle it. Needs widget.set_zoom()."""
    def step(t):
        for (t0, z0), (t1, z1) in zip(POP_FRAMES, POP_FRAMES[1:]):
            if t <= t1:
                widget.set_zoom(z0 + (z1 - z0) * _ease((t - t0) / (t1 - t0)))
                return

    _run(widget, "pop", ms, step)


def slide(widget, from_y: int, to_y: int, ms: int = 200, done=None) -> None:
    """Move a placed widget vertically."""
    _run(widget, "slide", ms,
         lambda t: widget.place(y=round(from_y + (to_y - from_y) * _ease(t))), done)


def animate_value(setter, from_: float, to: float, ms: int = 400, widget=None) -> None:
    """Feed setter() the values between from_ and to. `widget` defaults to the setter's owner."""
    widget = widget or setter.__self__
    if from_ == to:
        cancel(widget, "value")
        setter(to)
        return
    _run(widget, "value", ms, lambda t: setter(from_ + (to - from_) * _ease(t)))
