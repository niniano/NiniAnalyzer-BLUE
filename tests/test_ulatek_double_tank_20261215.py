"""Ulatek P3 double-tank deaths and late rage: synthetic cause-order regression."""
import unittest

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


class DoubleTankRootTests(unittest.TestCase):
    def test_35_like_tank_death_chain_beats_old_rage(self):
        out = U.build(*case())
        self.assertEqual(out["firstKind"], "tank_death_chain")
        self.assertEqual(out["cause"]["code"], "TANK_DEATH_CHAIN")
        self.assertEqual(out["cause"]["confidence"], "likely")
        self.assertIn("8:02", out["cause"]["label"])
        self.assertIn("8:37", out["cause"]["label"])
        self.assertIn("8:43", out["cause"]["label"])
        self.assertIn("인과 추정", out["cause"]["label"])
        self.assertNotIn("7:34", out["cause"]["label"])

    def test_no_double_tank_deaths_does_not_promote(self):
        self.assertNotEqual(U.build(*case(second=False))["cause"]["code"], "TANK_DEATH_CHAIN")

    def test_confirmed_return_after_first_death_disables_chain(self):
        self.assertNotEqual(U.build(*case(revived=True))["cause"]["code"], "TANK_DEATH_CHAIN")

    def test_no_late_rage_disables_chain(self):
        self.assertNotEqual(U.build(*case(late_rage=False))["cause"]["code"], "TANK_DEATH_CHAIN")


if __name__ == "__main__":
    unittest.main()
