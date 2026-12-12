"""Quick-add syntax: "OS assignment tomorrow 5pm #OS !high *weekly"."""
import re
from dataclasses import dataclass
from datetime import date, datetime, timedelta
from typing import Optional

from config.theme import DATE_FMT


@dataclass
class ParsedTask:
    title: str
    due_date: Optional[str] = None
    subject: Optional[str] = None
    priority: str = "medium"
    recurrence: Optional[str] = None


WEEKDAYS = ("mon", "tue", "wed", "thu", "fri", "sat", "sun")
MONTHS = ("jan", "feb", "mar", "apr", "may", "jun",
          "jul", "aug", "sep", "oct", "nov", "dec")
_PRIORITY = {"high": "high", "med": "medium", "medium": "medium", "low": "low"}
_MONTH = (r"(?:jan(?:uary)?|feb(?:ruary)?|mar(?:ch)?|apr(?:il)?|may|june?|july?|aug(?:ust)?|"
          r"sep(?:t(?:ember)?)?|oct(?:ober)?|nov(?:ember)?|dec(?:ember)?)")
_PREFIX = r"(?:\b(?:due|on|by)\s+)?"


def _rx(pattern: str) -> re.Pattern:
    return re.compile(pattern, re.IGNORECASE)


_TAG = _rx(r"(?<!\S)#([^\W\d_][\w-]*)")
_PRIO = _rx(r"(?<!\S)!(high|medium|med|low)\b")
_RECUR = _rx(r"(?<!\S)\*(daily|weekly)\b")
_IN = _rx(_PREFIX + r"\bin\s+(\d{1,3})\s+(day|week)s?\b")
_RELATIVE = _rx(_PREFIX + r"\b(today|tonight|tomorrow|tmrw|tmr)\b")
_WEEKDAY = _rx(_PREFIX + r"\b(next\s+)?(mon(?:day)?|tue(?:s(?:day)?)?|wed(?:nesday)?|"
               r"thu(?:r(?:s(?:day)?)?)?|fri(?:day)?|sat(?:urday)?|sun(?:day)?)\b")
_ABSOLUTE = _rx(_PREFIX + rf"\b(\d{{1,2}}(?:st|nd|rd|th)?\s+{_MONTH}(?:\s+\d{{4}})?|"
                rf"{_MONTH}\s+\d{{1,2}}(?:st|nd|rd|th)?(?:\s+\d{{4}})?|"
                r"\d{1,2}/\d{1,2}(?:/\d{4})?)(?![\w/])")
_TIME_AMPM = _rx(r"(?:\b(?:at|by)\s+)?\b(1[0-2]|0?[1-9])(?:[:.]([0-5]\d))?\s*([ap])\.?m\b\.?")
_TIME_24H = _rx(r"(?:\b(?:at|by)\s+)?\b([01]?\d|2[0-3]):([0-5]\d)\b")


def _cut(text: str, match: re.Match) -> str:
    return text[:match.start()] + " " + text[match.end():]


def _absolute_date(phrase: str, today: date) -> Optional[date]:
    """'15 dec', 'dec 15th 2027' or '20/12' (day first); None if no such date exists."""
    if "/" in phrase:
        parts = [int(p) for p in phrase.split("/")]
        day, month = parts[0], parts[1]
        year = parts[2] if len(parts) == 3 else None
    else:
        words = re.sub(r"(?<=\d)(st|nd|rd|th)\b", "", phrase.lower()).split()
        month_word = next(w for w in words if w[0].isalpha())
        numbers = [int(w) for w in words if w != month_word]
        month = MONTHS.index(month_word[:3]) + 1
        day, year = numbers[0], numbers[1] if len(numbers) == 2 else None
    try:
        result = date(year or today.year, month, day)
        if year is None and result < today:    # "3 jan" typed in December means next year
            result = result.replace(year=today.year + 1)
    except ValueError:
        return None
    return result


def parse(text: str, now: Optional[datetime] = None) -> ParsedTask:
    """Pull the tokens out of `text`; whatever is left over is the title."""
    now = now or datetime.now()
    today = now.date()
    result = ParsedTask(title="")

    if m := _TAG.search(text):
        result.subject, text = m[1], _cut(text, m)
    if m := _PRIO.search(text):
        result.priority, text = _PRIORITY[m[1].lower()], _cut(text, m)
    if m := _RECUR.search(text):
        result.recurrence, text = m[1].lower(), _cut(text, m)

    clock = None
    if m := _TIME_AMPM.search(text):
        hour = int(m[1]) % 12 + (12 if m[3].lower() == "p" else 0)
        clock, text = (hour, int(m[2] or 0)), _cut(text, m)
    elif m := _TIME_24H.search(text):
        clock, text = (int(m[1]), int(m[2])), _cut(text, m)

    day = None
    weekday = False
    if (m := _ABSOLUTE.search(text)) and (day := _absolute_date(m[1], today)):
        text = _cut(text, m)
    elif m := _IN.search(text):
        day = today + timedelta(days=int(m[1]) * (7 if m[2].lower() == "week" else 1))
        text = _cut(text, m)
    elif m := _RELATIVE.search(text):
        day = today + timedelta(days=1 if m[1].lower() in ("tomorrow", "tmrw", "tmr") else 0)
        text = _cut(text, m)
    elif m := _WEEKDAY.search(text):
        ahead = (WEEKDAYS.index(m[2][:3].lower()) - today.weekday()) % 7
        if ahead == 0 and m[1]:
            ahead = 7
        day, weekday = today + timedelta(days=ahead), True
        text = _cut(text, m)

    if day or clock:
        hour, minute = clock or (23, 59)
        due = datetime.combine(day or today, datetime.min.time()).replace(hour=hour, minute=minute)
        # a bare time (or today's weekday) that has already passed means the next one
        if clock and due <= now and (day is None or weekday and day == today):
            due += timedelta(days=1 if day is None else 7)
        result.due_date = due.strftime(DATE_FMT)

    result.title = " ".join(text.split()).strip(" ,;-")
    return result
