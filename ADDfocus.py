"""ADDfocus — ADHD support and productivity tool.

    python ADDfocus.py                 # pixel-art desktop app (Tkinter)
    python ADDfocus.py --cli           # original console menu
    python ADDfocus.py --no-pixel-font # use the system font only
    python ADDfocus.py --screen timer  # open on a screen (world, library, journal,
                                       #   timer, objectives, sources)

Data (journals, tasks, XP) is saved in ./data next to this file, or in the
folder named by the ADDFOCUS_DATA_DIR environment variable.
The original 2024 script is kept unchanged in legacy/ADDfocus_original.py.
"""
from __future__ import annotations

import argparse
import os
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))
os.environ.setdefault("TK_SILENCE_DEPRECATION", "1")   # macOS system-Tk warning (as in the original)


def _windows_dpi_awareness():
    """Crisp (not blurry) rendering on high-DPI Windows displays. No effect elsewhere."""
    if sys.platform.startswith("win"):
        try:
            import ctypes
            ctypes.windll.shcore.SetProcessDpiAwareness(1)
        except Exception:  # noqa: BLE001 — older Windows: fine to skip
            pass


def run_gui(screen: str = "world", pixel_font: bool = True) -> int:
    try:
        import tkinter  # noqa: F401
    except ImportError:
        print("Tkinter is not available for this Python installation.\n"
              "  macOS: install Python from python.org (includes Tk) or `brew install python-tk`\n"
              "  Ubuntu/Debian: sudo apt install python3-tk\n"
              "You can still use the console version:  python ADDfocus.py --cli", file=sys.stderr)
        return 1
    from ui import fonts
    from ui.app import App
    _windows_dpi_awareness()
    report = fonts.register_bundled_fonts(enabled=pixel_font)
    try:
        app = App(start_screen=screen, font_report=report)
    except tkinter.TclError as exc:
        print(f"Couldn't open a window ({exc}). Try:  python ADDfocus.py --cli", file=sys.stderr)
        return 1
    app.run()
    return 0


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description="ADDfocus — ADHD support and productivity tool")
    parser.add_argument("--cli", action="store_true", help="use the original console menu")
    parser.add_argument("--no-pixel-font", action="store_true", help="use the system font only")
    parser.add_argument("--screen", default="world",
                        choices=["world", "library", "journal", "timer", "objectives", "sources"])
    args = parser.parse_args(argv)
    pixel_font = not args.no_pixel_font and \
        os.environ.get("ADDFOCUS_PIXEL_FONT", "1").strip().lower() not in ("0", "false", "no", "off")
    if args.cli:
        from addfocus_cli import run_cli
        return run_cli(gui_timer=lambda: run_gui("timer", pixel_font))
    return run_gui(args.screen, pixel_font)


if __name__ == "__main__":
    sys.exit(main())
