"""Blocky, keyboard-accessible widgets.

Buttons are drawn on a Canvas (native Tk buttons ignore colours on macOS).
Every control: takes Tab focus, shows a gold focus ring, activates with
Enter/Space/click, and has a disabled state.
"""
from __future__ import annotations

import tkinter as tk
from typing import Callable, Optional

from . import pixelart
from . import theme as T

VARIANTS = {
    "stone": (T.STONE, T.STONE_HI, T.STONE_DK, T.TEXT),
    "grass": (T.BTN_GRASS, T.BTN_GRASS_HI, "#1C3A10", T.TEXT),
    "danger": (T.BTN_RED, T.BTN_RED_HI, "#5A1712", T.TEXT),
    "slot": (T.STONE_DK, T.STONE, "#1E2124", T.TEXT),
}
RING = 3     # focus ring thickness
MARGIN = 6   # space reserved around a control for its ring


class CanvasControl(tk.Canvas):
    def __init__(self, master, theme, command: Optional[Callable] = None, bg=T.WOOD,
                 width=100, height=40, variant="stone", **kw):
        super().__init__(master, width=width, height=height, bg=bg, highlightthickness=0,
                         bd=0, takefocus=1, cursor="hand2", **kw)
        self.theme = theme
        self.command = command
        self.variant = variant
        self.enabled = True
        self.has_focus = False
        self.hover = False
        self.pressed = False
        self.selected = False
        for seq in ("<Return>", "<KP_Enter>", "<space>"):
            self.bind(seq, self._key_activate)
        self.bind("<ButtonPress-1>", self._press)
        self.bind("<ButtonRelease-1>", self._release)
        self.bind("<Enter>", lambda e: self._set(hover=True))
        self.bind("<Leave>", lambda e: self._set(hover=False, pressed=False))
        self.bind("<FocusIn>", lambda e: self._set(has_focus=True))
        self.bind("<FocusOut>", lambda e: self._set(has_focus=False))
        self.bind("<Configure>", lambda e: self.redraw())

    # -- state -------------------------------------------------------------
    def _set(self, **kw):
        for k, v in kw.items():
            setattr(self, k, v)
        self.redraw()

    def set_enabled(self, enabled: bool):
        if not enabled and self.enabled:
            try:
                if self.focus_get() is self:      # never leave focus on a disabled control
                    nxt = self.tk_focusNext()
                    (nxt if nxt is not None and nxt is not self else self.master).focus_set()
            except (KeyError, tk.TclError):
                pass
        self.enabled = enabled
        self.configure(takefocus=1 if enabled else 0, cursor="hand2" if enabled else "arrow")
        self.redraw()

    def set_selected(self, selected: bool):
        self.selected = selected
        self.redraw()

    def invoke(self):
        if self.enabled and self.command:
            return self.command()

    def _key_activate(self, _e):
        self.invoke()
        return "break"

    def _press(self, _e):
        if self.enabled:
            self.focus_set()
            self._set(pressed=True)

    def _release(self, e):
        was = self.pressed
        self._set(pressed=False)
        if was and 0 <= e.x <= self.winfo_width() and 0 <= e.y <= self.winfo_height():
            self.invoke()

    # -- drawing -----------------------------------------------------------
    def colours(self):
        base, hi, dk, fg = VARIANTS[self.variant]
        if not self.enabled:
            return T.DISABLED_BG, T.DISABLED_BG, T.STONE_DK, T.DISABLED_TEXT
        if self.pressed:
            return base, dk, hi, fg  # inverted bevel = pushed in
        if self.hover:
            return hi if self.variant != "slot" else T.STONE, hi, dk, fg
        return base, hi, dk, fg

    def frame_box(self):
        w, h = max(self.winfo_width(), int(self["width"])), max(self.winfo_height(), int(self["height"]))
        return MARGIN, MARGIN, w - MARGIN, h - MARGIN

    def draw_frame(self):
        self.delete("all")
        x0, y0, x1, y1 = self.frame_box()
        base, hi, dk, _fg = self.colours()
        if self.hover and self.enabled and not self.pressed:
            base = VARIANTS[self.variant][0]
        pixelart.bevel(self, x0, y0, x1, y1, base, hi, dk, b=self.theme.px(3))
        if self.selected:
            self.create_rectangle(x0 - 3, y0 - 3, x1 + 3, y1 + 3, outline=T.SELECTED_RING, width=3)
        if self.has_focus and self.enabled:
            self.create_rectangle(1, 1, x1 + MARGIN - 2, y1 + MARGIN - 2, outline=T.FOCUS_RING,
                                  width=RING, dash=() if not self.selected else (6, 3))
        return x0, y0, x1, y1

    def redraw(self):
        self.draw_frame()


