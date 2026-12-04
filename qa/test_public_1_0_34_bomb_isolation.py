"""1.0.34 똬리 암영폭탄 뒤 힐러 이탈은 10초부터 (나가서 터뜨리고 영혼 3개 먹고 들어오기) · 구슬은 5초 그대로 — 가짜 이름."""
import unittest

from live import day_summary_v1 as D

ROSTER = [{"name": "가짜힐러-서버", "specID": 264}] + [{"name": f"가짜{i}-서버", "specID": 71} for i in range(6)]


def scan(kind_sid, away_sec):
    """100초에 디버프 끝 · 힐러는 away_sec 동안 멀리 있다가 본진으로."""
    pos = {f"가짜{i}": [(float(t), 0.0, 0.0) for t in range(90, 140)] for i in range(6)}
    pos["가짜힐러"] = [(float(t), 80.0 if t < 100 + away_sec else 0.0, 0.0) for t in range(90, 140)]
    return {"pos": pos, "debuff": [(95.0, "APPLIED", kind_sid, "가짜힐러"), (100.0, "REMOVED", kind_sid, "가짜힐러")]}


class BombIsolation(unittest.TestCase):
    def iso(self, sid, away):
        return D.healer_metrics(scan(sid, away), ROSTER, None, 140.0)["isolation"]

    def test_bomb_7s_is_normal(self):
        self.assertEqual(self.iso(D.GLOOMBOMB, 7), [])

    def test_bomb_12s_flagged(self):
        got = self.iso(D.GLOOMBOMB, 12)
        self.assertEqual(len(got), 1)
        self.assertEqual(got[0]["after"], "암영폭탄")

    def test_orb_still_5s(self):
        self.assertEqual(len(self.iso(D.PURPLE_ORB, 6)), 1)

    def test_constants(self):
        self.assertEqual((D.ISOLATE_MIN_SEC, D.BOMB_ISOLATE_MIN_SEC), (5.0, 10.0))


if __name__ == "__main__":
    unittest.main()
