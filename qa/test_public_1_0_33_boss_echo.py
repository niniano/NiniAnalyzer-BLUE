"""1.0.33 숨은 옛 보스 목록(boss_tree)의 선택 메아리가 보던 보스 화면을 다른 보스로 끌고 가지 않는다 · 가짜 이름."""
import unittest

import nini_wcl_gui as G


class _Tree:
    def selection(self):
        return ("0",)


class Fake:
    def __init__(self, nav_enc):
        self.boss_tree = _Tree()
        self.boss_data = [{"boss": "가짜보스", "encounterID": 3429, "difficulty": 16}]
        self.nav_state = {"encounterID": nav_enc}
        self.moved = False

    def _boss_context_key(self, b):
        return (b["encounterID"], 16, "d", "p", 261)

    def _nav_context_key(self):
        return (self.nav_state["encounterID"], 16, "d", "p", 261)

    def _set_nav_context(self, *a, **k):
        self.moved = True
        raise StopIteration     # 여기까지 오면 화면을 옮기려던 것

    def __getattr__(self, name):          # 그 밖의 화면 갱신은 없는 셈
        raise StopIteration


class BossEcho(unittest.TestCase):
    def test_echo_for_other_boss_is_ignored(self):
        f = Fake(nav_enc=3470)
        G.App.on_boss_select(f, _event=object())
        self.assertFalse(f.moved)

    def test_echo_for_same_boss_still_handled(self):
        f = Fake(nav_enc=3429)
        with self.assertRaises(StopIteration):
            G.App.on_boss_select(f, _event=object())
        self.assertTrue(f.moved)

    def test_direct_call_unchanged(self):
        f = Fake(nav_enc=3470)
        with self.assertRaises(StopIteration):
            G.App.on_boss_select(f)          # 프로그램이 직접 부른 건 예전 그대로
        self.assertTrue(f.moved)


if __name__ == "__main__":
    unittest.main()
