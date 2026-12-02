"""GUI workflow tests: drive the real Tkinter widgets.

Needs a display. On Linux CI:  xvfb-run -a python -m unittest tests.test_gui
Dialogs are replaced by scripted answers; the Pomodoro clock is faked.
"""
import datetime as dt
import shutil
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

try:
    import tkinter as tk
    _r = tk.Tk()
    _r.destroy()
except Exception as exc:  # noqa: BLE001
    raise unittest.SkipTest(f"no Tk display available: {exc}")

import addfocus_core as core  # noqa: E402
from ui import fonts  # noqa: E402
from ui.app import App  # noqa: E402
from ui.widgets import CanvasControl  # noqa: E402


class FakeClock:
    def __init__(self):
        self.t = 0.0

    def __call__(self):
        return self.t


class GuiCase(unittest.TestCase):
    font_enabled = True

    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.data = Path(self._tmp.name)
        self.app = None
        self.make_app()

    def make_app(self, **kw):
        if self.app is not None and self.app.root.winfo_exists():
            self.app.root.destroy()
        self.clock = FakeClock()
        kw.setdefault("font_report", fonts.register_bundled_fonts(enabled=self.font_enabled))
        self.app = App(data_dir=self.data, clock=self.clock, **kw)
        self.notes, self.answers, self.confirms, self.choices = [], [], [], []
        self.app.notify = lambda t, m: self.notes.append((t, m))
        self.app.ask_text = lambda *a, **k: self.answers.pop(0)
        self.app.confirm = lambda *a, **k: self.confirms.pop(0)
        self.app.ask_choice = lambda *a, **k: self.choices.pop(0)
        self.app.root.geometry("1100x740+0+0")
        self.pump()
        return self.app

    def pump(self, n=5):
        for _ in range(n):
            self.app.root.update()

    def tearDown(self):
        try:
            if self.app.root.winfo_exists():
                self.app._cancel_tick()
                self.app.root.destroy()
        except tk.TclError:
            pass
        self._tmp.cleanup()

    def key(self, widget, seq):
        self.app.root.focus_force()
        widget.focus_set()
        self.pump(2)
        widget.event_generate(seq)
        self.pump(3)


class Navigation(GuiCase):
    def test_hotbar_numbers_follow_original_menu(self):
        expected = {1: "library", 2: "journal", 3: "timer", 4: "objectives", 5: "sources"}
        for n, key in expected.items():
            self.app.slots[n].invoke()
            self.pump()
            self.assertEqual(self.app.current, key)
            self.assertTrue(self.app.slots[n].selected)

    def test_keyboard_shortcuts(self):
        world = self.app.screens["world"]
        self.key(world.tiles["library"], "<Key-2>")
        self.assertEqual(self.app.current, "journal")
        self.key(self.app.screens["journal"].listbox, "<Escape>")
        self.assertEqual(self.app.current, "world")
        # digits typed into a text field stay in the field
        self.app.show("objectives")
        entry = self.app.screens["objectives"].task_entry
        self.key(entry, "<Key-3>")
        self.assertEqual(self.app.current, "objectives")
        self.assertEqual(entry.get(), "3")
        self.key(entry, "<Control-Key-3>")
        self.assertEqual(self.app.current, "timer")

    def test_tiles_open_screens(self):
        for key, tile in self.app.screens["world"].tiles.items():
            self.app.show("world")
            tile.invoke()
            self.assertEqual(self.app.current, key)

    def test_tab_order_only_visits_visible_widgets_and_shows_focus_ring(self):
        for key in ("world", "journal", "timer", "objectives", "library", "sources"):
            self.app.show(key)
            self.pump()
            w = self.app.screens[key].first_focus()
            w.focus_force()
            self.pump()
            seen = []
            for _ in range(30):
                w = w.tk_focusNext()
                if w is None or w in seen:
                    break
                seen.append(w)
                w.focus_force()
                self.pump(2)
                self.assertTrue(w.winfo_viewable(), f"{key}: hidden widget {w} in Tab order")
                if isinstance(w, CanvasControl):
                    self.assertTrue(w.has_focus, f"{key}: no focus ring on {w}")
                    self.assertTrue(w.find_withtag("all"))
                else:
                    self.assertGreaterEqual(int(w.cget("highlightthickness")), 3)
            self.assertGreater(len(seen), 3, key)

    def test_responsive_tiles(self):
        world = self.app.screens["world"]
        for geo in ("900x660", "1600x1000"):
            self.app.root.geometry(geo + "+0+0")
            self.pump(10)
            self.app.root.after(60)
            self.pump(10)
            right = world.tiles_frame.winfo_rootx() + world.tiles_frame.winfo_width()
            for t in world.tiles.values():
                self.assertTrue(t.winfo_viewable())
                self.assertLessEqual(t.winfo_rootx() + t.winfo_width(), right + 1, geo)


