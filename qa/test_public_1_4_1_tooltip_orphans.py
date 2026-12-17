"""BLUE 1.4.1 (「보스 스킬 툴팁이 안 없어짐」): 툴팁 창이 주인을 잃고 화면에 남던 것.

- 창을 다 꾸민 뒤에야 등록해서, 꾸미다 예외가 나거나 그 사이 다른 툴팁이 끼어들면
  먼저 만든 창은 닫기 확인에서 빠졌다 → 만들자마자 등록 · 닫을 때 등록 창 전부 닫음.
- 다른 프로그램 창(WoW)이 분석기 위를 덮은 자리는 아이콘 위로 치지 않음.
"""
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

try:
    import nini_wcl_gui as G  # noqa: E402
except Exception:  # pragma: no cover
    G = None

SRC = (ROOT / "nini_wcl_gui.py").read_text(encoding="utf-8")


class FakeWin:
    def __init__(self):
        self.destroyed = False

    def destroy(self):
        self.destroyed = True


class FakeApp:
    def __init__(self):
        self.b3641_timeline_tooltip = None
        self.b3750_tooltip_hide_after_id = None
        self._b3750_tooltip_windows = []

    def after(self, ms, fn):
        return "after#1"

    def after_cancel(self, _id):
        pass


if G is not None:
    for _name in ("_hide_b3641_timeline_tooltip", "_b3750_destroy_stray_tooltips", "_b3750_maybe_hide_tooltip",
                  "_cancel_b3750_tooltip_hide", "_b3750_poll_tooltip", "_b3750_pointer_still_owns_tooltip"):
        setattr(FakeApp, _name, getattr(G.App, _name))


@unittest.skipIf(G is None, "tkinter 없음")
class TooltipOrphans(unittest.TestCase):
    def test_window_registered_before_building(self):
        body = SRC.split("def _show_b3750_skill_tooltip", 1)[1].split("def _bind_b3750_skill_tip", 1)[0]
        new_at = body.index("self._b3750_new_tooltip_window()")
        self.assertLess(new_at, body.index("_b3750_resolve_icon_path"))
        self.assertLess(body.index("self._b3750_keep_tooltip()", new_at), body.index("_b3750_resolve_icon_path"))
        self.assertNotIn("tk.Toplevel(self)", body)
        plain = SRC.split("def _show_b3641_timeline_tooltip", 1)[1].split("def _bind_b3641_timeline_tip", 1)[0]
        self.assertIn("self._b3750_new_tooltip_window()", plain)
        self.assertNotIn("tk.Toplevel(self)", plain)

    def test_hide_closes_orphan_windows_too(self):
        app = FakeApp()
        orphan, current = FakeWin(), FakeWin()
        app._b3750_tooltip_windows = [orphan, current]
        app.b3641_timeline_tooltip = current
        app._hide_b3641_timeline_tooltip()
        self.assertTrue(orphan.destroyed and current.destroyed)
        self.assertEqual(app._b3750_tooltip_windows, [])

    def test_poll_closes_orphans_but_keeps_current(self):
        app = FakeApp()
        orphan, current = FakeWin(), FakeWin()
        app._b3750_tooltip_windows = [orphan, current]
        app.b3641_timeline_tooltip = current
        app.b3750_tooltip_source_canvas = None   # 첫 확인 = 한 번 벗어남 → 아직 안 닫음
        app.b3750_tooltip_source_item = None
        app.b3750_tooltip_misses = 0
        app.state = lambda: "normal"
        app.winfo_pointerxy = lambda: (0, 0)
        app._b3750_maybe_hide_tooltip()
        self.assertTrue(orphan.destroyed)
        self.assertFalse(current.destroyed)

    def test_poll_with_no_current_tooltip_still_clears_orphans(self):
        app = FakeApp()
        orphan = FakeWin()
        app._b3750_tooltip_windows = [orphan]
        app._b3750_maybe_hide_tooltip()
        self.assertTrue(orphan.destroyed)

    def test_other_program_window_over_icon_is_not_hover(self):
        class Canvas:
            def winfo_ismapped(self): return 1
            def winfo_rootx(self): return 0
            def winfo_rooty(self): return 0
            def canvasx(self, v): return v
            def canvasy(self, v): return v
            def bbox(self, _item): return (20, 30, 40, 50)

        app = FakeApp()
        app.state = lambda: "normal"
        app.winfo_pointerxy = lambda: (30, 40)
        app.b3750_tooltip_source_canvas = Canvas()
        app.b3750_tooltip_source_item = 7
        app.winfo_containing = lambda x, y: object()
        self.assertTrue(app._b3750_pointer_still_owns_tooltip())
        app.winfo_containing = lambda x, y: None      # WoW 창이 그 자리를 덮음
        self.assertFalse(app._b3750_pointer_still_owns_tooltip())


if __name__ == "__main__":
    unittest.main()
