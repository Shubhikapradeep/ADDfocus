"""Modal pixel-styled dialogs. Enter = default button, Esc = cancel, Tab cycles."""
from __future__ import annotations

import tkinter as tk
from typing import List, Optional, Tuple

from . import theme as T
from .widgets import PixelButton, style_entry


class PixelDialog(tk.Toplevel):
    def __init__(self, root, theme, title: str, message: str,
                 choices: List[Tuple[str, str, str]], default: str, cancel: Optional[str],
                 entry_text: Optional[str] = None):
        super().__init__(root, bg=T.OUTLINE, padx=3, pady=3)
        self.withdraw()
        self.title(title)
        self.resizable(False, False)
        self.transient(root)
        self.result = cancel
        self.cancel_key = cancel
        inner = tk.Frame(self, bg=T.WOOD, padx=theme.px(22), pady=theme.px(18),
                         highlightthickness=4, highlightbackground=T.WOOD_HI)
        inner.pack(fill="both", expand=True)
        tk.Label(inner, text=title, font=theme.h2, fg=T.GOLD, bg=T.WOOD, anchor="w").pack(fill="x")
        tk.Label(inner, text=message, font=theme.body, fg=T.TEXT, bg=T.WOOD, justify="left",
                 wraplength=theme.px(440), anchor="w").pack(fill="x", pady=(theme.px(8), theme.px(12)))
        self.entry = None
        if entry_text is not None:
            self.entry_var = tk.StringVar(value=entry_text)
            self.entry = tk.Entry(inner, textvariable=self.entry_var, width=36)
            style_entry(self.entry, theme)
            self.entry.pack(fill="x", pady=(0, theme.px(12)))
            self.entry.bind("<Return>", lambda e: self._choose(default))
        row = tk.Frame(inner, bg=T.WOOD)
        row.pack(anchor="e")
        self.buttons = {}
        for key, text, variant in choices:
            b = PixelButton(row, theme, text, command=lambda k=key: self._choose(k), variant=variant)
            b.pack(side="left", padx=(theme.px(6), 0))
            self.buttons[key] = b
        self.bind("<Escape>", lambda e: self._choose(cancel))
        self.protocol("WM_DELETE_WINDOW", lambda: self._choose(cancel))
        self._place(root)
        self.deiconify()
        try:
            self.grab_set()
        except tk.TclError:
            pass
        (self.entry or self.buttons.get(default) or next(iter(self.buttons.values()))).focus_set()
        if self.entry:
            self.entry.select_range(0, "end")

    def _place(self, root):
        self.update_idletasks()
        try:
            x = root.winfo_rootx() + (root.winfo_width() - self.winfo_reqwidth()) // 2
            y = root.winfo_rooty() + (root.winfo_height() - self.winfo_reqheight()) // 3
            self.geometry(f"+{max(0, x)}+{max(0, y)}")
        except tk.TclError:
            pass

    def _choose(self, key):
        if key is None and self.cancel_key is None:
            return
        self.result = key
        if self.entry is not None:
            self.text_value = self.entry_var.get()
        try:
            self.grab_release()
        except tk.TclError:
            pass
        self.destroy()

    def run(self):
        self.wait_window(self)
        return self.result


def notify(root, theme, title, message):
    PixelDialog(root, theme, title, message, [("ok", "OK", "grass")], "ok", "ok").run()


def confirm(root, theme, title, message, ok="OK", danger=False):
    d = PixelDialog(root, theme, title, message,
                    [("cancel", "Cancel", "stone"), ("ok", ok, "danger" if danger else "grass")],
                    "cancel" if danger else "ok", "cancel")
    return d.run() == "ok"


def ask_text(root, theme, title, message, initial=""):
    d = PixelDialog(root, theme, title, message,
                    [("cancel", "Cancel", "stone"), ("ok", "OK", "grass")], "ok", "cancel",
                    entry_text=initial)
    return d.text_value if d.run() == "ok" else None


def ask_choice(root, theme, title, message, choices, default, cancel):
    return PixelDialog(root, theme, title, message, choices, default, cancel).run()