class Journal(GuiCase):
    def test_create_save_read_rename_delete(self):
        self.app.show("journal")
        j = self.app.screens["journal"]
        self.answers.append("Monday goals")
        j.new_btn.invoke()
        self.assertEqual(j.current, "Monday goals")
        j.editor.insert("1.0", "Finish essay\nGym")
        self.pump()
        self.assertTrue(j.dirty)
        self.assertIn("Unsaved", j.status_lbl.cget("text"))
        self.key(j.editor, "<Control-s>")
        self.assertFalse(j.dirty)
        self.assertEqual((self.data / "journals" / "Monday goals.txt").read_text(), "Finish essay\nGym")
        # read back in a fresh app
        self.make_app(start_screen="journal")
        j = self.app.screens["journal"]
        self.assertEqual(j.names, ["Monday goals"])
        j.listbox.selection_set(0)
        j.listbox.event_generate("<<ListboxSelect>>")
        self.pump()
        self.assertEqual(j.editor.get("1.0", "end-1c"), "Finish essay\nGym")
        # rename
        self.answers.append("Week 1")
        j.rename_btn.invoke()
        self.assertEqual(self.app.journal.list(), ["Week 1"])
        self.assertEqual(j.name_lbl.cget("text"), "Week 1")
        # delete: cancel first, then confirm
        self.confirms += [False, True]
        j.delete_btn.invoke()
        self.assertEqual(self.app.journal.list(), ["Week 1"])
        j.delete_btn.invoke()
        self.assertEqual(self.app.journal.list(), [])
        self.assertIsNone(j.current)
        self.assertFalse(j.delete_btn.enabled)

    def test_bad_name_and_duplicate_are_reported(self):
        j = self.app.screens["journal"]
        self.answers += ["../ADHDsymp", "A", "a"]
        j.new_quest()
        j.new_quest()
        j.new_quest()
        self.assertEqual(self.app.journal.list(), ["A"])
        self.assertEqual([t for t, _ in self.notes], ["Couldn't create quest", "Couldn't create quest"])

    def test_unsaved_changes_prompt_when_switching(self):
        self.app.journal.create("A", "a")
        self.app.journal.create("B", "b")
        self.app.show("journal")
        j = self.app.screens["journal"]
        j.open("A")
        j.editor.insert("end", " edited")
        self.pump()
        self.choices.append("cancel")
        j.listbox.selection_clear(0, "end")
        j.listbox.selection_set(1)
        j.listbox.event_generate("<<ListboxSelect>>")
        self.pump()
        self.assertEqual(j.current, "A")
        self.assertTrue(j.dirty)
        self.choices.append("save")
        j.listbox.selection_clear(0, "end")
        j.listbox.selection_set(1)
        j.listbox.event_generate("<<ListboxSelect>>")
        self.pump()
        self.assertEqual(j.current, "B")
        self.assertEqual(self.app.journal.read("A"), "a edited")


