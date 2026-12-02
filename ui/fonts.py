"""Load ADDfocus's bundled pixel fonts for THIS PROCESS ONLY — never installs them.

Safety rules (see FONTS.md):
* Nothing is copied into any font folder, no registry/system settings change,
  no admin rights needed. Registrations disappear when ADDfocus exits.
* Every platform call is wrapped; any failure just means the readable system
  font is used instead. The app never fails to start because of fonts.
* Opt out entirely with  --no-pixel-font  or  ADDFOCUS_PIXEL_FONT=0.

Platform mechanisms
* Windows : gdi32.AddFontResourceExW(path, FR_PRIVATE)   (process-private)
* macOS   : CoreText CTFontManagerRegisterFontsForURL(..., kCTFontManagerScopeProcess)
* Linux/BSD (X11, fontconfig): FcConfigAppFontAddFile(current config, path)
            — in-memory "application font", nothing written to disk.

Registration must run BEFORE tkinter.Tk() is created; resolve_families() must
run AFTER, and confirms with Tk itself which families actually loaded.
"""
from __future__ import annotations

import ctypes
import ctypes.util
import os
import sys
from dataclasses import dataclass, field
from pathlib import Path
from typing import Dict, List, Optional

FONT_DIR = Path(__file__).resolve().parent.parent / "assets" / "fonts"
BUNDLED = {
    "Pixelify Sans": "PixelifySans-Variable.ttf",
    "Silkscreen": "Silkscreen-Regular.ttf",
}
_TTF_MAGIC = (b"\x00\x01\x00\x00", b"OTTO", b"true")


@dataclass
class FontReport:
    enabled: bool = True
    platform_method: str = ""
    registered: Dict[str, bool] = field(default_factory=dict)
    errors: List[str] = field(default_factory=list)
    heading_family: Optional[str] = None   # filled in by resolve_families
    label_family: Optional[str] = None
    using_fallback: bool = True

    def summary(self) -> str:
        if not self.enabled:
            return "Pixel font disabled by user setting; using system font."
        if self.using_fallback:
            why = "; ".join(self.errors) or "font not visible to Tk"
            return f"Pixel font unavailable ({why}); using system font."
        return f"Pixel font loaded for this session via {self.platform_method}."


def pixel_fonts_enabled(argv: Optional[List[str]] = None) -> bool:
    argv = sys.argv if argv is None else argv
    if "--no-pixel-font" in argv:
        return False
    return os.environ.get("ADDFOCUS_PIXEL_FONT", "1").strip().lower() not in ("0", "false", "no", "off")


def _looks_like_font(path: Path) -> bool:
    try:
        with open(path, "rb") as fh:
            return fh.read(4) in _TTF_MAGIC
    except OSError:
        return False


# -- per-platform registration (each returns True/False, never raises) -------
def _register_windows(path: Path) -> bool:
    FR_PRIVATE = 0x10
    gdi32 = ctypes.WinDLL("gdi32")  # type: ignore[attr-defined]
    fn = gdi32.AddFontResourceExW
    fn.argtypes = [ctypes.c_wchar_p, ctypes.c_uint32, ctypes.c_void_p]
    fn.restype = ctypes.c_int
    return fn(str(path), FR_PRIVATE, None) > 0


def _register_macos(path: Path) -> bool:
    ct = ctypes.cdll.LoadLibrary("/System/Library/Frameworks/CoreText.framework/CoreText")
    cf = ctypes.cdll.LoadLibrary("/System/Library/Frameworks/CoreFoundation.framework/CoreFoundation")
    cf.CFURLCreateFromFileSystemRepresentation.restype = ctypes.c_void_p
    cf.CFURLCreateFromFileSystemRepresentation.argtypes = [ctypes.c_void_p, ctypes.c_char_p,
                                                           ctypes.c_long, ctypes.c_bool]
    cf.CFRelease.argtypes = [ctypes.c_void_p]
    ct.CTFontManagerRegisterFontsForURL.restype = ctypes.c_bool
    ct.CTFontManagerRegisterFontsForURL.argtypes = [ctypes.c_void_p, ctypes.c_uint32,
                                                    ctypes.POINTER(ctypes.c_void_p)]
    kCTFontManagerScopeProcess = 1
    raw = os.fsencode(str(path))
    url = cf.CFURLCreateFromFileSystemRepresentation(None, raw, len(raw), False)
    if not url:
        return False
    err = ctypes.c_void_p()
    try:
        ok = ct.CTFontManagerRegisterFontsForURL(url, kCTFontManagerScopeProcess, ctypes.byref(err))
    finally:
        cf.CFRelease(url)
        if err.value:
            cf.CFRelease(err)
    return bool(ok)


_fc = None


def _register_fontconfig(path: Path) -> bool:
    global _fc
    if _fc is None:
        name = ctypes.util.find_library("fontconfig") or "libfontconfig.so.1"
        _fc = ctypes.CDLL(name)
        _fc.FcInit.restype = ctypes.c_int
        _fc.FcConfigAppFontAddFile.argtypes = [ctypes.c_void_p, ctypes.c_char_p]
        _fc.FcConfigAppFontAddFile.restype = ctypes.c_int
        _fc.FcInit()
    # NULL config = the current (default) config that Tk/Xft will use.
    return bool(_fc.FcConfigAppFontAddFile(None, os.fsencode(str(path))))


def register_bundled_fonts(font_dir: Path = FONT_DIR, enabled: Optional[bool] = None,
                           platform: Optional[str] = None) -> FontReport:
    """Call once, before tkinter.Tk(). Never raises."""
    report = FontReport(enabled=pixel_fonts_enabled() if enabled is None else enabled)
    if not report.enabled:
        return report
    plat = platform or sys.platform
    if plat.startswith("win"):
        method, fn = "Windows private font (AddFontResourceExW, FR_PRIVATE)", _register_windows
    elif plat == "darwin":
        method, fn = "macOS CoreText process-scope registration", _register_macos
    else:
        method, fn = "fontconfig application font (FcConfigAppFontAddFile)", _register_fontconfig
    report.platform_method = method
    for family, fname in BUNDLED.items():
        path = Path(font_dir) / fname
        if not path.is_file() or not _looks_like_font(path):
            report.registered[family] = False
            report.errors.append(f"{fname} missing or not a font file")
            continue
        try:
            report.registered[family] = bool(fn(path.resolve()))
            if not report.registered[family]:
                report.errors.append(f"{family}: OS refused registration")
        except Exception as exc:  # noqa: BLE001 — any OS/ctypes failure -> fallback
            report.registered[family] = False
            report.errors.append(f"{family}: {type(exc).__name__}: {exc}")
    return report


def resolve_families(root, report: FontReport) -> FontReport:
    """After Tk exists: pick families Tk can actually see, else fall back."""
    import tkinter.font as tkfont
    try:
        available = {f.lower(): f for f in tkfont.families(root)}
    except Exception:  # noqa: BLE001
        available = {}
    fallback = tkfont.nametofont("TkDefaultFont", root=root).actual("family")

    def pick(name: str) -> Optional[str]:
        if report.enabled and report.registered.get(name):
            return available.get(name.lower())
        return None

    pixel = pick("Pixelify Sans")
    tiny = pick("Silkscreen") or pixel
    report.heading_family = pixel or pick("Silkscreen") or fallback
    report.label_family = tiny or fallback
    report.using_fallback = pixel is None
    if report.enabled and pixel is None and not report.errors:
        report.errors.append("registered, but Tk could not see the family")
    return report
