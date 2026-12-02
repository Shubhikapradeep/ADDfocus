"""ADHD Library (Learn about ADHD) and Sources screens — read-only text, shown verbatim."""
from __future__ import annotations

import tkinter as tk

import addfocus_core as core
from .. import theme as T
from ..widgets import PixelButton, autowrap, kicker, label, make_readonly, scrolled, style_entry
from .base import Screen


def _reader(parent, th):
    frame, text = scrolled(parent, tk.Text, th, height=14)
    style_entry(text, th, font=th.reading)
    make_readonly(text)
    return frame, text


def _set_text(widget: tk.Text, content: str):
    widget.configure(state="normal")
    widget.delete("1.0", "end")
    widget.insert("1.0", content)
    widget.configure(state="disabled")
    widget.yview_moveto(0)


class LibraryScreen(Screen):
    key = "library"
    title = "ADHD Library"
    original_name = "Learn about ADHD"

    def __init__(self, parent, app):
        super().__init__(parent, app)
        th = self.theme
        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(2, weight=1)
        self.page = None

        # Disclaimer from the original ADHDhelp.txt, pinned above every page.
        banner = tk.Frame(self, bg=T.STONE_DK, highlightthickness=3, highlightbackground=T.GOLD,
                          padx=th.px(12), pady=th.px(8))
        banner.grid(row=0, column=0, sticky="ew")
        self.disclaimer_lbl = label(banner, th, core.DISCLAIMER, fg=T.TEXT, bg=T.STONE_DK,
                                    font=th.body_b, wraplength=th.px(860))
        self.disclaimer_lbl.pack(anchor="w")
        autowrap(self.disclaimer_lbl, banner, margin=th.px(30))

        books = tk.Frame(self, bg=T.WOOD)
        books.grid(row=1, column=0, sticky="w", pady=th.px(10))
        self.book_btns = {}
        for key in core.EDU_ORDER:
            title = core.EDU_PAGES[key][0]
            b = PixelButton(books, th, title, command=lambda k=key: self.show_page(k))
            b.pack(side="left", padx=(0, th.px(6)))
            self.book_btns[key] = b
        rf, self.text = _reader(self, th)
        rf.grid(row=2, column=0, sticky="nsew")
        label(self, th, "Use Up/Down or Page Up/Page Down to scroll the page.", fg=T.MUTED,
              font=th.small).grid(row=3, column=0, sticky="w", pady=(th.px(6), 0))
        self.show_page("symptoms")

    def show_page(self, key):
        self.page = key
        ok, content = core.read_edu_page(key, self.app.app_dir)
        _set_text(self.text, content if ok else f"Sorry, this page couldn't be loaded.\n\n{content}")
        for k, b in self.book_btns.items():
            b.set_selected(k == key)

    def first_focus(self):
        return self.book_btns[self.page or "symptoms"]


class SourcesScreen(Screen):
    key = "sources"
    title = "Sources"
    original_name = "Sources used"

    def __init__(self, parent, app):
        super().__init__(parent, app)
        th = self.theme
        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(1, weight=1)
        kicker(self, th, "Sources used & acknowledgements").grid(row=0, column=0, sticky="w",
                                                                 pady=(0, th.px(6)))
        rf, self.text = _reader(self, th)
        rf.grid(row=1, column=0, sticky="nsew")
        self.font_lbl = label(self, th, fg=T.MUTED, font=th.small)
        self.font_lbl.grid(row=2, column=0, sticky="w", pady=(th.px(6), 0))

    def refresh(self):
        ok, content = core.read_acknowledgements(self.app.app_dir)
        _set_text(self.text, content if ok else f"Sorry, the acknowledgements couldn't be loaded.\n\n{content}")
        self.font_lbl.configure(text="Font status: " + self.app.font_report.summary())

    def first_focus(self):
        return self.text
