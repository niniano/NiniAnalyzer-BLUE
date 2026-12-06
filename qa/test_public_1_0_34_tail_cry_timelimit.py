"""1.0.34 울라텍: 꼬리 평타 · 시간 한계 · 2심장 뒤 리셋 · 리셋 앞 절규 — 가짜 이름."""
import unittest
from pathlib import Path

from live import ulatek_conclusion_v1 as U

SRC = Path(U.__file__).read_text(encoding="utf-8")


class TailMelee(unittest.TestCase):
    def test_tail_swing_text(self):
        d = {"name": "가짜하나-서버", "sec": 125.9,
             "lastHit": {"event": "SWING_DAMAGE", "sourceGUID": "Vehicle-0-1-3004-1-259555-0000000001",
                         "sourceName": "선혈 방울꼬리", "spellName": "근접 공격"}}
        self.assertEqual(U._death_spell_txt(d), "꼬리 평타 · 탱이 꼬리에 없음")

    def test_other_melee_unchanged(self):
        d = {"lastHit": {"event": "SWING_DAMAGE", "sourceGUID": "Creature-0-1-3004-1-261915-0000000002",
                         "spellName": "근접 공격"}}
        self.assertEqual(U._death_spell_txt(d), "근접 공격")
        d = {"lastHit": {"event": "SPELL_DAMAGE", "sourceGUID": "Vehicle-0-1-3004-1-257758-0000000003",
                         "spellName": "부식의 파도"}}
        self.assertEqual(U._death_spell_txt(d), "부식의 파도")


class RulesPresent(unittest.TestCase):
    def test_version(self):
        self.assertTrue(U.VERSION.startswith("ULATEK-CONCLUSION-V3."))

    def test_cry_constants(self):
        self.assertEqual((U.CRY_DEATH_SEC, U.CRY_DEATHS_MIN, U.CRY_BEFORE_COLLAPSE_SEC), (6.0, 3, 30.0))

    def test_lake_after_h2_not_heart1(self):
        self.assertIn("_lk_t >= _h2s", SRC)            # 2심장 뒤 리셋은 1심장 미달 탓 안 함

    def test_time_limit_override(self):
        self.assertIn('float(reset_at) >= TIME_LIMIT_SEC - 8.0', SRC)
        self.assertIn('f" · 보스 HP {float(end_hp):.2f}%"', SRC)

    def test_cry_before_reset(self):
        self.assertIn('_cry_root and float(_cry_root["sec"]) < float(reset_at)', SRC)


if __name__ == "__main__":
    unittest.main()
