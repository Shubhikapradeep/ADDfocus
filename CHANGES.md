# Changes from the original ADDfocus (Jan 2024 ZIP)

## Bugs fixed (each was reproduced by running the original first)

| # | Original problem | Fix |
|---|---|---|
| 1 | `from ttkbootstrap import ttk` raises ImportError on ttkbootstrap 2.x, so the whole app fails to start | ttkbootstrap is no longer needed. The UI uses only the standard library's Tkinter |
| 2 | Ran one action, then exited | Main menu loops (console). The GUI keeps every section one keypress away |
| 3 | Non-numeric menu or task-index input crashed with ValueError | Validated, with friendly messages |
| 4 | Text files opened relative to the working directory (FileNotFoundError if launched elsewhere) and never closed | Paths resolved from the app folder; files read safely; missing files show a message instead of crashing |
| 5 | Journal `write` saved the word "menu" into the entry | Sentinel no longer saved |
| 6 | Journal `exit` quit the whole program | Returns to the main menu |
| 7 | Journal names were raw paths: `delete` could remove app files (reproduced: deleted `ADHDsymp.txt`) and `rename` could overwrite files | Entries live in `data/journals/`. Names validated (no paths, `..`, or Windows-reserved names). Duplicates and case-only renames handled. Delete asks for confirmation |
| 8 | Unknown journal commands silently ignored | Reported |
| 9 | Pomodoro: Stop→Start started a second countdown loop (double speed), and each Start took a second off immediately | Wall-clock timer, exactly one tick loop, Start is idempotent |
| 10 | Pomodoro label blank until the first tick; no reset; no session count | Shows 25:00 immediately; Reset; cycle pips; session count |
| 11 | To-do list lived in memory only | Saved to `data/tasks.json`, including completion status. "Session To do list" name kept |
| 12 | Task index `0` silently changed the *last* task | Rejected |
| 13 | Free-text due dates | YYYY-MM-DD (or blank) validated; Today/Tomorrow buttons |
| 14 | "Sources used" printed nothing (`ack()` never called; `acknowledgements.txt` missing) | Sources screen plus a new `acknowledgements.txt` |
| 15 | Disclaimer only visible on the "How to tackle ADHD" page | Same wording pinned above all three pages (GUI) and printed in the console Learn menu |

## Preserved
* `ADHDsymp.txt`, `ADHDiss.txt`, `ADHDhelp.txt`: byte-identical. A test checks their SHA-256.
* Original menu names and numbering (1-6), the Pomodoro intervals and the original messages
  ("Good job!" / "Take a short break and stretch your legs!", "Great job!" / "Take a long break
  and rest your mind.", "Work Time" / "Get back to work!"). The next phase still begins once the
  message is dismissed, as before.
* Console mode (`--cli`) with the original prompts.
* The original script: `legacy/ADDfocus_original.py`, unchanged.

## Added
* Pixel-art UI: World dashboard, hotbar, quests/objectives framing, focus XP (completed focus
  sessions only, never deducted), keyboard navigation with visible focus rings, WCAG-AA-checked
  palette, responsive tile layout, safe per-process pixel font loading (see FONTS.md).
