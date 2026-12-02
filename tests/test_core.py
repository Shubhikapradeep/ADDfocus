"""Unit tests for addfocus_core (no display needed). Run: python -m unittest discover -s tests"""
import datetime as dt
import hashlib
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

import addfocus_core as core  # noqa: E402

# SHA-256 of the files exactly as supplied in the original ADDfocus.zip
ORIGINAL_SHA256 = {
    "ADHDsymp.txt": "b7ec85e59acafacb88015b9ac7604b8f4964689308bce6f9d56b96114760611e",
    "ADHDiss.txt": "89e79ddbe80fa8e4e59c8b3894b4e32a5d7f0be08739d680f7df3dbf281a61b2",
    "ADHDhelp.txt": "6da66b57c7cba5ae6d56fd1fc04b0883be4916195de0e35dadb7c6bdc92920bd",
}


class FakeClock:
    def __init__(self):
        self.t = 1000.0

    def __call__(self):
        return self.t

    def advance(self, s):
        self.t += s


class TempDirCase(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.data = Path(self._tmp.name)

    def tearDown(self):
        self._tmp.cleanup()


class EducationalContent(unittest.TestCase):
    def test_files_are_byte_identical_to_originals(self):
        for name, digest in ORIGINAL_SHA256.items():
            self.assertEqual(hashlib.sha256((ROOT / name).read_bytes()).hexdigest(), digest, name)

    def test_disclaimer_matches_file_word_for_word(self):
        lines = (ROOT / "ADHDhelp.txt").read_text(encoding="utf-8").splitlines()
        self.assertEqual(lines[1].strip(), core.DISCLAIMER)

    def test_pages_read_verbatim(self):
        for key in core.EDU_ORDER:
            ok, text = core.read_edu_page(key)
            self.assertTrue(ok)
            self.assertEqual(text, (ROOT / core.EDU_PAGES[key][1]).read_text(encoding="utf-8"))

    def test_missing_file_gives_message_not_exception(self):
        ok, msg = core.read_text_file(ROOT / "does-not-exist.txt")
        self.assertFalse(ok)
        self.assertIn("could not be found", msg)

    def test_acknowledgements_present(self):
        ok, text = core.read_acknowledgements()
        self.assertTrue(ok, text)
        self.assertIn("Pomodoro", text)
        self.assertIn("SIL Open Font License", text)


class Journal(TempDirCase):
    def test_crud_roundtrip(self):
        j = core.JournalStore(self.data)
        j.create("Monday goals", "Finish essay\n")
        self.assertEqual(j.list(), ["Monday goals"])
        self.assertEqual(j.read("Monday goals"), "Finish essay\n")
        j.save("Monday goals", "Finish essay\nGym\n")
        self.assertEqual(core.JournalStore(self.data).read("Monday goals"), "Finish essay\nGym\n")
        j.rename("Monday goals", "Week 1")
        self.assertEqual(j.list(), ["Week 1"])
        j.delete("Week 1")
        self.assertEqual(j.list(), [])

    def test_append_does_not_store_menu_sentinel(self):
        j = core.JournalStore(self.data)
        j.append("cli", "goal one\n")
        j.append("cli", "goal two\n")
        self.assertEqual(j.read("cli"), "goal one\ngoal two\n")

    def test_names_cannot_escape_journal_folder(self):
        j = core.JournalStore(self.data)
        for bad in ["../ADHDsymp", "..", "/etc/passwd", "a/b", "a\\b", "", "   ", ".hidden",
                    "CON", "x" * 61, "trailing."]:
            with self.assertRaises(core.StorageError, msg=bad):
                j.create(bad)
        with self.assertRaises(core.StorageError):
            j.delete("../../ADHDsymp.txt")
        self.assertTrue((ROOT / "ADHDsymp.txt").exists())

    def test_duplicate_and_collision_protection(self):
        j = core.JournalStore(self.data)
        j.create("A")
        j.create("B", "keep me")
        with self.assertRaises(core.StorageError):
            j.create("a")  # case-insensitive duplicate
        with self.assertRaises(core.StorageError):
            j.rename("A", "b")
        self.assertEqual(j.read("B"), "keep me")

    def test_case_only_rename(self):
        j = core.JournalStore(self.data)
        j.create("notes", "x")
        j.rename("notes", "Notes")
        self.assertEqual(j.list(), ["Notes"])
        self.assertEqual(j.read("Notes"), "x")

    def test_missing_entry_errors(self):
        j = core.JournalStore(self.data)
        for fn in (lambda: j.read("nope"), lambda: j.delete("nope"), lambda: j.rename("nope", "x")):
            with self.assertRaises(core.StorageError):
                fn()

    def test_no_temp_files_left(self):
        j = core.JournalStore(self.data)
        j.create("a", "1")
        j.save("a", "2")
        self.assertEqual(sorted(p.name for p in j.dir.iterdir()), ["a.txt"])


class Tasks(TempDirCase):
    def test_persist_complete_remove(self):
        s = core.TaskStore(self.data)
        a = s.add("Read chapter 3", "2026-10-21")
        b = s.add("Email professor")
        s.set_completed(a.id)
        s2 = core.TaskStore(self.data)  # simulates closing and reopening the app
        self.assertEqual([(t.task, t.due_date, t.completed) for t in s2.tasks],
                         [("Read chapter 3", "2026-10-21", True), ("Email professor", "", False)])
        s2.remove(b.id)
        self.assertEqual([t.task for t in core.TaskStore(self.data).tasks], ["Read chapter 3"])
        self.assertEqual(s2.progress(), (1, 1))

    def test_validation(self):
        s = core.TaskStore(self.data)
        with self.assertRaises(core.StorageError):
            s.add("   ")
        with self.assertRaises(core.StorageError):
            s.add("x", "tomorrow")
        with self.assertRaises(core.StorageError):
            s.add("x", "2026-02-30")
        self.assertEqual(s.tasks, [])

    def test_index_zero_rejected(self):
        s = core.TaskStore(self.data)
        s.add("A")
        s.add("B")
        for bad in (0, -1, 3):
            with self.assertRaises(core.StorageError):
                s.by_index(bad)
        self.assertEqual(s.by_index(2).task, "B")

    def test_corrupt_file_is_kept_aside(self):
        (self.data / "tasks.json").write_text("{not json", encoding="utf-8")
        s = core.TaskStore(self.data)
        self.assertEqual(s.tasks, [])
        self.assertIn("kept as", s.load_warning)
        self.assertEqual(len(list(self.data.glob("tasks.json.corrupt-*"))), 1)
        s.add("fresh")
        self.assertEqual(core.TaskStore(self.data).tasks[0].task, "fresh")

    def test_save_failure_rolls_back(self):
        s = core.TaskStore(self.data)
        s.add("A")
        orig = core.atomic_write_text

        def boom(*a, **k):
            raise OSError(28, "No space left on device")
        core.atomic_write_text = boom
        try:
            with self.assertRaises(core.StorageError):
                s.add("B")
            with self.assertRaises(core.StorageError):
                s.set_completed(s.tasks[0].id)
        finally:
            core.atomic_write_text = orig
        self.assertEqual([(t.task, t.completed) for t in s.tasks], [("A", False)])

    def test_display_order_and_past_due(self):
        s = core.TaskStore(self.data)
        s.add("later", "2026-12-01")
        s.add("no date")
        s.add("soon", "2026-10-01")
        done = s.add("done", "2026-01-01")
        s.set_completed(done.id)
        self.assertEqual([t.task for t in s.sorted_for_display()], ["soon", "later", "no date", "done"])
        self.assertTrue(s.tasks[2].is_past_due(dt.date(2026, 10, 20)))
        self.assertFalse(done.is_past_due(dt.date(2026, 10, 20)))
        self.assertEqual(s.next_objective().task, "soon")


class Pomodoro(unittest.TestCase):
    def run_phase(self, p, clock):
        p.start()
        clock.advance(p.remaining())
        return p.poll()

    def test_lengths_and_initial_display(self):
        p = core.PomodoroCycle(clock=FakeClock())
        self.assertEqual((core.WORK_T, core.SHORT_T, core.LONG_T), (1500, 300, 900))
        self.assertEqual(p.display(), "25:00")

    def test_full_cycle_long_break_after_four(self):
        c = FakeClock()
        p = core.PomodoroCycle(clock=c)
        seen = []
        for _ in range(8):
            tr = self.run_phase(p, c)
            seen.append((tr.finished, tr.next_phase, tr.focus_completed))
        F, S, L = core.FOCUS, core.SHORT_BREAK, core.LONG_BREAK
        self.assertEqual(seen, [(F, S, True), (S, F, False), (F, S, True), (S, F, False),
                                (F, S, True), (S, F, False), (F, L, True), (L, F, False)])
        self.assertEqual(p.completed_focus, 4)

    def test_original_messages(self):
        c = FakeClock()
        p = core.PomodoroCycle(clock=c)
        tr = self.run_phase(p, c)
        self.assertEqual((tr.title, tr.message), ("Good job!", "Take a short break and stretch your legs!"))
        tr = self.run_phase(p, c)
        self.assertEqual((tr.title, tr.message), ("Work Time", "Get back to work!"))
        for _ in range(5):
            tr = self.run_phase(p, c)
        self.assertEqual((tr.title, tr.message), ("Great job!", "Take a long break and rest your mind."))
        self.assertEqual(p.display(), "15:00")

    def test_stop_start_does_not_double_speed(self):
        c = FakeClock()
        p = core.PomodoroCycle(clock=c)
        p.start(); p.stop(); p.start(); p.start()
        c.advance(3)
        self.assertAlmostEqual(p.remaining(), 1497)
        p.stop()
        c.advance(100)  # paused time doesn't count
        self.assertAlmostEqual(p.remaining(), 1497)

    def test_stop_and_reset_never_complete_a_phase(self):
        c = FakeClock()
        p = core.PomodoroCycle(clock=c)
        p.start()
        c.advance(1499)
        p.stop()
        p.reset()
        self.assertIsNone(p.poll())
        self.assertEqual((p.phase, p.completed_focus, p.display()), (core.FOCUS, 0, "25:00"))

    def test_sessions_until_long_break(self):
        c = FakeClock()
        p = core.PomodoroCycle(clock=c)
        self.assertEqual(p.sessions_until_long_break(), 4)
        self.run_phase(p, c)
        self.assertEqual(p.sessions_until_long_break(), 3)


class Progress(TempDirCase):
    def test_award_persist_level(self):
        p = core.ProgressStore(self.data)
        day = dt.date(2026, 10, 20)
        for _ in range(5):
            p.award_focus_session(day)
        p2 = core.ProgressStore(self.data)
        self.assertEqual((p2.xp, p2.focus_sessions, p2.level, p2.xp_into_level), (125, 5, 2, 25))
        self.assertEqual(p2.today_count(day), 5)
        self.assertIn("5 focus blocks today", p2.encouragement(day))

    def test_no_decrement_api(self):
        p = core.ProgressStore(self.data)
        self.assertFalse([m for m in dir(p) if any(w in m.lower() for w in ("deduct", "remove", "penal", "decrement"))])

    def test_corrupt_progress(self):
        (self.data / "progress.json").write_text("[]", encoding="utf-8")
        p = core.ProgressStore(self.data)
        self.assertEqual(p.xp, 0)
        self.assertIsNotNone(p.load_warning)


if __name__ == "__main__":
    unittest.main()
