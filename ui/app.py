"""ADDfocus main window: header, block-textured world, content panel, hotbar."""
from __future__ import annotations

import tkinter as tk
from pathlib import Path
from typing import Optional

import addfocus_core as core
from . import dialogs, fonts, pixelart
from . import theme as T
from .screens.journal import JournalScreen
from .screens.library import LibraryScreen, SourcesScreen
from .screens.objectives import ObjectivesScreen
from .screens.timer import TimerScreen
from .screens.world import WorldScreen
from .widgets import HotbarSlot, PixelButton

# Hotbar numbers follow the ORIGINAL ADDfocus menu numbering (1-6).
HOTBAR = [
    (1, "learn", "library"),
    (2, "journal", "journal"),
    (3, "timer", "timer"),
    (4, "todo", "objectives"),
    (5, "sources", "sources"),
    (6, "leave", None),            # 6. Leave tool
]
SCREEN_CLASSES = [WorldScreen, LibraryScreen, JournalScreen, TimerScreen, ObjectivesScreen, SourcesScreen]
TICK_MS = 250


class App:
    def __init__(self, data_dir: Optional[Path] = None, start_screen: str = "world",
                 font_report: Optional[fonts.FontReport] = None, clock=None,
                 app_dir: Path = core.APP_DIR, root: Optional[tk.Tk] = None):
        self.app_dir = Path(app_dir)
        if font_report is None:
            font_report = fonts.register_bundled_fonts()   # must precede tk.Tk()
        self.root = root or tk.Tk()
        self.root.title("ADDfocus")
        self.font_report = fonts.resolve_families(self.root, font_report)
        self.theme = T.Theme(self.root, self.font_report)
        th = self.theme
        self.root.configure(bg=T.DIRT_DK)
        self.root.minsize(th.px(900), th.px(660))
        self.root.geometry(f"{th.px(1100)}x{th.px(740)}")

        # data
        self.journal = core.JournalStore(data_dir)
        self.tasks = core.TaskStore(data_dir)
        self.progress = core.ProgressStore(data_dir)
        self.pomodoro = core.PomodoroCycle(clock=clock)
        self._tick_id = None

        self.screen_meta = {c.key: {"title": c.title, "original": c.original_name} for c in SCREEN_CLASSES}
        self.screen_meta["leave"] = {"title": "Leave tool", "original": "Leave tool"}
        self._textures()
        self._build_header()
        self._build_body()
        self.screens = {}
        for cls in SCREEN_CLASSES:
            scr = cls(self.stage, self)
            scr.grid(row=0, column=0, sticky="nsew")
            scr.grid_remove()
            self.screens[cls.key] = scr
        self.current = None
        self._bind_keys()
        self.root.protocol("WM_DELETE_WINDOW", self.leave)
        self.show(start_screen if start_screen in self.screens else "world")
        warnings = [w for w in (self.tasks.load_warning, self.progress.load_warning) if w]
        if warnings:
            self.root.after(300, lambda: self.notify("Heads up", "\n\n".join(warnings)))

    # ------------------------------------------------------------------ layout
    def _textures(self):
        s = 3 * self.theme.S
        self.tex_dirt = pixelart.make_texture(self.root, [T.DIRT, T.DIRT_DK, T.DIRT_HI, T.DIRT], scale=s, seed=3)
        self.tex_grass = pixelart.make_texture(self.root, [T.GRASS, T.GRASS_HI, T.GRASS_DK], size=16,
                                               scale=max(1, s // 2), seed=2)

    def _build_header(self):
        th = self.theme
        self.header = tk.Canvas(self.root, height=th.px(84), bg=T.SKY, highlightthickness=0)
        self.header.pack(side="top", fill="x")
        self.home_btn = PixelButton(self.header, th, "World", lambda: self.show("world"),
                                    icon="world", bg=T.SKY)
        self.header.bind("<Configure>", lambda e: self._draw_header())

    def _draw_header(self):
        th, cv = self.theme, self.header
        cv.delete("deco")
        w, h = cv.winfo_width(), int(cv["height"])
        band = (h - th.px(12)) // 2
        cv.create_rectangle(0, 0, w, band, fill=T.SKY, width=0, tags="deco")
        cv.create_rectangle(0, band, w, h, fill=T.SKY_2, width=0, tags="deco")
        pixelart.tile_image(cv, self.tex_grass, 0, h - th.px(12), w, h, tags="deco")
        cv.create_text(th.px(22), (h - th.px(12)) // 2, text="ADDfocus", font=th.title, fill=T.INK,
                       anchor="w", tags="deco")
        x = th.px(22) + th.title.measure("ADDfocus") + th.px(22)
        meta = self.screen_meta.get(self.current or "world")
        cv.create_text(x, (h - th.px(12)) // 2 - th.px(9), text=meta["title"], font=th.h2, fill=T.INK,
                       anchor="w", tags="deco")
        cv.create_text(x, (h - th.px(12)) // 2 + th.px(12), text=meta["original"], font=th.small,
                       fill=T.INK, anchor="w", tags="deco")
        cv.delete("home")
        cv.create_window(w - th.px(14), (h - th.px(12)) // 2, window=self.home_btn, anchor="e", tags="home")
        hint = "Keys 1–6 or Ctrl+1–6 · Esc = World · Tab to move"
        cv.create_text(w - th.px(14) - int(self.home_btn["width"]) - th.px(10), (h - th.px(12)) // 2,
                       text=hint, font=th.small, fill=T.INK, anchor="e", tags="deco")
        cv.tag_raise("home")

    def _build_body(self):
        th = self.theme
        self.body = tk.Canvas(self.root, bg=T.DIRT, highlightthickness=0)
        self.body.pack(side="top", fill="both", expand=True)
        self.stage = tk.Frame(self.body, bg=T.WOOD)
        self.stage.grid_rowconfigure(0, weight=1)
        self.stage.grid_columnconfigure(0, weight=1)
        self.hotbar = tk.Frame(self.body, bg=T.DIRT_DK, padx=th.px(8), pady=th.px(4))
        self.hotbar_caption = tk.Label(self.hotbar, text="", font=th.h2, fg=T.TEXT, bg=T.DIRT_DK)
        self.hotbar_caption.grid(row=0, column=0, columnspan=len(HOTBAR))
        self.slots = {}
        for i, (n, icon, key) in enumerate(HOTBAR):
            name = self.screen_meta[key or "leave"]["title"]
            slot = HotbarSlot(self.hotbar, th, icon, n, name, command=lambda n=n: self.hotbar_action(n))
            slot.grid(row=1, column=i, padx=th.px(1))
            for seq in ("<FocusIn>", "<Enter>"):
                slot.bind(seq, lambda e, s=slot: self.hotbar_caption.configure(text=s.name), add="+")
            for seq in ("<FocusOut>", "<Leave>"):
                slot.bind(seq, lambda e: self._caption_current(), add="+")
            self.slots[n] = slot
        self.body.bind("<Configure>", self._layout_body)
        self._layout_job = None

    def _layout_body(self, _e=None):
        if self._layout_job:
            self.root.after_cancel(self._layout_job)
        self._layout_job = self.root.after_idle(self._do_layout)   # coalesces resize bursts

    def _do_layout(self):
        self._layout_job = None
        th, cv = self.theme, self.body
        w, h = cv.winfo_width(), cv.winfo_height()
        if w < 50 or h < 50:
            return
        cv.delete("all")
        pixelart.tile_image(cv, self.tex_dirt, 0, 0, w, h)
        self.hotbar.update_idletasks()
        hb_h = self.hotbar.winfo_reqheight()
        m = th.px(18)
        x0, y0, x1, y1 = m, m, w - m, h - hb_h - th.px(14) - m
        pad = th.px(5)
        pixelart.bevel(cv, x0, y0, x1, y1, T.WOOD, T.WOOD_HI, T.WOOD_DK, b=pad)
        cv.create_window(x0 + pad + 2, y0 + pad + 2, window=self.stage, anchor="nw",
                         width=max(10, x1 - x0 - 2 * pad - 4), height=max(10, y1 - y0 - 2 * pad - 4))
        cv.create_window(w // 2, h - th.px(10), window=self.hotbar, anchor="s")

    # --------------------------------------------------------------- navigation
    def _caption_current(self):
        self.hotbar_caption.configure(text=self.screen_meta[self.current or "world"]["title"])

    def show(self, key: str):
        if key not in self.screens:
            return
        if self.current:
            self.screens[self.current].grid_remove()
        self.current = key
        scr = self.screens[key]
        scr.grid()
        scr.on_show()
        for n, _icon, k in HOTBAR:
            self.slots[n].set_selected(k == key)
        self._caption_current()
        self._draw_header()
        self.root.after_idle(lambda: self._focus_first(key))

    def _focus_first(self, key):
        # decided when it runs (not when queued) so state changes in between are respected
        if self.current != key:
            return
        target = self.screens[key].first_focus()
        if target is not None and target.winfo_exists():
            target.focus_set()

    def hotbar_action(self, n: int):
        for num, _icon, key in HOTBAR:
            if num == n:
                if key is None:
                    self.leave()
                else:
                    self.show(key)

    def refresh_all(self):
        for key in ("world", "timer"):
            self.screens[key].refresh()

    # ----------------------------------------------------------------- keyboard
    def _typing(self) -> bool:
        w = self.root.focus_get()
        return isinstance(w, (tk.Entry, tk.Text)) and str(w.cget("state")) == "normal"

    def _bind_keys(self):
        r = self.root
        for n in range(1, 7):
            r.bind(f"<Key-{n}>", lambda e, n=n: None if self._typing() else self.hotbar_action(n))
            r.bind(f"<Control-Key-{n}>", lambda e, n=n: (self.hotbar_action(n), "break")[1])
        r.bind("<Escape>", lambda e: self.show("world"))
        r.bind("<Control-s>", lambda e: self.screens["journal"].save() if self.current == "journal" else None)
        r.bind("<space>", self._space)

    def _space(self, e):
        if self.current != "timer" or self._typing():
            return None
        if isinstance(self.root.focus_get(), (tk.Canvas, tk.Listbox)):
            return None  # focused button/list handles its own Space
        self.stop_timer() if self.pomodoro.running else self.start_timer()
        return "break"

    # -------------------------------------------------------------------- timer
    def start_timer(self):
        self.pomodoro.start()
        self._schedule_tick()
        self._after_timer_change()

    def stop_timer(self):
        self.pomodoro.stop()
        self._cancel_tick()
        self._after_timer_change()

    def reset_timer(self):
        self.pomodoro.reset()
        self._cancel_tick()
        self._after_timer_change()

    def _after_timer_change(self):
        self.refresh_all()
        if self.current == "timer":
            self.screens["timer"].first_focus().focus_set()

    def _cancel_tick(self):
        if self._tick_id is not None:
            self.root.after_cancel(self._tick_id)
            self._tick_id = None

    def _schedule_tick(self):
        self._cancel_tick()          # exactly one loop, ever
        self._tick_id = self.root.after(TICK_MS, self.tick)

    def tick(self):
        self._tick_id = None
        tr = self.pomodoro.poll()
        if tr is not None:
            self._on_transition(tr)
        self.screens["timer"].refresh()
        if self.current == "world":
            self.screens["world"].refresh()
        if self.pomodoro.running:
            self._schedule_tick()

    def _on_transition(self, tr: core.Transition):
        msg = tr.message
        if tr.focus_completed:
            try:
                gained = self.progress.award_focus_session()
                msg += f"\n\n+{gained} focus XP"
            except core.StorageError as exc:
                msg += f"\n\n{exc}"
        self.refresh_all()
        try:
            self.root.bell()
            self.root.deiconify()
            self.root.lift()
        except tk.TclError:
            pass
        self.notify(tr.title, msg)
        # Like the original, the next phase begins once the message is dismissed.
        self.pomodoro.start()

    # ------------------------------------------------------------------ dialogs
    def notify(self, title, message):
        dialogs.notify(self.root, self.theme, title, message)

    def confirm(self, title, message, ok="OK", danger=False) -> bool:
        return dialogs.confirm(self.root, self.theme, title, message, ok=ok, danger=danger)

    def ask_text(self, title, message, initial=""):
        return dialogs.ask_text(self.root, self.theme, title, message, initial)

    def ask_choice(self, title, message, choices, default, cancel):
        return dialogs.ask_choice(self.root, self.theme, title, message, choices, default, cancel)

    # -------------------------------------------------------------------- leave
    def leave(self):
        if not self.screens["journal"].resolve_unsaved():
            return
        if self.pomodoro.running and not self.confirm(
                "Leave ADDfocus?", "The Focus Timer is still running. Leave anyway?\n"
                "Your XP and saved work are safe.", ok="Leave"):
            return
        self._cancel_tick()
        self.root.destroy()

    def run(self):
        self.root.mainloop()
