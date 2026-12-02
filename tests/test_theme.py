import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
try:
    from ui import theme
except ImportError as exc:  # tkinter missing on this interpreter
    raise unittest.SkipTest(f"tkinter unavailable: {exc}")


class Contrast(unittest.TestCase):
    def test_text_pairs_meet_wcag_aa(self):
        for label, fg, bg in theme.TEXT_PAIRS:
            with self.subTest(label):
                self.assertGreaterEqual(theme.contrast(fg, bg), 4.5, label)

    def test_indicators_meet_3_to_1(self):
        for label, fg, bg in theme.UI_PAIRS:
            with self.subTest(label):
                self.assertGreaterEqual(theme.contrast(fg, bg), 3.0, label)

    def test_stone_fix(self):
        self.assertGreaterEqual(theme.contrast(theme.MUTED, theme.STONE), 4.5)


if __name__ == "__main__":
    unittest.main()
