<div align="center">

# 🌸 Study To-Do

### Plan · Focus · Finish

**A calm, offline study planner for students who have too many deadlines and too little time.**

![Python](https://img.shields.io/badge/Python-3.10%2B-B8A9E8?style=for-the-badge&logo=python&logoColor=white)
![CustomTkinter](https://img.shields.io/badge/UI-CustomTkinter-A8D8B9?style=for-the-badge)
![SQLite](https://img.shields.io/badge/Data-SQLite-7FB6E3?style=for-the-badge&logo=sqlite&logoColor=white)
![Platform](https://img.shields.io/badge/Windows-11-F2A67A?style=for-the-badge)
![Offline](https://img.shields.io/badge/Works-Offline-E58CB2?style=for-the-badge)

<img src="docs/screenshots/main.png" alt="Study To-Do main window" width="92%">

</div>

---

## 💡 Why it is useful

Assignments, lab records, quizzes and end-sems all arrive at once. A plain list tells you *what* to do; Study To-Do also helps you decide **what to do next** and then **actually sit down and do it**.

| When you are thinking… | Study To-Do helps by… |
|---|---|
| 😵 "I have so much to do, where do I start?" | Showing **Today** and **Upcoming**, with priorities and due dates at a glance |
| 📝 "I will add it later" (and forget) | **Quick add**: type one line such as `DBMS lab report fri 5pm !high` and press Enter |
| 📱 "I studied for two hours… I think" | A **Pomodoro timer** linked to your task that logs your real focus time |
| 📅 "Wait, the exam is *this* week?" | **Exam countdowns** that turn from green to amber to red |
| 🧩 "This task is too big" | Breaking it into **subtasks** with a progress bar |
| 😴 "I have lost my momentum" | A **daily streak** and weekly **stats** that show your effort adding up |
| 🔒 "I don't want to make yet another account" | No sign-up and no cloud: your data stays on your computer |

## ✨ Features

- ✅ **Tasks** with subjects, priority, due date and time, notes, subtasks, and daily or weekly repeat
- ⚡ **Quick add** in plain words, with a live preview of what will be created
- 🗂️ **Your own subjects**, each with a pastel colour. The app starts empty, so you only see what you study
- 🔍 **Find things fast**: search, sort, and filter by All, High priority or Due soon
- 🍅 **Focus timer** with Focus and Break modes and adjustable lengths
- 🎓 **Exam countdowns**: red under 7 days, amber for 7 to 14, green beyond that
- 📊 **Stats**: completion rate, streak, tasks per day and focus time per subject
- 🔔 **Desktop reminders** before deadlines
- ↩️ **Undo** for delete and complete
- ⌨️ **Keyboard shortcuts** for the things you do most
- 🌙 **Light and dark** pastel themes with smooth little animations

## 📸 A closer look

<div align="center">

| 🌙 Dark mode | 📊 Stats | 🎓 Exams |
|:---:|:---:|:---:|
| <img src="docs/screenshots/main-dark.png" alt="Dark mode" width="100%"> | <img src="docs/screenshots/stats.png" alt="Stats page" width="100%"> | <img src="docs/screenshots/exams.png" alt="Exams page" width="100%"> |

</div>

## 🚀 Get started

You need **Python 3.10 or newer** (built with 3.14 on Windows 11). Download or clone this repository, open PowerShell in its folder, and run:

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe main.py
```

The first two lines are needed only once. After that, the last line starts the app.

> **Seeing `ModuleNotFoundError: No module named 'customtkinter'`?**
> You ran a Python that doesn't have the app's packages. Use `.\.venv\Scripts\python.exe main.py` as above.

### Your first five minutes

1. Press **＋** next to *Subjects* and add the ones you study.
2. Type `OS assignment fri 5pm #OS !high` in the quick-add bar and press **Enter**.
3. Click the task, add a few subtasks and a note.
4. Press **Start** on the timer and put your phone away. 🍅
5. Add your next exam on the **Exams** page and watch the countdown.

## ⚡ Quick-add syntax

| Token | Meaning | Examples |
|---|---|---|
| plain words | title | `OS assignment` |
| date and time | due date | `today`, `tomorrow`, `fri 5pm`, `next mon`, `15 dec`, `20/12 14:00`, `in 3 days` |
| `#word` | subject (created if new) | `#OS` |
| `!high` `!med` `!low` | priority | `!high` |
| `*daily` `*weekly` | repeat | `*weekly` |

A date without a time is due at 23:59. Numeric dates are day first.

## ⌨️ Keyboard shortcuts

| Shortcut | Action |
|---|---|
| `Ctrl` + `N` | Quick add |
| `Ctrl` + `F` | Search |
| `Ctrl` + `Z` | Undo |
| `Space` | Tick or untick the selected task |
| `Delete` | Delete the selected task |
| `Ctrl` + `P` | Start or pause the timer |
| `Ctrl` + `1` / `2` / `3` | Today / Upcoming / All |

## 🔐 Your data

Everything is saved in `data/todo.db` on your own computer. Copy that file to back it up. Reminders only fire while the app is open.

## 🏗️ How it is built

Each layer talks only to the one below it.

```
views/        CustomTkinter widgets, popups and animations
controllers/  turns UI events into service calls and redraws
services/     tasks, quick-add parser, timer, reminders, stats, exams
database/     dataclasses and all the SQL
config/       colours, sizes and fonts in one place
```

## 🧪 Tests

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements-dev.txt
.\.venv\Scripts\python.exe -m pytest
```

## 📦 Build a Windows .exe

```powershell
.\.venv\Scripts\python.exe build.py
```

The result is `dist\StudyToDo.exe`. Keep it in a folder you can write to, because it saves your data next to itself. It is not code-signed, so **Windows Smart App Control blocks it** on PCs where that feature is on, and SmartScreen may warn on others. Running from source works either way.

## 🎨 Credits

Typeface: [Plus Jakarta Sans](https://github.com/tokotype/PlusJakartaSans), used under the SIL Open Font License (see `assets/fonts/OFL.txt`).

<div align="center">

**Made for students, one finished task at a time.** 🌸

</div>
