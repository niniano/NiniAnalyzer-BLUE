"""1.2.0 울라텍 뱀의 물어뜯기 통과/미도달 · 물어뜯기 뒤 부식의 파도 · 블러드 관측 문구 (가짜 이름 · 합성 이벤트)."""
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from live.boss_mechanics import engine  # noqa: E402

P = {i: (f"Player-1-BBBB000{i}", f"가짜{i}-서버") for i in range(1, 7)}


def ev(sec, event, spell, i, **kw):
    guid, name = P[i]
    row = {"sec": sec, "event": event, "spellID": spell, "destGUID": guid, "destName": name, "targetType": "Player"}
    row.update(kw)
    return row


def bite_rows():
    r = [ev(400.0, "SPELL_AURA_APPLIED", 1288879, 1), ev(400.0, "SPELL_AURA_APPLIED", 1288879, 2),
         ev(414.0, "SPELL_AURA_REMOVED", 1288879, 1), ev(414.0, "SPELL_AURA_REMOVED", 1288879, 2),
         ev(420.0, "SPELL_MISSED", 1292403, 1),                       # 대상 1: 그망으로 막음
         ev(424.0, "SPELL_DAMAGE", 1292403, 2, amount=441000.0),      # 대상 2: 맞음
         ev(400.0, "SPELL_AURA_APPLIED", 1313529, 3),                 # 소킹: 가짜3 · 가짜6
         ev(401.0, "SPELL_PERIODIC_DAMAGE", 1293146, 3, amount=90000.0),
         ev(401.0, "SPELL_PERIODIC_DAMAGE", 1293146, 6, amount=90000.0),
         ev(425.0, "SPELL_DAMAGE", 1292403, 3, amount=443906.0),      # 소킹한 가짜3도 맞음 · 다른 사람 가짜4
         ev(426.0, "SPELL_PERIODIC_DAMAGE", 1292403, 3, amount=50000.0),
         ev(431.0, "SPELL_DAMAGE", 1292403, 4, amount=443906.0),
         ev(450.0, "SPELL_DAMAGE", 1292403, 5, amount=443906.0)]      # 20초 넘음 → 안 셈
    return r


class BiteWaves(unittest.TestCase):
    def test_bites_and_waves(self):
        bites = engine._ulatek_serpent_bites(bite_rows())
        self.assertEqual(len(bites), 1)
        self.assertEqual(len(bites[0]["targets"]), 2)
        w = bites[0]["waves"]
        self.assertEqual([h["blocked"] for h in w["bitten"]], [True, False])
        self.assertEqual([x["name"] for x in bites[0]["soakers"]], ["가짜3-서버", "가짜6-서버"])
        self.assertEqual([h["name"] for h in w["soakers"]], ["가짜3-서버"])
        self.assertEqual([h["name"] for h in w["others"]], ["가짜4-서버"])
        check = engine._ulatek_bite_wave_check(bites)
        self.assertEqual(check["status"], "warning")
        self.assertIn("물어뜯기 가짜1·가짜2 · 소킹 2명 가짜3·가짜6", check["summary"])
        self.assertIn("파도 맞음 3명: 가짜2(대상) 44.1만, 가짜3(소킹) 44.4만, 가짜4 44.4만", check["summary"])
        self.assertIn("막음: 가짜1(대상)", check["summary"])
        self.assertNotIn("가짜5", check["summary"])

    def test_clean_bite_is_success(self):
        rows = [x for x in bite_rows() if x["spellID"] != 1292403] + [ev(420.0, "SPELL_MISSED", 1292403, 1)]
        check = engine._ulatek_bite_wave_check(engine._ulatek_serpent_bites(rows))
        self.assertEqual(check["status"], "success")
        self.assertIn("파도 맞은 사람 없음 · 막음: 가짜1(대상)", check["summary"])

    def test_no_bite(self):
        self.assertEqual(engine._ulatek_serpent_bites([]), [])
        self.assertIsNone(engine._ulatek_bite_wave_check([]))


class Bloodlust(unittest.TestCase):
    def test_more_lust_ids(self):
        for sid in (2825, 32182, 80353, 390386, 264667, 466904, 381301, 444257):
            self.assertIn(sid, engine._BLOODLUST_FAMILY_IDS)

    def test_unobserved_text_on_raw(self):
        review = {"bossKey": "ulatek", "checks": [], "timeline": []}
        out = engine._append_bloodlust_observation(review, [{"sec": 1.0, "event": "SPELL_CAST_SUCCESS", "spellID": 1}], source_kind="raw")
        check = [c for c in out["checks"] if c["key"] == "bloodlust_timing"][0]
        self.assertEqual(check["status"], "unknown")
        self.assertIn("이 판에서 블러드 안 씀", check["summary"])

    def test_heart_gap(self):
        review = {"bossKey": "ulatek", "checks": [], "timeline": [],
                  "observations": {"heartWindows": [{"index": 1, "startSec": 145.4}, {"index": 2, "startSec": 294.5}]}}
        rows = [{"sec": 284.8, "event": "SPELL_CAST_SUCCESS", "spellID": 80353, "spellName": "시간 왜곡", "sourceName": "가짜1-서버"}]
        out = engine._append_bloodlust_observation(review, rows, source_kind="raw")
        check = [c for c in out["checks"] if c["key"] == "bloodlust_timing"][0]
        self.assertIn("2심장 시작 4:54.5보다 9.7초 앞", check["summary"])


if __name__ == "__main__":
    unittest.main()
