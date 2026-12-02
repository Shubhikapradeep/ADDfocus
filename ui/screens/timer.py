"""Focus Timer — the original Pomodoro Timer (25 / 5 / 15, long break every 4)."""
from __future__ import annotations

import tkinter as tk

import addfocus_core as core
from .. import theme as T
from ..widgets import PipRow, PixelButton, SegmentBar, kicker, label
from .base import Screen

PHASE_KICKER = {core.FOCUS: "Focus session", core.SHORT_BREAK: "Short break",
                core.LONG_BREAK: "Long break"}
PHASE_COLOUR = {core.FOCUS: T.TEXT, core.SHORT_BREAK: T.GOLD, core.LONG_BREAK: T.GOLD}


class TimerScreen(Screen):
    key = "timer"
    title = "Focus Timer"
    original_name = "Pomodoro Timer"

    def __init__(self, parent, app):
        super().__init__(parent, app)
        th = self.theme
        self.grid_columnconfigure(0, weight=3)
        self.grid_columnconfigure(1, weight=2)
        self.grid_rowconfigure(0, weight=1)

        card = tk.Frame(self, bg=T.STONE, highlightthickness=4, highlightbackground=T.STONE_DK,
                        padx=th.px(20), pady=th.px(16))
        card.grid(row=0, column=0, sticky="nsew", padx=(0, th.px(18)))
        card.grid_rowconfigure(0, weight=1)
        card.grid_columnconfigure(0, weight=1)
        left = tk.Frame(card, bg=T.STONE)
        left.grid(row=0, column=0)          # centred in the card
        self.phase_lbl = kicker(left, th, "", bg=T.STONE)
        self.phase_lbl.pack()
        self.time_lbl = tk.Label(left, text="25:00", font=th.timer, fg=T.TEXT, bg=T.STONE)
        self.time_lbl.pack(pady=(th.px(6), th.px(10)))
        row = tk.Frame(left, bg=T.STONE)
        row.pack()
        self.start_btn = PixelButton(row, th, "Start", app.start_timer, variant="grass", bg=T.STONE,
                                     min_width=th.px(120))
        self.stop_btn = PixelButton(row, th, "Stop", app.stop_timer, bg=T.STONE, min_width=th.px(120))
        self.reset_btn = PixelButton(row, th, "Reset", app.reset_timer, bg=T.STONE, min_width=th.px(120))
        for b in (self.start_btn, self.stop_btn, self.reset_btn):
            b.pack(side="left", padx=th.px(3))
        label(left, th, "Space starts or stops the timer · Reset restarts the current phase",
              fg=T.MUTED, bg=T.STONE, font=th.small).pack(pady=(th.px(10), 0))
        label(left, th, "25 min focus · 5 min short break · 15 min long break after every 4 focus sessions",
              fg=T.MUTED, bg=T.STONE, font=th.small, wraplength=th.px(460)).pack(pady=(th.px(2), 0))

        right = tk.Frame(self, bg=T.WOOD)
        right.grid(row=0, column=1, sticky="nsew")
        right.grid_columnconfigure(0, weight=1)
        kicker(right, th, "This cycle").grid(row=0, column=0, sticky="w")
        self.pips = PipRow(right, th)
        self.pips.grid(row=1, column=0, sticky="w", pady=th.px(6))
        self.cycle_lbl = label(right, th, wraplength=th.px(300))
        self.cycle_lbl.grid(row=2, column=0, sticky="w")
        self.count_lbl = label(right, th, fg=T.MUTED)
        self.count_lbl.grid(row=3, column=0, sticky="w", pady=(th.px(4), th.px(18)))
        kicker(right, th, "Focus XP").grid(row=4, column=0, sticky="w")
        self.level_lbl = label(right, th, font=th.body_b)
        self.level_lbl.grid(row=5, column=0, sticky="w", pady=(th.px(4), 0))
        self.xp_bar = SegmentBar(right, th, segments=10)
        self.xp_bar.grid(row=6, column=0, sticky="ew", pady=th.px(6))
        self.encourage_lbl = label(right, th, fg=T.MUTED, wraplength=th.px(300))
        self.encourage_lbl.grid(row=7, column=0, sticky="w")
        label(right, th, f"+{core.XP_PER_FOCUS_SESSION} XP for each completed focus session. "
              "Stopping or resetting never removes XP.", fg=T.MUTED, font=th.small,
              wraplength=th.px(300)).grid(row=8, column=0, sticky="w", pady=(th.px(8), 0))

    def first_focus(self):
        return self.stop_btn if self.app.pomodoro.running else self.start_btn

    def refresh(self):
        p = self.app.pomodoro
        self.phase_lbl.configure(text=PHASE_KICKER[p.phase].upper() + ("" if p.running else "  ·  PAUSED"))
        self.time_lbl.configure(text=p.display(), fg=PHASE_COLOUR[p.phase])
        self.start_btn.set_enabled(not p.running)
        self.stop_btn.set_enabled(p.running)
        in_cycle = p.completed_focus % core.LONG_BREAK_EVERY
        if p.phase == core.LONG_BREAK:
            in_cycle = core.LONG_BREAK_EVERY
        self.pips.set(in_cycle)
        left = p.sessions_until_long_break()
        if p.phase == core.LONG_BREAK:
            self.cycle_lbl.configure(text="Long break: you earned it.")
        elif left == 1:
            self.cycle_lbl.configure(text="Long break after this focus session.")
        else:
            self.cycle_lbl.configure(text=f"Long break after {left} more focus sessions.")
        n = p.completed_focus
        self.count_lbl.configure(text=f"Focus sessions completed this run: {n}")
        pr = self.app.progress
        self.level_lbl.configure(text=f"Level {pr.level} · {pr.xp_into_level}/{core.XP_PER_LEVEL} XP")
        self.xp_bar.set(pr.xp_into_level / core.XP_PER_LEVEL)
        self.encourage_lbl.configure(text=pr.encouragement())
