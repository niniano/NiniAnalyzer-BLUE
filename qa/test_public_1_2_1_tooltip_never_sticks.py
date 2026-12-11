"""1.2.1: 기믹 시간축 툴팁이 가끔 계속 남던 것 — 확인 때 아직 '위에 있음'이면 그냥 끝내서 <Leave> 가 다시 안 오면 안 닫혔음."""
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

try:
    import nini_wcl_gui as G  # noqa: E402
except Exception as exc:  # pragma: no cover - tkinter 없는 환경
    G = None
    _ERR = exc


class FakeApp:
    """App 의 툴팁 메서드만 빌려 쓰는 가짜 — after 는 줄에 쌓아 두고 손으로 돌림."""
    def __init__(self, owned):
        self.owned = list(owned)          # 확인할 때마다 하나씩: True = 마우스가 아직 위
        self.queue = []
        self.b3641_timeline_tooltip = object()
        self.b3750_tooltip_hide_after_id = None
        self.destroyed = False

    def after(self, ms, fn):
        self.queue.append(fn)
        return f"after#{len(self.queue)}"

    def after_cancel(self, _id):
        self.queue = self.queue[:-1] if self.queue else self.queue

    def _b3750_pointer_still_owns_tooltip(self):
        return self.owned.pop(0) if self.owned else False

    def _hide_b3641_timeline_tooltip(self, _event=None):
        self.destroyed = True
        self.b3641_timeline_tooltip = None

    def run(self, limit=50):
        n = 0
        while self.queue and n < limit:
            fn = self.queue.pop(0)
            fn()
            n += 1
        return n


if G is not None:
    for _name in ("_b3750_maybe_hide_tooltip", "_b3750_poll_tooltip", "_b3750_keep_tooltip",
                  "_cancel_b3750_tooltip_hide", "_schedule_b3750_tooltip_hide"):
        setattr(FakeApp, _name, getattr(G.App, _name))


@unittest.skipIf(G is None, "tkinter 없음")
class TooltipNeverSticks(unittest.TestCase):
    def test_leave_at_icon_edge_still_closes_later(self):
        # <Leave> 직후 확인 때는 아이콘 가장자리(±3px) 안이라 '위에 있음' → 예전엔 여기서 끝나서 계속 남았음
        app = FakeApp(owned=[True, True, False, False])
        app._schedule_b3750_tooltip_hide()
        app.run()
        self.assertTrue(app.destroyed)

    def test_watchdog_closes_without_any_leave(self):
        # 그림을 다시 그려 아이콘이 지워지면 <Leave> 자체가 안 옴 → 띄울 때 켠 확인이 닫아 줌
        app = FakeApp(owned=[True, True, True, False, False])
        app._b3750_keep_tooltip()
        app.run()
        self.assertTrue(app.destroyed)

    def test_one_miss_is_forgiven(self):
        # 아이콘 → 툴팁으로 옮기는 틈(한 번 벗어남)에는 안 닫힘
        app = FakeApp(owned=[False, True])
        app._b3750_keep_tooltip()
        app.run(limit=2)
        self.assertFalse(app.destroyed)

    def test_enter_on_tooltip_does_not_stop_checking(self):
        src = (ROOT / "nini_wcl_gui.py").read_text(encoding="utf-8")
        self.assertIn('widget.bind("<Enter>", self._b3750_keep_tooltip, add="+")', src)
        self.assertEqual(src.count("        self._arm_b3750_tooltip_hover_guard(win)\n        self._b3750_keep_tooltip()"), 2)
        self.assertNotIn('widget.bind("<Enter>", self._cancel_b3750_tooltip_hide', src)


if __name__ == "__main__":
    unittest.main()
