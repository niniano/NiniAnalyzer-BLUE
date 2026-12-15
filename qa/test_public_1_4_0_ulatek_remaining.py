"""BLUE 1.4.0 울라텍: 붕괴 기록 없는 탱 사망 연쇄 · 2차 알 파도 배치 · 물어뜯기 흡수 인원 · 절규 징별 담당 (가짜 이름 · 합성)."""
import unittest

from live import day_summary_v1 as D
from live import ulatek_conclusion_v1 as U


def case(*, revived=False, second=True, late_rage=True):
    h1 = {"index": 1, "startSec": 145.0, "endSec": 165.0,
          "startBossHpPct": 78, "endBossHpPct": 63}
    h2 = {"index": 2, "startSec": 294.0, "endSec": 314.0,
          "startBossHpPct": 55, "endBossHpPct": 42}
    first_fail = {"kind": "unchecked_rage", "sec": 454.34, "label": "막을 수 없는 분노"}
    meta = {"durationSec": 532.9, "result": "Wipe", "difficultyID": 16, "tryNo": 35}
    mech = {"observations": {"heartWindows": [h1, h2],
                              "firstVerifiedFailure": first_fail, "verifiedFailures": [first_fail]},
            "encounter": {"difficultyID": 16, "result": "Wipe"}}
    raid = {"collapse": {"startSec": 517.76, "spells": {"근접 공격": 12}}}
    deaths = [
        {"name": "가짜탱A-서버", "sec": 482.79,
         "lastHit": {"spellName": "부식의 파도", "sourceName": "울라텍"}},
    ]
    if second:
        deaths.append({"name": "가짜탱B-서버", "sec": 517.76,
                       "lastHit": {"spellName": "근접 공격", "sourceName": "울라텍"}})
    for i in range(8):
        deaths.append({"name": f"가짜딜{i}-서버", "sec": 518.8 + i,
                       "lastHit": {"spellName": "근접 공격", "sourceName": "울라텍"}})
    facts = {
        "deaths": deaths,
        "roster": [{"name": "가짜탱A-서버", "specID": 250},
                   {"name": "가짜탱B-서버", "specID": 73}] +
                  [{"name": f"가짜딜{i}-서버", "specID": 261} for i in range(8)],
        "playerReturns": ([{"playerName": "가짜탱A", "sec": 500.0}] if revived else []),
    }
    raw = {"available": True, "rage": [454.34] + ([523.58] if late_rage else [])}
    return meta, mech, raid, facts, raw


def spread_case():
    """실제 로그처럼 1초 간격 쓸림 → raid_review 붕괴 기록 없음."""
    meta, mech, raid, facts, raw = case()
    raid = {"collapse": None}
    return meta, mech, raid, facts, raw


class CascadeTankChain(unittest.TestCase):
    def test_cascade_start(self):
        deaths = [{"name": f"가{i}", "sec": 100.0 + i} for i in range(6)]
        self.assertEqual(U.death_cascade_start(deaths, 20), 100.0)
        self.assertIsNone(U.death_cascade_start(deaths[:4], 20))
        again = deaths[:4] + [{"name": "가0", "sec": 104.5}]          # 다시 죽은 사람은 한 번만
        self.assertIsNone(U.death_cascade_start(again, 20))

    def test_chain_without_collapse_record(self):
        out = U.build(*spread_case())
        self.assertEqual(out["cause"]["code"], "TANK_DEATH_CHAIN")
        self.assertIn("8:02", out["cause"]["label"])
        self.assertIn("공대 붕괴 8:37", out["cause"]["label"])

    def test_with_collapse_record_unchanged(self):
        self.assertEqual(U.build(*case())["cause"]["code"], "TANK_DEATH_CHAIN")


def egg_raw(boss_y: float, hit_t: float, holding: bool = True):
    shell = [{"sec": 110.0, "event": "SPELL_AURA_APPLIED", "target": "가알"}]
    if not holding:
        shell.append({"sec": 112.0, "event": "SPELL_AURA_REMOVED", "target": "가알"})
    return {"available": True, "frontWave": [{"sec": 55.9, "x": 1599.8, "y": -1.2}, {"sec": 112.9, "x": 1553.0, "y": boss_y}],
            "shell": shell, "waveHits": [{"sec": hit_t, "target": "가알"}, {"sec": hit_t, "target": "가맨손"}]}


class SecondEgg(unittest.TestCase):
    def test_side_and_order(self):
        r = U.second_egg_review(egg_raw(45.5, 118.0))
        self.assertEqual((r["side"], r["order"][0], r["hits"][0]), ("9시", "1시·3시", ["가알"]))
        self.assertIn("알 든 채 맞음 ① 가알", r["line"])
        r = U.second_egg_review(egg_raw(-46.0, 126.0))
        self.assertEqual((r["side"], r["order"][1], r["hits"][1]), ("3시", "12시·6시", ["가알"]))

    def test_not_holding_not_counted(self):
        r = U.second_egg_review(egg_raw(45.5, 118.0, holding=False))
        self.assertEqual(r["hits"], [[], [], []])
        self.assertIn("없음 ✅", r["line"])

    def test_no_front_wave(self):
        self.assertIsNone(U.second_egg_review({"frontWave": [{"sec": 55.9, "x": 1.0, "y": -1.2}]}))


class BiteSoak(unittest.TestCase):
    def test_groups(self):
        raw = {"biteSoak": [{"sec": 402.7, "target": t} for t in ("가탱", "가탱", "가딜", "가힐")]
                           + [{"sec": 466.6 + i * 0.1, "target": f"나{i}"} for i in range(5)]}
        b = U.bite_soak_review(raw)
        self.assertEqual([len(x["names"]) for x in b], [3, 5])


class CrySlots(unittest.TestCase):
    def test_fixed_and_loose(self):
        fs = [{"cryGrid": [{"label": "엑스", "by": ["가나", b, "–"]}, {"label": "쫄4", "by": ["가다"]}]}
              for b in ("가라", "가마", "❌놓침", "가라")]
        slots = {(x["mark"], x["nth"]): x for x in D.cry_slots(fs)}
        self.assertTrue(slots[("엑스", 1)]["fixed"])
        self.assertFalse(slots[("엑스", 2)]["fixed"])
        self.assertEqual(slots[("엑스", 2)]["miss"], 1)
        self.assertNotIn(("쫄4", 1), slots)                 # 징 없는 쫄은 뺌
        self.assertNotIn(("엑스", 3), slots)                 # 시전 중 죽은 칸(–)만 있으면 안 셈

    def test_day_lines(self):
        fs = [{"tryNo": i, "kill": False, "lines": {}, "cause": {}, "fang": [], "bigEgg": {}, "lake": {},
               "cryGrid": [{"label": "엑스", "by": ["가나", b]}],
               "secondEgg": {"side": "3시" if i % 2 else "9시", "hits": [1, 0, 0]},
               "biteSoak": [3, 5] if i == 3 else []}
              for i, b in enumerate(("가라", "가마", "❌놓침", "가바"), 1)]
        summary, todo = [], []
        D._ulatek(fs, fs, summary, todo)
        txt = "\n".join(summary + todo)
        self.assertIn("바뀜 ⚠ 엑스 2번째", txt)
        self.assertIn("고정: 엑스 1번째 가나", txt)
        self.assertIn("1페 2차 알 울라텍 3시 2트 · 9시 2트 · 알 든 채 맞음 ①4 ②0 ③0 (4트)", txt)
        self.assertIn("#3 5명", txt)


if __name__ == "__main__":
    unittest.main()
