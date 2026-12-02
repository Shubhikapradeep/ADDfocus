# Bundled pixel fonts: how ADDfocus loads them

ADDfocus ships two fonts in `assets/fonts/`, both under the SIL Open Font License 1.1
(licence texts included next to them):

| Font | File | Used for |
|---|---|---|
| Pixelify Sans | `PixelifySans-Variable.ttf` | Title, headings, button labels, timer digits |
| Silkscreen | `Silkscreen-Regular.ttf` | Small all-caps section labels |

Body text, journal text, objectives and the ADHD pages always use your **system font** for readability.

## Safety guarantees

* **Nothing is installed.** No font file is copied anywhere. No system or user font folder,
  registry key or settings file is touched, and no admin rights are needed.
* **Process-only.** The fonts are registered for the running ADDfocus process and vanish when it exits.
  Other apps never see them.
* **Fails safe.** Every OS call is wrapped. If anything goes wrong (missing file, OS refuses,
  unusual Python build), ADDfocus uses the system font and carries on. The *Sources* screen shows a
  "Font status" line saying which happened.
* **Opt out** with `python ADDfocus.py --no-pixel-font` or the environment variable
  `ADDFOCUS_PIXEL_FONT=0`. Registration is then skipped entirely.

## Per-platform mechanism (`ui/fonts.py`)

| Platform | Call | Scope | Tested? |
|---|---|---|---|
| Linux / BSD (X11) | fontconfig `FcConfigAppFontAddFile(NULL, path)` | in-memory "application font" of this process | **Yes** (Ubuntu 24.04, Tk 8.6, Xvfb): pixel font loads with zero fonts installed |
| macOS | CoreText `CTFontManagerRegisterFontsForURL(url, kCTFontManagerScopeProcess, …)` | this process | **No, untested.** Code path only verified to fail safely when CoreText is absent |
| Windows | `gdi32.AddFontResourceExW(path, FR_PRIVATE, 0)` | private to this process | **No, untested.** Code path only verified to fail safely when `WinDLL` is absent |

Registration happens **before** the Tk window is created. Afterwards ADDfocus asks Tk which
font families it can actually see, and uses the pixel font only if Tk confirms it.

### Checking it on your Mac

1. `python3 ADDfocus.py`, then press **5** (Sources) and read the *Font status* line at the bottom.
   * `Pixel font loaded for this session via macOS CoreText process-scope registration` means it worked.
   * `Pixel font unavailable (…); using system font` means it fell back safely. The reason is in brackets.
2. Font Book will **not** list Pixelify Sans or Silkscreen, before or after running ADDfocus.
   That is expected and confirms nothing was installed.
3. Possible Mac-specific wrinkle: some Tk builds (notably Apple's old system Tk 8.5) may not
   see process-registered fonts. The fallback covers this. The python.org installers ship a
   modern Tk 8.6 and are the recommended setup.

### Windows note

ADDfocus also calls `SetProcessDpiAwareness(1)` on Windows so text and pixel art aren't blurred on
high-DPI screens (untested here). Pixelify Sans is a *variable* font. If an older Windows GDI
build can't use it, Tk won't list the family and the app falls back to Silkscreen for headings,
or to the system font.
