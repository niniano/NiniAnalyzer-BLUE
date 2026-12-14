"""BLUE 1.4.0 — 울라텍 남쪽 3번 「보호막 알 2개만 깨고 큰 알」(shield_two_then_big) · 공대 계획 창에서 고르기. 이름은 전부 가짜."""
import tempfile
import unittest
from pathlib import Path

from live import raid_plans as RP
from live import raid_plans_ui as UI
from live import ulatek_conclusion_v1 as U
from qa.test_public_1_0_19_raid_plans import brood_raw

TWO = {"id": "m", "name": "마 공대", "south": "shield_two_then_big", "bigEggPick": 260.0, "bigEggPut": 272.0}


def two_raw(n_broken: int, acid: bool):
    r = brood_raw(False, False, acid)
    for i in range(n_broken):
        r["brood"]["eggs"][f"S{i}"]["shieldOff"] = 248.0 + i
        r["brood"]["swarm"].pop(f"W{i}", None)
        r["brood"]["ooze"].pop(f"O{i}", None)
    return r


class SouthTwo(unittest.TestCase):
    def test_option_in_plan_window(self):
        self.assertIn("shield_two_then_big", RP.SOUTH_TACTICS)
        self.assertIn("shield_two_then_big", UI.SOUTH_SHORT)
        with tempfile.TemporaryDirectory() as d:
            path = Path(d) / "raid_plans.json"
            UI.save_values("우리 공대", "4:15", "4:27", "shield_two_then_big", path)
            self.assertEqual(RP.load([path])["plans"][0]["ulatek"]["south"], "shield_two_then_big")

    def test_two_broken_is_ok_even_with_oozes(self):
        sr = U.south_review(two_raw(2, False), 340.0, TWO)
        self.assertEqual((sr["broken"], sr["swarm"], sr["verdict"]), (2, 2, "ok"))
        self.assertIn("✅", sr["line"])

    def test_enraged_ooze_still_shown(self):
        sr = U.south_review(two_raw(2, True), 340.0, TWO)
        self.assertIn("광폭(산성 배출) 1마리 ⚠", sr["line"])

    def test_one_broken_with_swarm_is_bad(self):
        sr = U.south_review(two_raw(1, False), 340.0, TWO)
        self.assertEqual(sr["verdict"], "bad")
        self.assertIn("⚠ 보호막 알 2개 처리 미확인", sr["line"])


if __name__ == "__main__":
    unittest.main()
