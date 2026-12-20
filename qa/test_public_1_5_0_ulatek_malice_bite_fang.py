"""BLUE 1.5.0: 감시관 악의 못 끊음 · 물어뜯기 흡수 초과 → 리셋 · 송곳니 줄 첫 틱 뒤 공대 피 (가짜 이름 · 합성 raw)."""
import gzip
import tempfile
import unittest
from pathlib import Path

from live import ulatek_conclusion_v1 as U

W1, W2 = "Creature-0-1-1-1-264045-AAAA", "Creature-0-1-1-1-264045-BBBB"


def malice_raw(second_kicked: bool):
    ev = [{"sec": 183.5, "event": "SPELL_CAST_START", "src": W1},
          {"sec": 184.2, "event": "SPELL_INTERRUPT", "src": W1, "by": "가차단"},
          {"sec": 186.3, "event": "SPELL_CAST_START", "src": W2}]
    if second_kicked:
        ev.append({"sec": 186.8, "event": "SPELL_INTERRUPT", "src": W2, "by": "나차단"})
    else:
        ev += [{"sec": 187.9, "event": "SPELL_CAST_SUCCESS", "src": W2},
               {"sec": 190.4, "event": "SPELL_AURA_REMOVED", "src": W2},
               {"sec": 190.4, "event": "SPELL_INTERRUPT", "src": W2, "by": "다끊음"}]
    return {"available": True, "malice": ev}


def deaths_by_malice(n, t0=189.0):
    return [{"name": f"가{i}", "sec": t0 + 0.2 * i, "lastHit": {"spellName": "악의", "spellID": U.MALICE}} for i in range(n)]


class Malice(unittest.TestCase):
    def test_review_kicked_and_channel(self):
        rows = U.malice_review(malice_raw(False), deaths_by_malice(6))
        self.assertEqual([r["kicked"] for r in rows], [True, False])
        self.assertEqual(rows[0]["by"], "가차단")
        self.assertEqual(rows[1]["chan"], (187.9, 190.4))
        self.assertEqual(rows[1]["stopBy"], "다끊음")
        self.assertEqual(len(rows[1]["dead"]), 6)
        line = U.malice_line(rows)
        self.assertIn("3:03 차단 ✅ 가차단", line)
        self.assertIn("3:06 못 끊음 ❌ → 채널 3:07~3:10 (다끊음 끊음) · 악의로 6명 사망", line)

    def test_all_kicked(self):
        rows = U.malice_review(malice_raw(True), [])
        self.assertTrue(all(r["kicked"] for r in rows))
        self.assertNotIn("❌", U.malice_line(rows))

    def test_deaths_outside_channel_not_counted(self):
        rows = U.malice_review(malice_raw(False), deaths_by_malice(3, t0=200.0))
        self.assertEqual(rows[1]["dead"], [])


class FangHp(unittest.TestCase):
    def fang_raw(self, hp):
        fang = []
        for i in range(6):
            fang.append({"sec": 197.0, "event": "SPELL_AURA_APPLIED", "target": f"가{i}"})
            fang.append({"sec": 214.0 + 0.2 * i, "event": "SPELL_AURA_REMOVED", "target": f"가{i}"})
        return {"available": True, "fang": fang, "veinFresh": [214.0],
                "veinTick": [(214.0, 216685)] * 15, "veinHp": [(214.0, hp + i) for i in range(15)]}

    def test_hp_after_first_tick(self):
        r = U.fang_review(self.fang_raw(30.0))[0]
        self.assertEqual(r["hpMed"], 37.0)
        self.assertIn("첫 틱 뒤 공대 피 중앙 37% ⚠ 낮음", r["line"])
        r = U.fang_review(self.fang_raw(72.0))[0]
        self.assertIn("중앙 79%", r["line"])
        self.assertNotIn("⚠", r["line"])

    def test_no_hp_data(self):
        raw = self.fang_raw(50.0)
        raw["veinHp"] = []
        r = U.fang_review(raw)[0]
        self.assertIsNone(r["hpMed"])
        self.assertNotIn("공대 피", r["line"])


START = "12/20/2026 14:02:12.0000"


def _line(sec, payload):
    m, s = divmod(12.0 + sec, 60)
    return f"12/20/2026 14:{2 + int(m):02d}:{s:06.3f}0  {payload}\n"


class ScanRaw(unittest.TestCase):
    def test_scan_malice_and_vein_hp(self):
        P = "Player-1-0000000A"
        rows = [
            _line(183.5, f'SPELL_CAST_START,{W1},"파멸비늘 감시관",0xa48,0x0,0000000000000000,nil,0x80000000,0x80000000,{U.MALICE},"악의",0x8'),
            _line(184.2, f'SPELL_INTERRUPT,{P},"가차단-서버",0x514,0x0,{W1},"파멸비늘 감시관",0xa48,0x0,47528,"정신 얼리기",0x10,{U.MALICE},"악의",8'),
            _line(214.0, f'SPELL_DAMAGE,0000000000000000,nil,0x0,0x0,{P},"가차단-서버",0x514,0x0,{U.VEIN_TICK},"역병의 핏줄",0x8,{P},0000000000000000,300000,1000000,0,0,0,0,0,0,0,0,0.0,0.0,0,0.0,80,216685,216685,-1,8,0,0,0,nil,nil,nil'),
        ]
        with tempfile.TemporaryDirectory() as td:
            p = Path(td) / "raw.log.gz"
            with gzip.open(p, "wt", encoding="utf-8") as fh:
                fh.writelines(rows)
            raw = U.scan_raw(p, START)
        self.assertEqual([e["event"] for e in raw["malice"]], ["SPELL_CAST_START", "SPELL_INTERRUPT"])
        self.assertEqual(raw["malice"][1]["by"], "가차단")
        self.assertEqual(raw["veinHp"], [(214.0, 30.0)])


class BiteOversoakNext(unittest.TestCase):
    def test_next_text(self):
        self.assertIn("탱 포함 3명", U.NEXT["bite_oversoak"])
        self.assertIn("1.5초", U.NEXT["malice"])


if __name__ == "__main__":
    unittest.main()
