"""Original pixel-art icons and block textures, drawn in code (no external assets).

Each icon is a 16x16 character grid; letters map to colours in ICON_COLOURS
and '.' is transparent. Images are enlarged with PhotoImage.zoom (nearest
neighbour) so edges stay crisp.
"""
from __future__ import annotations

import random
import tkinter as tk
from typing import Dict, List, Tuple

from . import theme as T

ICON_COLOURS = {
    "K": "#1E1A16", "B": "#8B5A2B", "P": "#EFE6CF", "L": "#9B8F78", "R": "#B8382F",
    "W": "#C9CED3", "G": "#E8C15A", "Y": "#F5D547", "S": "#8A9096", "D": "#5C3C24",
    "g": T.GRASS, "h": T.GRASS_HI, "d": T.DIRT, "e": T.DIRT_DK, "f": T.DIRT_HI,
    "c": "#4CAF50", "w": "#FFFFFF",
}

ICONS: Dict[str, Tuple[str, ...]] = {
    "journal": ("................", ".BBBBBBBBBBBB...", ".BPPPPPPPPPPBK..", ".BPLLLLLLLLPBK..",
                ".BPPPPPPPPPPBK..", ".BPLLLLLLLPPBK..", ".BPPPPPPPPPPBK..", ".BPLLLLLLLLPBK..",
                ".BPPPPPPPPPPBK..", ".BPLLLLLPPPPBK..", ".BPPPPPPPPPPBK..", ".BRRRRRRRRRRBK..",
                ".BBBBBBBBBBBBK..", "..KKKKKKKKKKKK..", "................", "................"),
    "timer": ("................", "....KKKKKKKK....", "....WWWWWWWW....", ".....KGGGGK.....",
              ".....KGGGGK.....", "......KGGK......", ".......KK.......", ".......KK.......",
              "......K..K......", ".....K....K.....", ".....K.GG.K.....", "....KGGGGGGK....",
              "....WWWWWWWW....", "....KKKKKKKK....", "................", "................"),
    "todo": ("................", "..KKKKKKKKKKKK..", "..KPPPPPPPPPPK..", "..KPccPLLLLLPK..",
             "..KPccPPPPPPPK..", "..KPPPPPPPPPPK..", "..KPccPLLLLLPK..", "..KPccPPPPPPPK..",
             "..KPPPPPPPPPPK..", "..KPWWPLLLLLPK..", "..KPWWPPPPPPPK..", "..KPPPPPPPPPPK..",
             "..KKKKKKKKKKKK..", "................", "................", "................"),
    "learn": ("................", "......KKKK......", ".....KYYYYK.....", "....KYYwYYYK....",
              "....KYwYYYYK....", "....KYYYYYYK....", "....KYYYYYYK....", ".....KYYYYK.....",
              "......KYYK......", "......KSSK......", "......KSSK......", "......KKKK......",
              "................", "................", "................", "................"),
    "sources": ("................", ".......KK.......", "..KKKKKKKKKKK...", "..KBBBBBBBBBBK..",
                "..KBLLLLLLLLBK..", "..KBBBBBBBBBBK..", "..KKKKKKKKKKK...", ".......BB.......",
                ".......BB.......", ".......BB.......", ".......BB.......", "......gggg......",
                ".....gggggg.....", "................", "................", "................"),
    "leave": ("................", "...KKKKKKKKK....", "...KBBBBBBBK....", "...KBDDBDDBK....",
              "...KBDDBDDBK....", "...KBBBBBBBK....", "...KBDDBDDBK....", "...KBDDBYDBK....",
              "...KBDDBDDBK....", "...KBBBBBBBK....", "...KBDDBDDBK....", "...KBDDBDDBK....",
              "...KBBBBBBBK....", "...KKKKKKKKK....", "................", "................"),
    "world": ("................", ".KKKKKKKKKKKKKK.", ".KhghhgghhghhgK.", ".KgghgghghgghgK.",
              ".KgdgggdggdgggK.", ".KdedfdddfdedeK.", ".KddedfdedddfdK.", ".KfdddedfdedddK.",
              ".KdedfdddedfdeK.", ".KddfdedfdddedK.", ".KedddfdedfdddK.", ".KdfdedddfdedfK.",
              ".KdddfdedddfddK.", ".KKKKKKKKKKKKKK.", "................", "................"),
}


def make_icon(master, name: str, scale: int) -> tk.PhotoImage:
    rows = ICONS[name]
    img = tk.PhotoImage(master=master, width=16, height=16)
    for y, row in enumerate(rows):
        for x, ch in enumerate(row):
            if ch != ".":
                img.put(ICON_COLOURS[ch], (x, y))
    return img.zoom(scale, scale) if scale > 1 else img


def make_texture(master, colours: List[str], size: int = 16, scale: int = 3, seed: int = 1,
                 top_band: List[str] = None, band_rows: int = 0) -> tk.PhotoImage:
    """A seamless-ish speckled block tile (dirt, stone, grass top)."""
    rnd = random.Random(seed)
    img = tk.PhotoImage(master=master, width=size, height=size)
    rows = []
    for y in range(size):
        pal = top_band if (top_band and y < band_rows) else colours
        rows.append("{" + " ".join(rnd.choice(pal) for _ in range(size)) + "}")
    img.put(" ".join(rows))
    return img.zoom(scale, scale)


def bevel(cv: tk.Canvas, x0, y0, x1, y1, base, hi, dk, b=4, outline=T.OUTLINE, tags=()):
    """Blocky raised panel: light top/left, dark bottom/right, 2px outline."""
    cv.create_rectangle(x0, y0, x1, y1, fill=base, width=0, tags=tags)
    cv.create_rectangle(x0, y0, x1, y0 + b, fill=hi, width=0, tags=tags)
    cv.create_rectangle(x0, y0, x0 + b, y1, fill=hi, width=0, tags=tags)
    cv.create_rectangle(x0, y1 - b, x1, y1, fill=dk, width=0, tags=tags)
    cv.create_rectangle(x1 - b, y0, x1, y1, fill=dk, width=0, tags=tags)
    if outline:
        cv.create_rectangle(x0, y0, x1, y1, outline=outline, width=2, tags=tags)


def tile_image(cv: tk.Canvas, img: tk.PhotoImage, x0, y0, x1, y1, tags=()):
    w, h = img.width(), img.height()
    for y in range(int(y0), int(y1), h):
        for x in range(int(x0), int(x1), w):
            cv.create_image(x, y, image=img, anchor="nw", tags=tags)
