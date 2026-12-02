"""Console version of ADDfocus — the original text menus, repaired.

Same options, numbering and wording as the 2024 script, but it now returns to
the main menu after each section, survives bad input, and saves the to-do list.
"""
from __future__ import annotations

from typing import Callable, Optional

import addfocus_core as core

LINE = "========================================================="


def openingscreen(out=print):
    out(LINE)
    out("_______________Welcome to ADDfocus tool__________________")
    out(LINE)
    out("Please select one of the following options to continue")
    out("1.Learn about ADHD")
    out("2.Goals bullet journal")
    out("3.Pomodoro Timer")
    out("4.Session To do list")
    out("5.Sources used")
    out("6.Leave tool")
    out(LINE)
    out()


def _ask_int(prompt, inp, out) -> Optional[int]:
    raw = inp(prompt).strip()
    try:
        return int(raw)
    except ValueError:
        out(f"Please enter a number (you typed '{raw}').")
        return None


def learn(inp=input, out=print):
    out("Let's learn about ADHD")
    out(core.DISCLAIMER)
    out("Please select one of the following options to continue:")
    for n, key in enumerate(core.EDU_ORDER, start=1):
        out(f"{n}.{core.EDU_PAGES[key][0]}")
    e = _ask_int("Enter your choice:", inp, out)
    if e in (1, 2, 3):
        ok, text = core.read_edu_page(core.EDU_ORDER[e - 1])
        out(text)
    elif e is not None:
        out("please enter valid option")


def journal(store: core.JournalStore, inp=input, out=print):
    while True:
        out("===================================================")
        out("                 BULLET JOURNAL")
        out("===================================================")
        out("Options: \n write - write your goals\n read - read your goals from previous session\n"
            " exit - exit journal\n delete - delete journal entry\n rename - rename journal entry\n"
            " list - list journal entries")
        do = inp("Today, I'd like to: ").strip().lower()
        try:
            if do == "write":
                out("Type the journal name, then goals for the session. On a new line type menu "
                    "to save and return.")
                name = store.validate_name(inp("Enter your journal name: "))
                lines = []
                while True:
                    line = inp("")
                    if line.strip().lower() == "menu":
                        break
                    lines.append(line + "\n")
                store.append(name, "".join(lines))
                out(f"Saved to journal '{name}'.")
            elif do == "read":
                out(store.read(inp("Enter your journal name: ")))
            elif do == "delete":
                name = inp("Enter your journal name: ")
                if inp(f"Delete '{name.strip()}'? This can't be undone. (y/n): ").strip().lower() == "y":
                    store.delete(name)
                    out("Deleted.")
                else:
                    out("Nothing deleted.")
            elif do == "rename":
                old = inp("Enter current journal name: ")
                new = inp("Enter new journal name: ")
                out(f"Renamed to '{store.rename(old, new)}'.")
            elif do == "list":
                names = store.list()
                out("\n".join(f" - {n}" for n in names) if names else "No journal entries yet.")
            elif do == "exit":
                out("You are leaving time bullet journal")
                return
            else:
                out(f"Unknown option '{do}'. Please type one of the options above.")
        except core.StorageError as exc:
            out(f"There was a problem: {exc}")


def todo(store: core.TaskStore, inp=input, out=print):
    if store.load_warning:
        out(f"Note: {store.load_warning}")
    while True:
        out("\nTo-Do List:")
        out("1. Add a task")
        out("2. View all tasks")
        out("3. Mark a task as completed")
        out("4. Remove a task")
        out("5. Quit")
        choice = inp("Enter your choice: ").strip()
        try:
            if choice == "1":
                task = inp("Enter task: ")
                due = inp("Enter due date (YYYY-MM-DD, or leave blank): ")
                t = store.add(task, due)
                out(f"Task '{t.task}' with due date '{t.due_date or 'none'}' has been added to the list.")
            elif choice == "2":
                out("\nAll Tasks:")
                if not store.tasks:
                    out("No tasks yet.")
                for i, t in enumerate(store.tasks, start=1):
                    out(f"{i}. {t.task} (Due: {t.due_date or 'none'}), Completed: {'Yes' if t.completed else 'No'}")
            elif choice in ("3", "4"):
                idx = _ask_int("Enter task index: ", inp, out)
                if idx is None:
                    continue
                t = store.by_index(idx)
                if choice == "3":
                    store.set_completed(t.id, True)
                    out(f"Task '{t.task}' has been marked as completed.")
                else:
                    store.remove(t.id)
                    out(f"Task '{t.task}' has been removed from the list.")
            elif choice == "5":
                out("Goodbye!")
                return
            else:
                out(f"Invalid choice: {choice}")
        except core.StorageError as exc:
            out(str(exc))


def sources(out=print):
    ok, text = core.read_acknowledgements()
    out(text)


def run_cli(inp=input, out=print, gui_timer: Optional[Callable[[], int]] = None,
            data_dir=None) -> int:
    jstore = core.JournalStore(data_dir)
    tstore = core.TaskStore(data_dir)
    while True:
        openingscreen(out)
        try:
            s = _ask_int("Enter option:", inp, out)
        except (EOFError, KeyboardInterrupt):
            out("\nYou are leaving ADDfocus tool.")
            return 0
        try:
            if s == 1:
                learn(inp, out)
            elif s == 2:
                journal(jstore, inp, out)
            elif s == 3:
                if gui_timer is None:
                    out("The Pomodoro Timer needs the desktop window: run  python ADDfocus.py --screen timer")
                else:
                    out("Opening the Pomodoro Timer window. Close it to return to this menu.")
                    gui_timer()
            elif s == 4:
                todo(tstore, inp, out)
            elif s == 5:
                sources(out)
            elif s == 6:
                out("You are leaving ADDfocus tool.")
                return 0
            elif s is not None:
                out("Invalid choice entered")
        except (EOFError, KeyboardInterrupt):
            out("\nYou are leaving ADDfocus tool.")
            return 0
