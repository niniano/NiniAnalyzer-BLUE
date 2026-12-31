"""BLUE 1.7.0 (GOLD V5.4.64): 우리 최고 킬 시간 갱신 · 헛풀 판정 제외 · 다른 보스 리셋 앞 원인 (가짜 이름 · 합성)."""
import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from live import boss_guides_v1 as B


def meta(enc=3455, dur=100.0, result="wipe", day="12/28/2026"):
    return {"encounterID": enc, "difficultyID": 16, "durationSec": dur, "result": result, "startTimestamp": f"{day} 22:00:00.000"}


def facts(deaths=()):
    return {"roster": [{"name": f"가짜{i}", "specID": 0} for i in range(20)],
            "deaths": [{"sec": t, "name": n, "killingBlow": {"spell": "시험 기술"}} for t, n in deaths]}


def probe(deaths=(), low=None, raid=None):
    mx = {f"가짜{i}": 1000000 for i in range(12)}
    mx.update(low or {})
    return {"available": True, "pullMaxHp": mx, "deaths": list(deaths), "raidHp": raid or {}}


class Kills(unittest.TestCase):
    def test_best_until_that_day(self):
        self.assertEqual(B.our_best(3445, 253.2, 20261221), (253.2, 287.8))
        self.assertEqual(B.our_best(3445, 285.5, 20261229)[0], 224.5)
        self.assertEqual(B.our_best(3445, 400.0, 20261101)[0], 399.0)   # 뒤에 나온 킬은 그 전 판에 안 씀

    def test_wipe_reference_by_date(self):
        old, new = B.our_kill_hp(3455, 60, 20261101), B.our_kill_hp(3455, 60, 20261228)
        self.assertEqual(old, B.our_kill_hp(3455, 60))
        self.assertEqual(new, 70.6)

    def test_new_record_text(self):
        t = B.build(meta(3445, 224.5, "kill"), facts(), [])["lines"]["딜·힐"]
        self.assertIn("우리 최고 3:44", t)
        self.assertIn("신기록 · 이전 4:13", t)

    def test_stored_kills(self):
        root = Path(tempfile.mkdtemp())
        for i, (day, dur, dif) in enumerate((("12/21/2026", 200.0, 16), ("12/22/2026", 150.0, 15), ("12/30/2026", 100.0, 16))):
            d = root / day.replace("/", "-") / "3455_보스" / f"try_{i:03d}_KILL_1"
            d.mkdir(parents=True)
            m = meta(3455, dur, "kill", day)
            m["difficultyID"] = dif
            (d / "meta.json").write_text(json.dumps(m), encoding="utf-8")
        me = root / "12-28-2026" / "3455_보스" / "try_009_KILL_1"
        self.assertEqual(B.stored_kills(me, 3455, "12/28/2026 22:00:00.000"), [200.0])   # 영웅 · 뒤 날짜 제외


class FalsePull(unittest.TestCase):
    def test_excluded(self):
        r = B.build(meta(dur=8.0), facts(), [(0.0, 100.0), (7.0, 99.99)])
        self.assertTrue(r["excluded"])
        self.assertEqual(r["cause"]["group"], "판정 제외")
        self.assertIn("헛풀", r["lines"]["어디까지"])

    def test_real_wipes_stay(self):
        self.assertFalse(B.build(meta(dur=18.0), facts(), [(0.0, 100.0), (17.0, 90.0)]).get("excluded"))
        many = facts([(10.0 + i * 0.1, f"가짜{i}") for i in range(12)])
        self.assertFalse(B.build(meta(dur=15.0), many, [(0.0, 100.0), (14.0, 99.9)]).get("excluded"))


class Reset(unittest.TestCase):
    def go(self, p):
        return B.build(meta(), facts([(48.0, "가짜약함")]), [(0.0, 100.0), (99.0, 60.0)], probe=p)

    def test_low_hp(self):
        r = self.go(probe([(48.0, "가짜약함", "시험 기술")], {"가짜약함": 350000}))
        self.assertEqual(r["cause"]["group"], "풀 시작 생명력 낮음")
        self.assertIn("35%", r["lines"]["전멸 원인"])

    def test_repeat_deaths(self):
        r = self.go(probe([(48.0, "가짜1", "시험 기술"), (62.0, "가짜1", "시험 기술")]))
        self.assertEqual(r["cause"]["group"], "리셋 전 사망")

    def test_raid_hp_is_reference_only(self):
        r = self.go(probe(raid={95: 20.0}))
        self.assertEqual(r["cause"]["group"], "리셋")
        self.assertTrue(any(x.startswith("리셋전") and "공대 피 최저 20%" in x for x in r["extraLines"]))


if __name__ == "__main__":
    unittest.main()
