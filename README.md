# 🌸 Study To-Do

A friendly, offline to-do app for engineering students, built with Python, customtkinter and SQLite in a soft pastel theme.

![Main window](docs/screenshots/main.png)

## Features

- **Tasks** with subjects, priority, due date and time, notes, subtasks and daily or weekly repeat
- **Quick add** in plain words: `DBMS lab report fri 5pm #DBMS !high *weekly`
- **Views** for Today, Upcoming, All and Completed, plus search, sort and subject filters
- **Pomodoro timer** linked to a task, with focus time logged
- **Exam countdowns** that change colour as the date gets close
- **Stats**: completion rate, daily streak, tasks per day and focus time per subject
- **Reminders** before deadlines, with desktop notifications
- **Undo** for delete and complete, keyboard shortcuts and a pastel dark mode

| Dark mode | Stats | Exams |
|---|---|---|
| ![Dark mode](docs/screenshots/main-dark.png) | ![Stats](docs/screenshots/stats.png) | ![Exams](docs/screenshots/exams.png) |

## Run it

Needs Python 3.10 or newer (developed on 3.14, Windows 11).

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe main.py
```

## Quick-add syntax

| Token | Meaning | Examples |
|---|---|---|
| plain words | title | `OS assignment` |
| date and time | due date | `today`, `tomorrow`, `fri 5pm`, `next mon`, `15 dec`, `20/12 14:00`, `in 3 days` |
| `#word` | subject (created if new) | `#OS` |
| `!high` `!med` `!low` | priority | `!high` |
| `*daily` `*weekly` | repeat | `*weekly` |

A date without a time is due at 23:59. Numeric dates are day first.

## Keyboard shortcuts

| Shortcut | Action |
|---|---|
| `Ctrl + N` | Quick add |
| `Ctrl + F` | Search |
| `Ctrl + Z` | Undo |
| `Space` | Toggle the selected task |
| `Delete` | Delete the selected task |
| `Ctrl + P` | Start or pause the Pomodoro |
| `Ctrl + 1 / 2 / 3` | Today / Upcoming / All |

## Your data

Everything stays on your computer in `data/todo.db` (next to the `.exe` in a packaged build, so keep the app in a folder you can write to). Copy that file to back it up. Reminders only fire while the app is open.

## Architecture

Each layer talks only to the one below it.

```
views/        customtkinter widgets
controllers/  turns UI events into service calls and redraws
services/     tasks, quick-add parser, timer, reminders, stats, exams
database/     dataclasses and all the SQL
```

## Tests

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements-dev.txt
.\.venv\Scripts\python.exe -m pytest
```

## Build the .exe

```powershell
.\.venv\Scripts\python.exe build.py
```

The result is `dist\StudyToDo.exe`. It is not code-signed, so **Windows Smart App Control blocks it** on PCs where that feature is on, and SmartScreen may warn on others. Running from source works either way.