class PixelButton(CanvasControl):
    def __init__(self, master, theme, text: str, command=None, variant="stone", bg=T.WOOD,
                 icon: Optional[str] = None, min_width: int = 0, **kw):
        self.text = text
        self.icon_name = icon
        self.icon_img = pixelart.make_icon(master, icon, 2 * theme.S) if icon else None
        f = theme.button
        iw = (self.icon_img.width() + theme.px(8)) if self.icon_img else 0
        w = max(min_width, f.measure(text) + iw + theme.px(28) + 2 * MARGIN)
        h = max(f.metrics("linespace"), self.icon_img.height() if self.icon_img else 0) + theme.px(16) + 2 * MARGIN
        super().__init__(master, theme, command=command, bg=bg, width=w, height=h, variant=variant, **kw)

    def set_text(self, text):
        self.text = text
        self.configure(width=max(int(self["width"]), self.theme.button.measure(text) + self.theme.px(28) + 2 * MARGIN))
        self.redraw()

    def redraw(self):
        x0, y0, x1, y1 = self.draw_frame()
        fg = self.colours()[3]
        off = 1 if self.pressed else 0
        cx, cy = (x0 + x1) // 2 + off, (y0 + y1) // 2 + off
        if self.icon_img:
            tw = self.theme.button.measure(self.text)
            total = self.icon_img.width() + self.theme.px(8) + tw
            ix = cx - total // 2
            self.create_image(ix, cy, image=self.icon_img, anchor="w")
            self.create_text(ix + self.icon_img.width() + self.theme.px(8), cy, text=self.text,
                             font=self.theme.button, fill=fg, anchor="w")
        else:
            self.create_text(cx, cy, text=self.text, font=self.theme.button, fill=fg)


class Tile(CanvasControl):
    """World-screen destination: icon, title, original menu name, live status."""

    def __init__(self, master, theme, icon, title, subtitle, command=None, bg=T.WOOD, key_hint=""):
        self.icon_img = pixelart.make_icon(master, icon, 3 * theme.S)
        self.title, self.subtitle, self.status, self.key_hint = title, subtitle, "", key_hint
        super().__init__(master, theme, command=command, bg=bg, width=theme.px(186),
                         height=theme.px(178), variant="stone")

    def set_status(self, text):
        if text != self.status:
            self.status = text
            self.redraw()

    def redraw(self):
        x0, y0, x1, y1 = self.draw_frame()
        th = self.theme
        cx = (x0 + x1) // 2
        self.create_text(x0 + th.px(10), y0 + th.px(8), text=self.key_hint, font=th.kicker,
                         fill=T.GOLD, anchor="nw")
        inner = (x1 - x0) - th.px(10)
        # shrink the title font rather than let it spill past the tile edge
        title_font = next((f for f in (th.h2, th.button, th.body_b) if f.measure(self.title) <= inner), th.small)
        self.create_image(cx, y0 + th.px(38), image=self.icon_img)
        self.create_text(cx, y0 + th.px(82), text=self.title, font=title_font, fill=T.TEXT)
        sub_font = th.small if th.small.measure(self.subtitle) <= inner else th.tiny
        self.create_text(cx, y0 + th.px(103), text=self.subtitle, font=sub_font, fill=T.MUTED)
        self.create_text(cx, y0 + th.px(122), text=self.status, font=th.body, fill=T.MUTED,
                         width=inner, justify="center", anchor="n")


