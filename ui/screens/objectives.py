"""Objectives — the original Session To do list (add, due date, view, complete, remove).

Tasks persist in data/tasks.json. Completing objectives updates task progress
only; it never grants or removes focus XP.
"""
from __future__ import annotations

import datetime as dt
import tkinter as tk

import addfocus_core as core
from .. import theme as T
from ..widgets import PixelButton, SegmentBar, kicker, label, scrolled, style_entry
from .base import Screen


class ObjectivesScreen(Screen):
    key = "objectives"
    title = "Objectives"
    original_name = "Session To do list"

    def __init__(self, parent, app):
        super().__init__(parent, app)
        th = self.theme
        self.row_ids = []
        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(4, weight=1)

        kicker(self, th, "Add an objective").grid(row=0, column=0, sticky="w")
        add = tk.Frame(self, bg=T.WOOD)
        add.grid(row=1, column=0, sticky="ew", pady=(th.px(6), th.px(10)))
        add.grid_columnconfigure(1, weight=1)
        label(add, th, "Task").grid(row=0, column=0, sticky="w", padx=(0, th.px(6)))
        self.task_entry = tk.Entry(add)
        style_entry(self.task_entry, th)
        self.task_entry.grid(row=0, column=1, sticky="ew")
        label(add, th, "Due date").grid(row=0, column=2, sticky="w", padx=(th.px(12), th.px(6)))
        self.due_entry = tk.Entry(add, width=12)
        style_entry(self.due_entry, th)
        self.due_entry.grid(row=0, column=3, sticky="w")
        self.today_btn = PixelButton(add, th, "Today", lambda: self._quick_date(0))
        self.tomorrow_btn = PixelButton(add, th, "Tomorrow", lambda: self._quick_date(1))
        self.add_btn = PixelButton(add, th, "Add objective", self.add_task, variant="grass")
        self.today_btn.grid(row=0, column=4, padx=(th.px(6), 0))
        self.tomorrow_btn.grid(row=0, column=5)
        self.add_btn.grid(row=0, column=6, padx=(th.px(6), 0))
        label(add, th, "Due date is optional: use YYYY-MM-DD or the Today / Tomorrow buttons. "
              "Press Enter to add.", fg=T.MUTED, font=th.small).grid(
            row=1, column=0, columnspan=7, sticky="w", pady=(th.px(4), 0))
        for e in (self.task_entry, self.due_entry):
            e.bind("<Return>", lambda ev: self.add_task())

        prog = tk.Frame(self, bg=T.WOOD)
        prog.grid(row=2, column=0, sticky="ew")
        prog.grid_columnconfigure(1, weight=1)
        self.progress_lbl = label(prog, th, font=th.body_b)
        self.progress_lbl.grid(row=0, column=0, sticky="w", padx=(0, th.px(12)))
        self.progress_bar = SegmentBar(prog, th, segments=10, fill=T.GOLD, track=T.STONE_DK,
                                       height=th.px(16))
        self.progress_bar.grid(row=0, column=1, sticky="ew")

        kicker(self, th, "Your objectives").grid(row=3, column=0, sticky="w", pady=(th.px(12), th.px(4)))
        lf, self.listbox = scrolled(self, tk.Listbox, th, height=8)
        style_entry(self.listbox, th, font=th.reading)
        lf.grid(row=4, column=0, sticky="nsew")
        self.listbox.bind("<<ListboxSelect>>", lambda e: self._update_buttons())
        self.listbox.bind("<space>", lambda e: (self.toggle_complete(), "break")[1])
        self.listbox.bind("<Delete>", lambda e: self.remove_task())

        acts = tk.Frame(self, bg=T.WOOD)
        acts.grid(row=5, column=0, sticky="w", pady=(th.px(8), 0))
        self.complete_btn = PixelButton(acts, th, "Mark as completed", self.toggle_complete,
                                        variant="grass", min_width=th.px(230))
        self.remove_btn = PixelButton(acts, th, "Remove", self.remove_task, variant="danger")
        self.complete_btn.pack(side="left")
        self.remove_btn.pack(side="left", padx=th.px(4))
        label(acts, th, "  Space toggles done · Delete key removes", fg=T.MUTED,
              font=th.small).pack(side="left")

    def first_focus(self):
        return self.task_entry

    def _quick_date(self, days):
        self.due_entry.delete(0, "end")
        self.due_entry.insert(0, (dt.date.today() + dt.timedelta(days=days)).isoformat())

    def _selected_task(self):
        sel = self.listbox.curselection()
        if not sel or sel[0] >= len(self.row_ids):
            return None
        try:
            return self.app.tasks.get(self.row_ids[sel[0]])
        except core.StorageError:
            return None

    def _update_buttons(self):
        t = self._selected_task()
        self.complete_btn.set_enabled(t is not None)
        self.remove_btn.set_enabled(t is not None)
        self.complete_btn.set_text("Mark as not completed" if (t and t.completed) else "Mark as completed")

    def refresh(self, select_id=None):
        if select_id is None:
            t = self._selected_task()
            select_id = t.id if t else None
        today = dt.date.today()
        tasks = self.app.tasks.sorted_for_display()
        self.row_ids = [t.id for t in tasks]
        self.listbox.delete(0, "end")
        for i, t in enumerate(tasks):
            mark = "[✓]" if t.completed else "[  ]"
            due = f"   · due {t.due_date}" if t.due_date else ""
            past = "  (past due)" if t.is_past_due(today) else ""
            self.listbox.insert("end", f" {mark}  {t.task}{due}{past}")
            fg = T.PAPER_MUTED if t.completed else (T.PAPER_ALERT if past else T.PAPER_INK)
            self.listbox.itemconfigure(i, foreground=fg, selectforeground=T.INK)
        if not tasks:
            self.listbox.insert("end", "  No objectives yet. Add one above.")
            self.listbox.itemconfigure(0, foreground=T.PAPER_MUTED)
            self.row_ids = []
        if select_id in self.row_ids:
            i = self.row_ids.index(select_id)
            self.listbox.selection_set(i)
            self.listbox.activate(i)
            self.listbox.see(i)
        done, total = self.app.tasks.progress()
        self.progress_lbl.configure(text=f"Objectives complete: {done} of {total}")
        self.progress_bar.set(done / total if total else 0)
        self._update_buttons()

    # -- actions -------------------------------------------------------------
    def add_task(self):
        try:
            t = self.app.tasks.add(self.task_entry.get(), self.due_entry.get())
        except core.StorageError as exc:
            self.app.notify("Couldn't add objective", str(exc))
            return
        self.task_entry.delete(0, "end")
        self.due_entry.delete(0, "end")
        self.refresh(select_id=t.id)
        self.app.refresh_all()
        self.task_entry.focus_set()

    def toggle_complete(self):
        t = self._selected_task()
        if t is None:
            return
        try:
            self.app.tasks.set_completed(t.id, not t.completed)
        except core.StorageError as exc:
            self.app.notify("Couldn't update objective", str(exc))
        self.refresh(select_id=t.id)
        self.app.refresh_all()

    def remove_task(self):
        t = self._selected_task()
        if t is None:
            return
        if not self.app.confirm("Remove objective?", f"Remove “{t.task}” from the list?",
                                ok="Remove", danger=True):
            return
        try:
            self.app.tasks.remove(t.id)
        except core.StorageError as exc:
            self.app.notify("Couldn't remove objective", str(exc))
        self.refresh()
        self.app.refresh_all()
        self.listbox.focus_set()
