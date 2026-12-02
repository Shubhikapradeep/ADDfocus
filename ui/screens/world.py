"""World / dashboard: one place that connects every part of ADDfocus."""
from __future__ import annotations

import tkinter as tk

import addfocus_core as core
from .. import theme as T
from ..widgets import SegmentBar, Tile, autowrap, kicker, label
from .base import Screen


class WorldScreen(Screen):
    key = "world"
    title = "World"
    original_name = "Main menu"

    def __init__(self, parent, app):
        super().__init__(parent, app)
        th = self.theme
        self.grid_columnconfigure(0, weight=1)
        kicker(self, th, "Where to today?").grid(row=0, column=0, sticky="w")
        self.tiles_frame = tk.Frame(self, bg=T.WOOD)
        self.tiles_frame.grid(row=1, column=0, sticky="ew", pady=(th.px(6), th.px(14)))
        self.tiles = {}
        for n, (key, icon) in enumerate([("library", "learn"), ("journal", "journal"),
                                          ("timer", "timer"), ("objectives", "todo"),
                                          ("sources", "sources")], start=1):
            scr = app.screen_meta[key]
            t = Tile(self.tiles_frame, th, icon, scr["title"], scr["original"],
                     command=lambda k=key: app.show(k), key_hint=str(n))
            self.tiles[key] = t
        self._cols = None
        self.tiles_frame.bind("<Configure>", self._reflow)

        xp = tk.Frame(self, bg=T.WOOD)
        xp.grid(row=2, column=0, sticky="ew")
        xp.grid_columnconfigure(0, weight=1)
        kicker(xp, th, "Focus XP").grid(row=0, column=0, sticky="w")
        self.level_lbl = label(xp, th, font=th.body_b, fg=T.TEXT)
        self.level_lbl.grid(row=0, column=1, sticky="e")
        self.xp_bar = SegmentBar(xp, th)
        self.xp_bar.grid(row=1, column=0, columnspan=2, sticky="ew", pady=th.px(6))
        self.encourage_lbl = label(xp, th, fg=T.MUTED)
        self.encourage_lbl.grid(row=2, column=0, columnspan=2, sticky="w")

        nxt = tk.Frame(self, bg=T.WOOD)
        nxt.grid(row=3, column=0, sticky="ew", pady=(th.px(14), 0))
        kicker(nxt, th, "Next objective").pack(anchor="w")
        self.next_lbl = label(nxt, th, font=th.h2, wraplength=th.px(820))
        self.next_lbl.pack(anchor="w", pady=(th.px(4), 0))
        autowrap(self.next_lbl, nxt)

    def _reflow(self, event=None):
        width = self.tiles_frame.winfo_width()
        gap = self.theme.px(6)
        min_w, max_w = self.theme.px(148), self.theme.px(210)
        cols = max(1, min(5, (width + gap) // (min_w + gap)))
        tile_w = max(min_w, min(max_w, (width - gap * (cols - 1)) // cols))
        if cols != self._cols:
            for t in self.tiles.values():
                t.grid_forget()
            for i, t in enumerate(self.tiles.values()):
                t.grid(row=i // cols, column=i % cols, padx=(0, gap), pady=(0, gap), sticky="w")
            self._cols = cols
        for t in self.tiles.values():
            if int(t["width"]) != tile_w:
                t.configure(width=tile_w)

    def first_focus(self):
        return self.tiles["library"]

    def refresh(self):
        app = self.app
        n_q = len(app.journal.list())
        done, total = app.tasks.progress()
        p = app.pomodoro
        phase = core.PHASE_LABELS[p.phase]
        self.tiles["library"].set_status("3 pages to read")
        self.tiles["journal"].set_status(f"{n_q} quest{'s' if n_q != 1 else ''}" if n_q else "Start your first quest")
        self.tiles["timer"].set_status(f"{phase} · {p.display()}" if p.running else f"Ready · {p.display()}")
        self.tiles["objectives"].set_status(f"{done} of {total} done" if total else "No objectives yet")
        self.tiles["sources"].set_status("Credits")
        pr = app.progress
        self.level_lbl.configure(text=f"Level {pr.level} · {pr.xp_into_level}/{core.XP_PER_LEVEL} XP")
        self.xp_bar.set(pr.xp_into_level / core.XP_PER_LEVEL)
        self.encourage_lbl.configure(text=pr.encouragement())
        t = app.tasks.next_objective()
        if t:
            due = f"   (due {t.due_date})" if t.due_date else ""
            self.next_lbl.configure(text=f"▸ {t.task}{due}", fg=T.TEXT)
        else:
            self.next_lbl.configure(text="No open objectives. Add one in Objectives (key 4).", fg=T.MUTED)
