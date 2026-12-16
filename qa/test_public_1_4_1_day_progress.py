"""BLUE 1.4.1 — 「최종 정리」 계산 중: 설명 줄 대신 진행 막대 + 「계산 중 i/n · 퍼센트 · 남은 시간」 한 줄."""
import tkinter as tk
import unittest
from unittest import mock

from live import day_board as db
from live import ui_theme as th


class DayProgress(unittest.TestCase):
    def setUp(self):
        try:
            self.root = tk.Tk()
        except tk.TclError as e:
            self.skipTest(f"Tk 없음: {e}")
        self.root.withdraw()
        body = tk.Frame(self.root)
        body.pack()
        db.build_panel(self.root, body, row=0)

    def tearDown(self):
        self.root.destroy()

    def test_parts(self):
        self.assertEqual(db.progress_parts({"i": 35, "n": 39, "new": 39}), (35, 39, 90, 16))
        self.assertEqual(db.progress_parts({"i": 0, "n": 0, "new": 0}), (0, 0, 0, 0))

    def test_bar_and_single_line(self):
        st = db._st(self.root)
        key = ("k",)
        st["shown"] = key
        st["jobs"][key] = {"i": 35, "n": 39, "new": 39, "t0": 0, "done": False, "res": None}
        with mock.patch.object(self.root, "after"):
            db._poll(self.root, key)
        p = st["panel"]
        self.assertEqual(p["sub"].get(), "")
        self.assertEqual(p["prog"]["label"].cget("text"), "계산 중 35/39 · 90% · 남은 약 16초")
        self.assertEqual(len(p["left"].winfo_children()), 1)              # 줄은 하나 (막대 + 글자)
        self.assertAlmostEqual(p["prog"]["canvas"].coords("fill")[2], int(th.px(db.PROG_W) * 0.9), delta=1)

    def test_coach_text_bar(self):
        self.assertEqual(db._progress_text({"i": 5, "n": 10, "new": 5}), "▰▰▰▰▰▱▱▱▱▱ 계산 중 5/10 · 50% · 남은 약 20초")


if __name__ == "__main__":
    unittest.main()
