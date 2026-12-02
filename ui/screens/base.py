from __future__ import annotations

import tkinter as tk

from .. import theme as T


class Screen(tk.Frame):
    key = ""
    title = ""
    original_name = ""   # the original ADDfocus menu wording, always shown in the header

    def __init__(self, parent, app):
        super().__init__(parent, bg=T.WOOD, padx=app.theme.px(20), pady=app.theme.px(16))
        self.app = app
        self.theme = app.theme

    def on_show(self):
        self.refresh()

    def refresh(self):
        pass

    def first_focus(self):
        return None
