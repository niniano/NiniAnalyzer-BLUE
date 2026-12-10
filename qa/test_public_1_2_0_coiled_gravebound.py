"""1.2.0 똬리 무덤구속을 판 전체(3페 포함)에서 판정 + 무덤구속 폭발 사망 메모 (가짜 이름 · 합성 이벤트)."""
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from live.boss_mechanics import engine  # noqa: E402
from live import death_review  # noqa: E402

A, B, C = "Player-1-AAAA0001", "Player-1-AAAA0002", "Player-1-AAAA0003"
NAMES = {A: "가짜도적-서버", B: "가짜전사-서버", C: "가짜사제-서버"}


def ev(sec, event, spell, guid):
    return {"sec": sec, "event": event, "spellID": spell, "destGUID": guid, "destName": NAMES[guid], "targetName": NAMES[guid]}


def rows_p3():
    r = []
    # 7:26 무덤구속 3명 (3중첩 · 13초 판)
    for g in (A, B, C):
        r.append(ev(446.0, "SPELL_AURA_APPLIED", 1286837, g))
    # C: 파편 3개 다 밟음 (피해 + 중첩 감소 2번 + 풀림)
    for t in (447.4, 448.0):
        r.append(ev(t, "SPELL_DAMAGE", 1308330, C)); r.append(ev(t, "SPELL_AURA_REMOVED_DOSE", 1286837, C))
    r.append(ev(448.6, "SPELL_DAMAGE", 1308330, C)); r.append(ev(448.6, "SPELL_AURA_REMOVED", 1286837, C))
    # B: 1개만 밟음 · A: 하나도 못 밟음 → 13초에 풀리고 폭발 · 사망
    r.append(ev(447.9, "SPELL_DAMAGE", 1308330, B)); r.append(ev(447.9, "SPELL_AURA_REMOVED_DOSE", 1286837, B))
    # A · B 는 그 사이 냉혹한 단두대 소킹
    r.append(ev(456.2, "SPELL_AURA_APPLIED", 1307652, A)); r.append(ev(456.2, "SPELL_AURA_APPLIED", 1307652, B))
    for g in (A, B):
        r.append(ev(458.98, "SPELL_AURA_REMOVED", 1286837, g))
        r.append(ev(459.01, "SPELL_DAMAGE", 1297906, g))
        r.append(ev(459.04, "UNIT_DIED", 0, g))
    r.append({"sec": 470.0, "event": "SPELL_CAST_SUCCESS", "spellID": 1, "destGUID": None})
    return sorted(r, key=lambda x: x["sec"])


class GraveboundFightTest(unittest.TestCase):
    def test_phase3_expired_with_fragments_and_soak(self):
        rows = rows_p3()
        engine._fast_begin(rows)
        try:
            got = {e["player"]: e for e in engine._coiled_gravebound_fight(rows)}
        finally:
            engine._fast_end()
        self.assertEqual(got[NAMES[C]]["outcome"], "complete")
        self.assertEqual(got[NAMES[C]]["fragmentsCollected"], 3)
        self.assertEqual(got[NAMES[A]]["outcome"], "expired")
        self.assertEqual(got[NAMES[A]]["fragmentsCollected"], 0)
        self.assertTrue(got[NAMES[A]]["killedByExpire"])
        self.assertAlmostEqual(got[NAMES[A]]["guillotineSoakSec"], 456.2, places=1)
        self.assertEqual(got[NAMES[B]]["fragmentsCollected"], 1)

    def test_check_line(self):
        rows = rows_p3()
        check = engine._coiled_gravebound_fight_check(engine._coiled_gravebound_fight(rows))
        self.assertEqual(check["key"], "gravebind")
        self.assertEqual(check["status"], "failed")
        self.assertEqual(check["evidenceLevel"], engine.EVIDENCE_VERIFIED)
        self.assertIn("가짜도적-서버 파편 0/3 → 7:39.0 폭발 사망", check["summary"])
        self.assertIn("단두대 소킹과 겹침", check["summary"])
        self.assertIn("완료 1 · 시간 초과 2", check["summary"])

    def test_no_gravebound_keeps_placeholder(self):
        self.assertIsNone(engine._coiled_gravebound_fight_check(engine._coiled_gravebound_fight([])))

    def test_death_review_note(self):
        review = {"finalHit": {"spellID": 1297906, "spellName": "무덤구속"}}
        death_review._add_mechanic_death_note(review)
        self.assertEqual(review["mechanicDeathNote"]["title"], "무덤구속 시간 초과 폭발")
        other = {"finalHit": {"spellID": 12345}}
        death_review._add_mechanic_death_note(other)
        self.assertNotIn("mechanicDeathNote", other)


if __name__ == "__main__":
    unittest.main()
