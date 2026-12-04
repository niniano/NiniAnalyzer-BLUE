"""1.0.33 사이페 똬리 조원 빠짐 · 액화 광택제도 물약 — 가짜 이름."""
import unittest

from live import ulatek_conclusion_v1 as U
from live import raid_facts as RF

A = ["가짜하나", "가짜둘", "가짜셋", "가짜넷", "가짜다섯", "가짜여섯", "가짜일곱"]
B = ["나하나", "나둘", "나셋", "나넷", "나다섯", "나여섯", "나일곱"]
C = ["다하나", "다둘", "다셋", "다넷", "다다섯"]
SLAMS = [336.3, 338.8, 342.4, 344.4, 348.5, 350.9, 353.0, 354.6]


def raw_for(groups):
    soak = []
    for t, names in zip(SLAMS, groups):
        soak += [{"sec": t + 0.1, "target": n, "event": "SPELL_AURA_APPLIED"} for n in names]
    return {"coilCasts": list(SLAMS), "coilSoak": soak}


class CoilShort(unittest.TestCase):
    def test_missing_members_found(self):
        g = [A[:3], B, C, A, B, C, A, B]          # 1타에 1조 4명 안 들어감
        sc = U.soul_coil_review(raw_for(g), True, 614.0)
        self.assertEqual(sc["short"][0]["no"], 1)
        self.assertEqual(sorted(sc["short"][0]["missing"]), sorted(A[3:]))
        self.assertFalse(sc["ok"])
        self.assertIn("1타 조원 4명 빠짐", sc["line"])

    def test_rotation_off_by_one_no_false_alarm(self):
        g = [A, B, C, A, B, A, C, B]              # 6타를 1조가 맞아도 경고 없음
        sc = U.soul_coil_review(raw_for(g), True, 563.0)
        self.assertEqual(sc["short"], [])

    def test_dead_members_not_counted(self):
        g = [A, B, C, A, B, C, A[:3], B]
        r = raw_for(g)
        r["deathSecs"] = {n: 345.0 for n in A[3:]}   # 이미 죽은 조원은 빠진 게 아님
        self.assertEqual(U.soul_coil_review(r, True, 600.0)["short"], [])

    def test_version(self):
        self.assertTrue(U.VERSION.startswith("ULATEK-CONCLUSION-V"))


class LiquidPolishPotion(unittest.TestCase):
    def test_ids(self):
        self.assertIn(1295132, U.POTION_IDS)
        self.assertEqual(RF.FALLBACK_SELECTOR_SPELLS[1295132]["kind"], "potion")   # 풀 전 선물약도 물약으로


if __name__ == "__main__":
    unittest.main()
