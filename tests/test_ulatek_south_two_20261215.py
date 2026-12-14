"""Synthetic verification: valid two-shield strategy is separate from spawned ooze control."""
import json
import unittest
from pathlib import Path

from live import raid_plans as RP
from live import ulatek_conclusion_v1 as U


def raw_fixture(*, broken=2, enraged=False):
    eggs = {
        f"S{i}": {"first": 245.0 + i * 0.1,
                  "shieldOff": 248.0 + i * 0.2 if i < broken else None,
                  "x": 1476.0, "y": -68.0 if i < 2 else 66.0}
        for i in range(4)
    }
    leftover = list(range(broken, 4))
    brood = {
        "eggs": eggs,
        "swarm": {f"W{i}": {"first": 256.0 + i * .2, "owner": f"S{i}", "x": 1478.0, "y": 0.0}
                  for i in leftover},
        "ooze": {f"O{i}": {"first": 264.0 + i * .2, "died": 291.0 + i} for i in leftover},
    }
    acid = ([{"sec": 296.0, "kind": "start", "src": f"O{leftover[-1]}", "rawling": True}]
            if enraged and leftover else [])
    return {
        "available": True, "bigEggHatch": [174.0], "brood": brood, "shell": [],
        "acid": acid
    }


PLAN = {"id": "synthetic", "name": "가상 공대", "south": "shield_two_then_big",
        "bigEggPick": 260, "bigEggPut": 272}


class SouthTwoThenBig(unittest.TestCase):
    def test_profile_display_and_supported_option(self):
        self.assertEqual(RP.SOUTHTACTICS if hasattr(RP, "SOUTHTACTICS") else RP.SOUTH_TACTICS["shield_two_then_big"],
                         "보호막 알 2개 처리 → 큰 알")
        self.assertIn("남쪽 보호막 알 2개 처리 → 큰 알", RP.plan_line(PLAN))

    def test_two_broken_two_oozes_matches_plan(self):
        x = U.south_review(raw_fixture(), 340.0, PLAN)
        self.assertEqual((x["eggs"], x["broken"], x["swarm"], x["ooze"]), (4, 2, 2, 2))
        self.assertEqual((x["actual"], x["verdict"]), ("shield_two_then_big", "ok"))
        self.assertIn("2개 이상 처리 확인", x["line"])
        self.assertIn("큰 알 선후는 추가 검수", x["line"])
        self.assertNotIn("보호막 알이 남은 채 큰 알을 집음", x["line"])

    def test_ooze_enrage_is_hazard_not_tactic_violation(self):
        x = U.south_review(raw_fixture(enraged=True), 340.0, PLAN)
        self.assertEqual(x["verdict"], "ok")
        self.assertEqual(x["oozeEnraged"], 1)
        self.assertIn("광폭(산성 배출) 1마리 ⚠", x["line"])

    def test_only_one_shield_broken_fails_when_all_four_observed(self):
        x = U.south_review(raw_fixture(broken=1), 340.0, PLAN)
        self.assertEqual(x["verdict"], "bad")
        self.assertIn("보호막 알 2개 처리 미확인", x["line"])

    def test_unobserved_eggs_must_not_be_penalized(self):
        raw = raw_fixture(broken=1)
        raw["brood"]["eggs"] = {k: v for k, v in raw["brood"]["eggs"].items() if k in ("S0", "S1")}
        x = U.south_review(raw, 340, PLAN)
        self.assertIsNone(x["verdict"])

    def test_old_tactics_unchanged(self):
        x = U.south_review(raw_fixture(broken=2), 340, {**PLAN, "south": "shield_first"})
        self.assertEqual(x["verdict"], "bad")
        x = U.south_review(raw_fixture(broken=0), 340, {**PLAN, "south": "big_first"})
        self.assertEqual(x["actual"], "big_first")

    def test_gold_monday_plan_when_bundled(self):
        p = Path(__file__).resolve().parents[1] / "live" / "raid_plans.json"
        if not p.exists():
            self.skipTest("public BLUE intentionally has no personal plans")
        data = json.loads(p.read_text(encoding="utf-8"))
        monday = [x for x in data["plans"] if x.get("id") == "mon_new"]
        self.assertEqual(len(monday), 1)
        self.assertEqual(monday[0]["ulatek"]["south"], "shield_two_then_big")
        self.assertEqual(monday[0]["ulatek"]["bigEggPick"], "4:20")


if __name__ == "__main__":
    unittest.main()
