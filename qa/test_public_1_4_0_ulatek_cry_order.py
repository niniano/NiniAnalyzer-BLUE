"""1.4.0 울라텍 2심장 고통스러운 절규: 쫄(징)별 카드 · 라운드 순서 · 로그 주인 (가짜 이름 · 합성 이벤트)."""
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from live import ulatek_conclusion_v1 as U  # noqa: E402


def ev(sec, kind, add, by=None, mark=None):
    e = {"sec": sec, "kind": kind, "add": add, "mark": mark}
    if by:
        e["by"] = by
    return e


RAW = {"available": True, "cry": [
    ev(275.6, "start", "A1", mark="별"), ev(276.5, "kick", "A1", by="가짜전사", mark="별"),
    ev(277.2, "start", "A2"), ev(277.2, "start", "A3", mark="세모"),
    ev(277.8, "kick", "A2", by="가짜악사"), ev(277.9, "kick", "A3", by="가짜도적", mark="세모"),
    ev(278.4, "start", "A4"), ev(278.9, "kick", "A4", by="가짜사제"),
    ev(291.4, "start", "A1"), ev(292.2, "kick", "A1", by="가짜사제"),
    ev(292.6, "start", "A2"), ev(294.6, "done", "A2"),
]}


class UlatekCryOrder(unittest.TestCase):
    def setUp(self):
        self.cr = U.cry_review(RAW, {})

    def test_rounds_and_order(self):
        self.assertEqual(len(self.cr["roundStarts"]), 2)
        self.assertEqual(self.cr["orderLine"],
                         "1라운드 4:35 가짜전사 → 가짜악사 → 가짜도적 → 가짜사제 · 2라운드 4:51 가짜사제 → ❌놓침")
        self.assertEqual([x["order"] for x in self.cr["ordered"]], [1, 2, 3, 4, 5, 6])

    def test_my_line(self):
        self.assertEqual(U.my_cry_line(self.cr, "가짜도적"), "1라운드 3번째 (전체 3번째 · 4:37 · 세모 · 그 쫄 1짤)")
        self.assertEqual(U.my_cry_line(self.cr, "가짜사제"),
                         "1라운드 4번째 (전체 4번째 · 4:38 · 그 쫄 1짤) · 2라운드 1번째 (전체 5번째 · 4:52 · 그 쫄 2짤)")
        self.assertEqual(U.my_cry_line(self.cr, "가짜사냥꾼"), "없음 (절규 6번 중)")
        self.assertIsNone(U.my_cry_line(self.cr, ""))

    def test_grid_per_add(self):
        lines = U.cry_grid_lines(self.cr, "가짜도적")
        self.assertEqual(lines, [
            "별    1 가짜전사 · 2 가짜사제",
            "쫄2   1 가짜악사 · 2 ❌놓침",
            "세모   1 가짜도적 (나)",
            "쫄4   1 가짜사제",
        ])

    def test_add_dying_mid_cast_is_dash(self):
        raw = {"available": True, "cry": [ev(10, "start", "B1", mark="엑스"), ev(11, "kick", "B1", by="가짜전사", mark="엑스"),
                                          ev(26, "start", "B1", mark="엑스"), ev(42, "start", "B1", mark="엑스"),
                                          ev(43, "kick", "B1", by="가짜악사", mark="엑스")]}
        self.assertEqual(U.cry_grid_lines(U.cry_review(raw, {})), ["엑스   1 가짜전사 · 2 – · 3 가짜악사"])

    def test_card_lines_tags(self):
        card = U.cry_card_lines(self.cr, "가짜도적")
        self.assertEqual([c["head"] for c in card], ["별", "쫄2", "세모", "쫄4"])
        self.assertEqual(card[1]["parts"], [("1 가짜악사", None), ("2 ❌놓침", "bad")])
        self.assertEqual(card[1]["count"], "놓침 1")
        self.assertEqual(card[2]["parts"], [("1 가짜도적", "owner")])
        self.assertEqual(card[0]["count"], "2/2 ✓")

    def test_log_owner_from_meta_not_raid_facts(self):
        """화면은 raid_facts.json(주인 없음)을 facts 로 넘기므로 meta.factsPlayer 에서 주인을 찾아야 함."""
        self.assertEqual(U.log_owner({"factsPlayer": "가짜도적-서버"}, {"roster": []}), "가짜도적")
        self.assertEqual(U.log_owner({"playerIdentityCounts": {"가짜도적": 12}, "playerIdentityAmbiguous": False}, {}), "가짜도적")
        self.assertEqual(U.log_owner({"playerIdentityCounts": {"가짜도적": 3, "가짜악사": 2}}, {}), "")
        self.assertEqual(U.log_owner({"playerIdentityCounts": {"가짜도적": 3}, "playerIdentityAmbiguous": True}, {}), "")
        self.assertEqual(U.log_owner({}, {}), "")

    def test_existing_summary_unchanged(self):
        self.assertTrue(self.cr["line"].startswith("차단 5 · 놓침 1"))
        self.assertEqual(self.cr["missNth"], {"2짤": 1})


if __name__ == "__main__":
    unittest.main()