class HotbarSlot(CanvasControl):
    def __init__(self, master, theme, icon, number, name, command=None, bg=T.DIRT_DK):
        self.icon_img = pixelart.make_icon(master, icon, 2 * theme.S)
        self.number, self.name = number, name
        size = theme.px(60) + 2 * MARGIN
        super().__init__(master, theme, command=command, bg=bg, width=size, height=size, variant="slot")

    def redraw(self):
        x0, y0, x1, y1 = self.draw_frame()
        self.create_image((x0 + x1) // 2 + 3, (y0 + y1) // 2 + 5, image=self.icon_img)
        self.create_text(x0 + 6, y0 + 4, text=str(self.number), font=self.theme.kicker,
                         fill=T.TEXT, anchor="nw")


class SegmentBar(tk.Canvas):
    """Segmented progress bar (used for focus XP and for task progress)."""

    def __init__(self, master, theme, segments=20, fill=T.XP, track=T.XP_DK, bg=T.WOOD, height=None):
        super().__init__(master, height=height or theme.px(22), bg=bg, highlightthickness=0, bd=0,
                         takefocus=0)
        self.segments, self.fill_c, self.track_c = segments, fill, track
        self.fraction = 0.0
        self.bind("<Configure>", lambda e: self.redraw())

    def set(self, fraction: float):
        self.fraction = max(0.0, min(1.0, fraction))
        self.redraw()

    def redraw(self):
        self.delete("all")
        w, h = self.winfo_width(), self.winfo_height()
        if w < 10:
            return
        self.create_rectangle(0, 0, w, h, fill=T.OUTLINE, width=0)
        sw = (w - 4) / self.segments
        filled = round(self.fraction * self.segments)
        for i in range(self.segments):
            c = self.fill_c if i < filled else self.track_c
            self.create_rectangle(2 + i * sw + 1, 2, 2 + (i + 1) * sw - 1, h - 2, fill=c, width=0)


class PipRow(tk.Canvas):
    """N square pips; filled = completed focus sessions in this cycle."""

    def __init__(self, master, theme, count=4, bg=T.WOOD):
        self.count, self.theme_ = count, theme
        self.size = theme.px(22)
        super().__init__(master, width=count * (self.size + theme.px(8)), height=self.size + 4,
                         bg=bg, highlightthickness=0, takefocus=0)
        self.set(0)

    def set(self, filled: int):
        self.delete("all")
        s, g = self.size, self.theme_.px(8)
        for i in range(self.count):
            x = 2 + i * (s + g)
            on = i < filled
            pixelart.bevel(self, x, 2, x + s, 2 + s, T.XP if on else T.STONE_DK,
                           "#B6F07F" if on else T.STONE, T.XP_DK if on else "#1E2124", b=3)


def style_entry(w: tk.Widget, theme, font=None):
    w.configure(bg=T.PAPER, fg=T.PAPER_INK, relief="flat",
                highlightthickness=RING, highlightcolor=T.FOCUS_RING, highlightbackground=T.WOOD_DK,
                font=font or theme.body, selectbackground=T.GOLD, selectforeground=T.INK, bd=4)
    if not isinstance(w, tk.Listbox):
        w.configure(insertbackground=T.PAPER_INK)
    if isinstance(w, tk.Text):
        w.configure(padx=10, pady=8, wrap="word", insertwidth=3, undo=True)
    if isinstance(w, tk.Listbox):
        w.configure(activestyle="none", exportselection=False)


def make_readonly(text: tk.Text):
    """Read-only but still focusable and keyboard-scrollable (Up/Down/PgUp/PgDn/Home/End)."""
    text.configure(state="disabled", takefocus=1, cursor="arrow")
    text.bind("<Button-1>", lambda e: text.focus_set())
    scroll = {"<Up>": ("scroll", -1, "units"), "<Down>": ("scroll", 1, "units"),
              "<Prior>": ("scroll", -1, "pages"), "<Next>": ("scroll", 1, "pages"),
              "<Home>": ("moveto", 0.0), "<End>": ("moveto", 1.0)}
    for seq, args in scroll.items():
        text.bind(seq, lambda e, a=args: (text.yview(*a), "break")[1])


def scrolled(parent, widget_cls, theme, bg=T.WOOD, **kw):
    """Widget + vertical scrollbar in a frame. Returns (frame, widget)."""
    frame = tk.Frame(parent, bg=bg)
    w = widget_cls(frame, **kw)
    sb = tk.Scrollbar(frame, orient="vertical", command=w.yview, takefocus=0)
    w.configure(yscrollcommand=sb.set)
    w.grid(row=0, column=0, sticky="nsew")
    sb.grid(row=0, column=1, sticky="ns")
    frame.grid_rowconfigure(0, weight=1)
    frame.grid_columnconfigure(0, weight=1)
    return frame, w


def kicker(parent, theme, text, bg=T.WOOD, fg=T.GOLD):
    return tk.Label(parent, text=text.upper(), font=theme.kicker, fg=fg, bg=bg, anchor="w")


def label(parent, theme, text="", font=None, fg=T.TEXT, bg=T.WOOD, **kw):
    return tk.Label(parent, text=text, font=font or theme.body, fg=fg, bg=bg, anchor="w",
                    justify="left", **kw)


def autowrap(lbl: tk.Label, container: tk.Widget, margin: int = 0):
    """Re-wrap a label's text whenever its container is resized (responsive text)."""
    container.bind("<Configure>", lambda e: lbl.configure(wraplength=max(120, e.width - margin)), add="+")
