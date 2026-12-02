# ADDfocus

An ADHD support and productivity tool with a blocky, Overworld-inspired pixel look.
It's a Python/Tkinter desktop app with an optional console mode.

I first made ADDfocus as my 12th grade final Python project. The original script is kept in
[`legacy/ADDfocus_original.py`](legacy/ADDfocus_original.py); this version builds on it with a new interface.

## Preview

![World screen](docs/world.png)

| Focus Timer | Quest Journal |
|---|---|
| ![Focus Timer](docs/timer.png) | ![Quest Journal](docs/journal.png) |

![Objectives](docs/objectives.png)

## Screens

| Hotbar key | Section (original name) | What it does |
|---|---|---|
| 1 | **ADHD Library** (Learn about ADHD) | The three original pages, shown word for word, with the original disclaimer pinned above each |
| 2 | **Quest Journal** (Goals bullet journal) | Create, save, read, rename and delete journal entries |
| 3 | **Focus Timer** (Pomodoro Timer) | 25-min focus, 5-min short break, 15-min long break after every 4 completed focus sessions |
| 4 | **Objectives** (Session To do list) | Add tasks with optional due dates, view, mark complete, remove. Saved between runs |
| 5 | **Sources** (Sources used) | Acknowledgements and licences |
| 6 | **Leave tool** | Quit (asks first if a quest has unsaved changes or the timer is running) |

The **World** screen (Esc) links everything and shows the next objective and your focus XP.

**Focus XP** is never punitive:
* +25 XP only when a focus session runs to 00:00.
* Breaks, objectives, Stop and Reset never add or remove XP.
* There are no streaks and no "missed" messages.

## Run it

Requires **Python 3.9+ with Tkinter**. No third-party packages are needed.
(Tested on Python 3.11, 3.12 and 3.13 on Linux. The GUI was tested on 3.12 with Tk 8.6.)

```bash
cd ADDfocus
python3 ADDfocus.py                  # desktop app
python3 ADDfocus.py --cli            # original console menu
python3 ADDfocus.py --no-pixel-font  # system font only
python3 ADDfocus.py --screen timer   # open straight on a screen
```

* **macOS:** the python.org installer includes Tk. With Homebrew: `brew install python-tk`.
* **Ubuntu/Debian:** `sudo apt install python3-tk`.
* **Windows:** the python.org installer includes Tk (keep "tcl/tk" ticked).

Without Tkinter the desktop app prints these hints, and `--cli` still works.

## Keyboard

| Key | Action |
|---|---|
| 1-6 | Hotbar (ignored while you're typing in a field) |
| Ctrl+1-6 | Hotbar, always |
| Esc | Back to World |
| Tab / Shift+Tab | Move between controls (a gold ring shows focus) |
| Enter / Space | Activate the focused button |
| Space | Start/Stop on the Focus Timer screen |
| Ctrl+S | Save quest |
| F2 / Delete | Rename / delete quest |
| Space / Delete in the objectives list | Toggle done / remove |
| Up/Down, PgUp/PgDn, Home/End | Scroll reading pages |

## Where your data lives

`data/` next to `ADDfocus.py`, or the folder in the `ADDFOCUS_DATA_DIR` environment variable:

* `data/journals/<name>.txt`: one file per quest, plain text.
* `data/tasks.json`: objectives and their completion status.
* `data/progress.json`: focus XP.

Writes are atomic: a crash can't leave a half-written file. If a JSON file is ever unreadable, it is
**kept** as `tasks.json.corrupt-<date>` and a fresh file is started. Nothing is deleted silently.

## Tests

```bash
python3 -m unittest discover -s tests -t .              # core + console (+ GUI if a display exists)
xvfb-run -a python3 -m unittest discover -s tests -t .  # headless Linux, includes GUI tests
```

## Project layout

```
ADDfocus.py          entry point (GUI / --cli)
addfocus_core.py     journal, tasks, Pomodoro, XP logic (no UI; unit-tested)
addfocus_cli.py      console menu (original wording and numbering)
ui/                  Tkinter UI: app, theme, fonts, pixelart, widgets, dialogs, screens/
assets/fonts/        Pixelify Sans + Silkscreen (SIL OFL 1.1), see FONTS.md
ADHDsymp.txt  ADHDiss.txt  ADHDhelp.txt   original educational text, unchanged
acknowledgements.txt Sources screen content
legacy/ADDfocus_original.py   the original script, unchanged, for reference
tests/               unit, console and GUI tests
```

Pixel art is original and drawn in code. ADDfocus is not affiliated with Mojang Studios or Microsoft
and uses no Minecraft assets.
