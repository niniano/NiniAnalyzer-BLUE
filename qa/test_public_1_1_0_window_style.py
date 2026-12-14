"""1.1.0 「공대 계획」 · 「WoW 달력」 창 모양 — 실제 창을 띄워 확인 (Xvfb)."""
import os
import sys
import tempfile
import tkinter as tk
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from live import raid_plans_ui as UI  # noqa: E402
from live import ui_theme as T  # noqa: E402


def _walk(w):
    yield w
    for c in w.winfo_children():
        yield from _walk(c)


class RaidPlanWindow(unittest.TestCase):
    def setUp(self):
        try:
            self.root = tk.Tk()
        except tk.TclError as e:
            self.skipTest(f"화면 없음: {e}")
        self.root.geometry("1200x800+0+0")
        self.tmp = tempfile.TemporaryDirectory()
        self.p = mock.patch.object(UI, "plan_file", lambda: Path(self.tmp.name) / "raid_plans.json")
        self.p.start()

    def tearDown(self):
        self.p.stop()
        self.tmp.cleanup()
        self.root.destroy()

    def open(self):
        win = UI.PlanWindow(self.root)
        win.win.update_idletasks()
        win.win.update()
        return win

    def test_radios_not_all_marked_when_unset(self):
        win = self.open()
        radios = [w for w in _walk(win.win) if isinstance(w, tk.Radiobutton)]
        self.assertEqual(len(radios), 4)   # 1.4.0: 남쪽 3번(보호막 알 2개만 깨고 큰 알) 추가
        for r in radios:
            self.assertNotEqual(r.cget("tristatevalue"), "", "빈 값이면 「정하지 않음」 때 세 칸이 다 찍혀 보임")
        self.assertEqual(win.v_south.get(), "")

    def test_texts_fit_window(self):
        win = self.open()
        width = win.win.winfo_width()
        self.assertGreaterEqual(width, 480)
        for w in _walk(win.win):
            if isinstance(w, (tk.Label, tk.Radiobutton)) and w.winfo_ismapped():
                right = w.winfo_rootx() - win.win.winfo_rootx() + w.winfo_reqwidth()
                self.assertLessEqual(right, width + 2, f"창 밖으로 잘림: {w.cget('text')[:30]!r}")

    def test_entries_dark(self):
        win = self.open()
        entries = [w for w in _walk(win.win) if isinstance(w, tk.Entry)]
        self.assertEqual(len(entries), 3)
        for e in entries:
            self.assertEqual(e.cget("bg").lower(), T.CARD_BG.lower())
            self.assertEqual(e.cget("insertbackground").lower(), T.TEXT.lower())

    def test_rewrap_on_resize(self):
        win = self.open()
        win.win.geometry("520x700")
        win.win.update()
        for w in _walk(win.win):
            if isinstance(w, (tk.Label, tk.Radiobutton)) and w.winfo_ismapped():
                right = w.winfo_rootx() - win.win.winfo_rootx() + w.winfo_reqwidth()
                self.assertLessEqual(right, win.win.winfo_width() + 2, f"줄바꿈 안 됨: {w.cget('text')[:30]!r}")

    def test_save_still_works(self):
        win = self.open()
        win.v_pick.set("4:18")
        win.v_put.set("4:30")
        win.v_south.set("big_first")
        win.save()
        self.assertIn("저장했습니다", win.status.get())


class CalendarWindowFonts(unittest.TestCase):
    def test_init_uses_theme_families(self):
        src = (ROOT / "live/wow_calendar_ui.py").read_text(encoding="utf-8")
        init = src[src.index('w.title("WoW 달력 → 구글 캘린더")'):src.index("self.result_var = tk.StringVar()")]
        self.assertIn("T.resolve_families(w)", init)
        self.assertNotIn("(FONT, ", init)


if __name__ == "__main__":
    unittest.main()
