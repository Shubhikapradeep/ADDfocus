"""End-to-end console tests: run `ADDfocus.py --cli` as a subprocess with piped input."""
import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
ENTRY = ROOT / "ADDfocus.py"


class CLI(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.data = Path(self._tmp.name)

    def tearDown(self):
        self._tmp.cleanup()

    def run_cli(self, stdin: str, cwd=None):
        env = dict(os.environ, ADDFOCUS_DATA_DIR=str(self.data))
        p = subprocess.run([sys.executable, str(ENTRY), "--cli"], input=stdin, text=True,
                           capture_output=True, timeout=30, env=env, cwd=cwd or tempfile.gettempdir())
        self.assertEqual(p.returncode, 0, p.stderr)
        self.assertNotIn("Traceback", p.stderr)
        return p.stdout

    def test_bad_input_and_loop_back(self):
        out = self.run_cli("abc\n9\n6\n")
        self.assertIn("Please enter a number", out)
        self.assertIn("Invalid choice entered", out)
        self.assertEqual(out.count("Welcome to ADDfocus tool"), 3)  # returned to menu each time
        self.assertIn("You are leaving ADDfocus tool.", out)

    def test_learn_pages_from_other_cwd_with_disclaimer(self):
        out = self.run_cli("1\n1\n1\n2\n1\n3\n6\n", cwd="/")
        for f in ("ADHDsymp.txt", "ADHDiss.txt", "ADHDhelp.txt"):
            self.assertIn((ROOT / f).read_text(encoding="utf-8").strip(), out)
        self.assertGreaterEqual(out.count("does not act as a substitute for medical advice"), 3)

    def test_journal_flow(self):
        out = self.run_cli("2\nwrite\nMonday\nFinish essay\nGym\nmenu\nread\nMonday\n"
                           "rename\nMonday\nWeek 1\nlist\ndelete\nWeek 1\nn\nlist\n"
                           "delete\n../ADHDsymp\ny\nbogus\nexit\n6\n")
        self.assertIn("Finish essay\nGym", out)
        self.assertEqual((self.data / "journals" / "Week 1.txt").read_text(), "Finish essay\nGym\n")
        self.assertIn("Nothing deleted.", out)
        self.assertIn("There was a problem", out)        # path-like name refused
        self.assertIn("Unknown option 'bogus'", out)
        self.assertIn("You are leaving time bullet journal", out)
        self.assertIn("Welcome to ADDfocus tool", out.split("You are leaving time bullet journal")[1])
        self.assertTrue((ROOT / "ADHDsymp.txt").exists())

    def test_todo_persists_and_validates(self):
        self.run_cli("4\n1\nRead ch 3\n2026-10-21\n1\nEmail prof\n\n1\nBad\ntomorrow\n"
                     "3\n0\n3\nx\n3\n1\n5\n6\n")
        saved = json.loads((self.data / "tasks.json").read_text())
        self.assertEqual([(t["task"], t["due_date"], t["completed"]) for t in saved["tasks"]],
                         [("Read ch 3", "2026-10-21", True), ("Email prof", "", False)])
        out = self.run_cli("4\n2\n4\n2\n2\n5\n6\n")      # new process: tasks still there
        self.assertIn("1. Read ch 3 (Due: 2026-10-21), Completed: Yes", out)
        self.assertIn("Task 'Email prof' has been removed", out)

    def test_sources(self):
        out = self.run_cli("5\n6\n")
        self.assertIn("Sources used / Acknowledgements", out)

    def test_eof_exits_cleanly(self):
        out = self.run_cli("2\n")
        self.assertIn("You are leaving ADDfocus tool.", out)


if __name__ == "__main__":
    unittest.main()
