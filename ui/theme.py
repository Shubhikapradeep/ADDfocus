"""Overworld-inspired palette, fonts and scale for ADDfocus.

Every (text colour, background) pair the UI uses is listed in TEXT_PAIRS and
checked by tests/test_theme.py against WCAG AA (>= 4.5:1). Focus rings and
other non-text indicators are listed in UI_PAIRS (>= 3:1).
"""
from __future__ import annotations

import tkinter.font as tkfont

# --- palette ---------------------------------------------------------------
SKY = "#7FB8E6"
SKY_2 = "#9CCBF0"
INK = "#1B2430"           # dark text on sky / paper / gold
GRASS = "#5E9E3A"
GRASS_HI = "#7CC04B"
GRASS_DK = "#3F7426"
DIRT = "#7A5233"
DIRT_DK = "#5C3C24"
DIRT_HI = "#946645"
STONE = "#474C51"         # darkened from the prototype (#5F6469) for contrast
STONE_HI = "#7C8288"
STONE_DK = "#2E3236"
WOOD = "#3B2A1A"
WOOD_HI = "#6B4A2B"
WOOD_DK = "#24180E"
PAPER = "#F3EBD3"
PAPER_INK = "#2A2118"
PAPER_MUTED = "#5E5546"    # completed objectives
PAPER_ALERT = "#8A4B08"    # "past due" (amber, deliberately not alarm-red)
TEXT = "#F6F2E4"
MUTED = "#DDD7C3"
GOLD = "#F2C94C"
XP = "#8BE04E"
XP_DK = "#2E5217"
BTN_GRASS = "#2F5E1C"
BTN_GRASS_HI = "#4E8A2E"
BTN_RED = "#8E2A22"
BTN_RED_HI = "#B8473C"
OUTLINE = "#14110E"
DISABLED_TEXT = "#B9B4A6"
DISABLED_BG = "#3A3E42"

FOCUS_RING = GOLD
SELECTED_RING = TEXT

# (label, foreground, background) — every text combination drawn by the UI
TEXT_PAIRS = [
    ("title on sky", INK, SKY),
    ("title on light sky", INK, SKY_2),
    ("text on stone", TEXT, STONE),
    ("muted on stone", MUTED, STONE),
    ("gold on stone", GOLD, STONE),
    ("text on dark stone", TEXT, STONE_DK),
    ("muted on dark stone", MUTED, STONE_DK),
    ("text on wood", TEXT, WOOD),
    ("muted on wood", MUTED, WOOD),
    ("gold on wood", GOLD, WOOD),
    ("text on dirt (hotbar caption)", TEXT, DIRT_DK),
    ("ink on paper", PAPER_INK, PAPER),
    ("completed objective on paper", PAPER_MUTED, PAPER),
    ("past-due objective on paper", PAPER_ALERT, PAPER),
    ("ink on gold (selection)", INK, GOLD),
    ("text on grass button", TEXT, BTN_GRASS),
    ("text on red button", TEXT, BTN_RED),
    ("disabled text on disabled bg", DISABLED_TEXT, DISABLED_BG),
]
# non-text indicators (WCAG 1.4.11 asks for >= 3:1 against neighbours)
UI_PAIRS = [
    ("focus ring vs wood", FOCUS_RING, WOOD),
    ("focus ring vs dirt", FOCUS_RING, DIRT),
    ("focus ring vs dark dirt", FOCUS_RING, DIRT_DK),
    ("focus ring vs stone", FOCUS_RING, STONE),
    ("focus ring vs dark stone", FOCUS_RING, STONE_DK),
    ("focus ring vs sky", INK, SKY),           # header uses an ink ring on sky
    ("selected slot ring vs dirt", SELECTED_RING, DIRT_DK),
    ("xp fill vs xp track", XP, XP_DK),
]


def _lum(hex_colour: str) -> float:
    h = hex_colour.lstrip("#")
    out = []
    for i in (0, 2, 4):
        c = int(h[i:i + 2], 16) / 255
        out.append(c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4)
    return 0.2126 * out[0] + 0.7152 * out[1] + 0.0722 * out[2]


def contrast(a: str, b: str) -> float:
    la, lb = _lum(a), _lum(b)
    return (max(la, lb) + 0.05) / (min(la, lb) + 0.05)


# --- fonts & scale ------------------------------------------------------------
class Theme:
    """Created once per Tk root, after fonts.resolve_families()."""

    def __init__(self, root, font_report):
        self.root = root
        self.report = font_report
        try:
            dpi = root.winfo_fpixels("1i")
        except Exception:  # noqa: BLE001
            dpi = 96
        # integer scale keeps pixel art crisp
        self.S = 2 if dpi >= 160 else 1
        head = font_report.heading_family or "TkDefaultFont"
        label = font_report.label_family or head
        body = tkfont.nametofont("TkDefaultFont", root=root).actual("family")
        fallback = font_report.using_fallback
        hw = "bold" if fallback else "normal"
        self.title = tkfont.Font(root=root, family=head, size=24, weight="bold")
        self.h1 = tkfont.Font(root=root, family=head, size=18, weight=hw)
        self.h2 = tkfont.Font(root=root, family=head, size=14, weight=hw)
        self.button = tkfont.Font(root=root, family=head, size=12, weight=hw)
        self.kicker = tkfont.Font(root=root, family=label, size=10, weight="bold" if fallback else "normal")
        self.timer = tkfont.Font(root=root, family=head, size=64, weight="bold")
        self.body = tkfont.Font(root=root, family=body, size=12)
        self.body_b = tkfont.Font(root=root, family=body, size=12, weight="bold")
        self.small = tkfont.Font(root=root, family=body, size=10)
        self.tiny = tkfont.Font(root=root, family=body, size=9)
        self.reading = tkfont.Font(root=root, family=body, size=13)

    def px(self, n: int) -> int:
        return int(n * self.S)