class Timer(GuiCase):
    def finish_phase(self):
        self.clock.t += self.app.pomodoro.remaining()
        self.app.tick()
        self.pump()

    def test_focus_break_cycle_messages_and_xp(self):
        self.app.show("timer")
        t = self.app.screens["timer"]
        self.assertEqual(t.time_lbl.cget("text"), "25:00")
        t.start_btn.invoke()
        self.assertTrue(self.app.pomodoro.running)
        self.assertFalse(t.start_btn.enabled)
        self.finish_phase()
        self.assertEqual(self.notes[-1][0], "Good job!")
        self.assertIn("Take a short break and stretch your legs!", self.notes[-1][1])
        self.assertIn("+25 focus XP", self.notes[-1][1])
        self.assertEqual(self.app.progress.xp, 25)
        self.assertEqual((self.app.pomodoro.phase, self.app.pomodoro.running), (core.SHORT_BREAK, True))
        self.assertEqual(t.time_lbl.cget("text"), "05:00")
        self.finish_phase()
        self.assertEqual(self.notes[-1], ("Work Time", "Get back to work!"))
        self.assertEqual(self.app.progress.xp, 25)  # breaks give no XP
        for _ in range(3):
            self.finish_phase()  # focus
            if self.app.pomodoro.phase != core.LONG_BREAK:
                self.finish_phase()  # break
        self.assertEqual(self.notes[-1][0], "Great job!")
        self.assertIn("Take a long break and rest your mind.", self.notes[-1][1])
        self.assertEqual(t.time_lbl.cget("text"), "15:00")
        self.assertEqual(core.ProgressStore(self.data).xp, 100)  # persisted

    def test_stop_reset_never_deduct_and_single_loop(self):
        self.app.progress.award_focus_session()
        t = self.app.screens["timer"]
        self.app.show("timer")
        t.start_btn.invoke()
        first = self.app._tick_id
        self.app.start_timer()                       # a second Start must not add a loop
        self.assertNotIn(first, self.app.root.tk.call("after", "info"))
        self.clock.t += 1499
        t.stop_btn.invoke()
        self.assertFalse(self.app.pomodoro.running)
        self.assertIsNone(self.app._tick_id)
        self.clock.t += 600                          # paused time doesn't count
        self.assertEqual(t.time_lbl.cget("text"), "00:01")
        t.reset_btn.invoke()
        self.assertEqual(t.time_lbl.cget("text"), "25:00")
        self.assertEqual(self.app.progress.xp, 25)
        self.assertEqual(self.notes, [])

    def test_space_toggles_timer(self):
        self.app.show("timer")
        self.pump()
        self.key(self.app.screens["timer"], "<space>")
        self.assertTrue(self.app.pomodoro.running)
        self.key(self.app.screens["timer"], "<space>")
        self.assertFalse(self.app.pomodoro.running)

    def test_world_tile_shows_live_timer(self):
        self.app.start_timer()
        self.clock.t += 65
        self.app.show("world")
        self.app.tick()
        self.assertEqual(self.app.screens["world"].tiles["timer"].status, "Focus · 23:55")


class Objectives(GuiCase):
    def test_add_complete_remove_persist(self):
        self.app.show("objectives")
        o = self.app.screens["objectives"]
        o.task_entry.insert(0, "Read chapter 3")
        o.tomorrow_btn.invoke()
        tomorrow = (dt.date.today() + dt.timedelta(days=1)).isoformat()
        self.assertEqual(o.due_entry.get(), tomorrow)
        o.add_btn.invoke()
        o.task_entry.insert(0, "Old thing")
        o.due_entry.insert(0, "2020-01-01")
        self.key(o.task_entry, "<Return>")
        o.task_entry.insert(0, "Bad date")
        o.due_entry.insert(0, "next week")
        o.add_btn.invoke()
        self.assertEqual(self.notes[-1][0], "Couldn't add objective")
        self.assertEqual(len(self.app.tasks.tasks), 2)
        rows = o.listbox.get(0, "end")
        self.assertTrue(any("Old thing" in r and "(past due)" in r for r in rows))
        # complete the selected one (Read chapter 3) — no XP for objectives
        idx = [i for i, r in enumerate(rows) if "Read chapter 3" in r][0]
        o.listbox.selection_clear(0, "end")
        o.listbox.selection_set(idx)
        o._update_buttons()
        xp_before = self.app.progress.xp
        o.complete_btn.invoke()
        self.assertEqual(self.app.progress.xp, xp_before)
        self.assertIn("2", o.progress_lbl.cget("text"))
        self.assertEqual(o.progress_lbl.cget("text"), "Objectives complete: 1 of 2")
        # persisted across restart
        self.make_app(start_screen="objectives")
        o = self.app.screens["objectives"]
        saved = {t.task: t for t in self.app.tasks.tasks}
        self.assertTrue(saved["Read chapter 3"].completed)
        self.assertEqual(saved["Read chapter 3"].due_date, tomorrow)
        self.assertTrue(any("[✓]" in r and "Read chapter 3" in r for r in o.listbox.get(0, "end")))
        # remove with confirmation
        idx = [i for i, r in enumerate(o.listbox.get(0, "end")) if "Old thing" in r][0]
        o.listbox.selection_set(idx)
        o._update_buttons()
        self.confirms.append(True)
        o.remove_btn.invoke()
        self.assertEqual([t.task for t in core.TaskStore(self.data).tasks], ["Read chapter 3"])

    def test_corrupt_tasks_file_warns_and_keeps_copy(self):
        (self.data / "tasks.json").write_text("{oops", encoding="utf-8")
        self.make_app()
        self.app.root.after(400)
        self.pump(10)
        self.assertTrue(any("kept as" in m for _, m in self.notes))
        self.assertEqual(len(list(self.data.glob("tasks.json.corrupt-*"))), 1)


