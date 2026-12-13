"""Pomodoro state machine. No widgets: the caller supplies `.after`-style scheduling."""
import time
from datetime import datetime

from config.theme import DATE_FMT

TICK_MS = 250


class PomodoroTimer:
    """state: idle | running | paused.  phase: focus | break."""

    def __init__(self, schedule, cancel, on_log, on_change=lambda: None,
                 on_phase_end=lambda phase: None, focus_min: int = 25, break_min: int = 5,
                 clock=time.monotonic):
        self._schedule, self._cancel, self._clock = schedule, cancel, clock
        self.on_log = on_log                # (task_id, started_at, minutes)
        self.on_change = on_change
        self.on_phase_end = on_phase_end    # called with the phase that just finished
        self.lengths = {"focus": focus_min * 60, "break": break_min * 60}
        self._job = None
        self._reset()

    def _reset(self) -> None:
        self.state, self.phase, self.task_id = "idle", "focus", None
        self._left = self._length = self.lengths["focus"]
        self._deadline = 0.0
        self._started_at = None

    def set_phase(self, phase: str) -> None:
        """Choose what Start will run. Ignored unless the timer is stopped."""
        if self.state != "idle" or phase == self.phase:
            return
        self.phase = phase
        self._left = self._length = self.lengths[phase]
        self.on_change()

    @property
    def length(self) -> int:
        """Seconds in the current session."""
        return self.lengths[self.phase] if self.state == "idle" else self._length

    def set_lengths(self, focus_min: int, break_min: int) -> None:
        """Applies from the next phase; an idle clock updates at once."""
        self.lengths = {"focus": focus_min * 60, "break": break_min * 60}
        if self.state == "idle":
            self._left = self.lengths[self.phase]
        self.on_change()

    @property
    def remaining(self) -> int:
        """Whole seconds left, rounded up so 25:00 shows until a full second passes."""
        left = self._deadline - self._clock() if self.state == "running" else self._left
        return max(0, int(-(-left // 1)))

    def toggle(self, task_id=None) -> None:
        """Start, pause or resume. `task_id` only matters when starting fresh."""
        if self.state == "running":
            self._left = max(0.0, self._deadline - self._clock())
            self.state = "paused"
            self._stop_ticking()
        else:
            if self.state == "idle":
                self.task_id = task_id
                self._left = self._length = self.lengths[self.phase]
                self._started_at = datetime.now().strftime(DATE_FMT)
            self._run()
        self.on_change()

    def stop(self) -> None:
        """Abandon the session, keeping any whole minutes of focus already done."""
        if self.state != "idle" and self.phase == "focus":
            done = self._length - self.remaining
            if done >= 60:
                self.on_log(self.task_id, self._started_at, done // 60)
        self._stop_ticking()
        self._reset()
        self.on_change()

    def _run(self) -> None:
        self.state = "running"
        self._deadline = self._clock() + self._left
        self._job = self._schedule(TICK_MS, self._tick)

    def _stop_ticking(self) -> None:
        if self._job is not None:
            self._cancel(self._job)
            self._job = None

    def _tick(self) -> None:
        self._job = None
        if self._clock() < self._deadline:
            self._job = self._schedule(TICK_MS, self._tick)
            self.on_change()
            return
        finished = self.phase
        if finished == "focus":
            self.on_log(self.task_id, self._started_at, self._length // 60)
            self.phase = "break"
            self._left = self._length = self.lengths["break"]
            self._run()                     # the break starts by itself
        else:
            self._reset()
        self.on_change()
        self.on_phase_end(finished)