class Library(GuiCase):
    def test_pages_verbatim_with_disclaimer_and_read_only(self):
        self.app.show("library")
        lib = self.app.screens["library"]
        for key in core.EDU_ORDER:
            lib.book_btns[key].invoke()
            self.pump()
            fname = core.EDU_PAGES[key][1]
            self.assertEqual(lib.text.get("1.0", "end-1c"), (ROOT / fname).read_text(encoding="utf-8"))
            self.assertEqual(lib.disclaimer_lbl.cget("text"), core.DISCLAIMER)
            self.assertTrue(lib.disclaimer_lbl.winfo_viewable())
            self.assertTrue(lib.book_btns[key].selected)
        before = lib.text.get("1.0", "end")
        self.key(lib.text, "<Key-x>")
        self.assertEqual(lib.text.get("1.0", "end"), before)

    def test_missing_files_do_not_crash(self):
        empty = Path(tempfile.mkdtemp())
        try:
            self.make_app(app_dir=empty, start_screen="library")
            self.assertIn("couldn't be loaded", self.app.screens["library"].text.get("1.0", "end"))
            self.app.show("sources")
            self.assertIn("couldn't be loaded", self.app.screens["sources"].text.get("1.0", "end"))
        finally:
            shutil.rmtree(empty)

    def test_sources(self):
        self.app.show("sources")
        s = self.app.screens["sources"]
        self.assertEqual(s.text.get("1.0", "end-1c"), (ROOT / "acknowledgements.txt").read_text(encoding="utf-8"))
        self.assertIn("Font status", s.font_lbl.cget("text"))


class Leave(GuiCase):
    def test_leave_guards(self):
        self.app.journal.create("A", "a")
        j = self.app.screens["journal"]
        j.open("A")
        j.editor.insert("end", "!")
        self.pump()
        self.choices.append("cancel")
        self.app.slots[6].invoke()
        self.assertTrue(self.app.root.winfo_exists())
        self.choices.append("save")
        self.app.start_timer()
        self.confirms.append(False)
        self.app.leave()
        self.assertTrue(self.app.root.winfo_exists())
        self.assertEqual(self.app.journal.read("A"), "a!")
        self.confirms.append(True)
        self.app.leave()
        with self.assertRaises(tk.TclError):
            self.app.root.winfo_exists()


class FontFallback(GuiCase):
    font_enabled = False

    def test_app_runs_with_system_font(self):
        self.assertTrue(self.app.font_report.using_fallback)
        self.assertNotIn(self.app.theme.h1.actual("family"), ("Pixelify Sans", "Silkscreen"))
        for key in self.app.screens:
            self.app.show(key)
            self.pump()

    def test_broken_font_folder_falls_back(self):
        rep = fonts.register_bundled_fonts(font_dir=Path("/nonexistent"), enabled=True)
        self.make_app(font_report=rep)
        self.assertTrue(self.app.font_report.using_fallback)
        self.assertIn("missing", self.app.font_report.summary())


class PixelFontLoaded(GuiCase):
    def test_pixel_font_in_use_on_this_platform(self):
        if not sys.platform.startswith("linux"):
            self.skipTest("only verified on Linux here")
        self.assertFalse(self.app.font_report.using_fallback, self.app.font_report.summary())
        self.assertEqual(self.app.theme.h1.actual("family"), "Pixelify Sans")


if __name__ == "__main__":
    unittest.main()
