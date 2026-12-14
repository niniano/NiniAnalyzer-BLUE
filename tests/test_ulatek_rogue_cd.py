"""Synthetic Ula'tek mythic cooldown reference tests (no real player log)."""
import unittest

from live.ulatek_rogue_cd import evaluate_ulatek_p3_h3
from live.boss_mechanics.engine import _append_ulatek_shadow_blades_reference


H2_START = 294.44
H3_START = 583.61
CASTS = [6.0, 147.70, 294.97, 385.64, 476.33, 577.63]
HEARTS = [
    {"index": 1, "startSec": 145.40, "endSec": 165.40},
    {"index": 2, "startSec": H2_START, "endSec": 314.44},
    {"index": 3, "startSec": H3_START, "endSec": 590.4},
]


def assess(*, duration=590.4, hearts=HEARTS, casts=CASTS, death=None, difficulty=16, encounter=3492, spec=261):
    return evaluate_ulatek_p3_h3(
        encounter_id=encounter, difficulty=difficulty, spec_id=spec, duration=duration,
        shadow_blades_casts=casts, heart_windows=hearts, death=death)


class UlatekCooldownReferenceTests(unittest.TestCase):
    def test_hare_like_kill_shows_p3_alignment_and_h3_review(self):
        rows = {x["key"]: x for x in assess()}
        self.assertEqual(rows["p3_sb_1"]["status"], "ok")
        self.assertEqual(rows["p3_sb_2"]["status"], "ok")
        self.assertEqual(rows["h3_sb"]["status"], "cand")
        self.assertAlmostEqual(rows["h3_sb"]["referenceSec"] - rows["h3_sb"]["sec"], 5.98, places=2)
        self.assertIn("효과/피해 손실은 미확정", rows["h3_sb"]["text"])
        self.assertTrue(all(x["observationOnly"] for x in rows.values()))

    def test_kill_before_third_heart_is_not_a_missed_cast(self):
        rows = {x["key"]: x for x in assess(
            duration=563.9, hearts=HEARTS[:2], casts=CASTS[:-1])}
        self.assertEqual(rows["h3_sb"]["status"], "na")
        self.assertIn("미관측", rows["h3_sb"]["text"])

    def test_missing_second_heart_disables_p3_reference(self):
        rows = {x["key"]: x for x in assess(hearts=HEARTS[:1] + HEARTS[2:])}
        self.assertEqual(rows["p3_sb_1"]["status"], "na")
        self.assertEqual(rows["p3_sb_2"]["status"], "na")

    def test_short_fight_or_death_is_not_a_failure(self):
        rows = {x["key"]: x for x in assess(duration=360, hearts=HEARTS[:2], casts=CASTS[:3])}
        self.assertEqual(rows["p3_sb_1"]["status"], "na")
        self.assertEqual(rows["p3_sb_2"]["status"], "na")
        rows = {x["key"]: x for x in assess(death=340)}
        self.assertEqual(rows["p3_sb_1"]["status"], "na")
        self.assertEqual(rows["h3_sb"]["status"], "na")

    def test_scope_guard_and_missing_cast_stay_nonpunitive(self):
        self.assertEqual(assess(difficulty=15), [])
        self.assertEqual(assess(encounter=3497), [])
        self.assertEqual(assess(spec=259), [])
        rows = assess(casts=CASTS[:3])
        self.assertEqual(rows[0]["status"], "cand")
        self.assertTrue(all(x["status"] != "miss" for x in rows))

    def test_public_review_information_does_not_change_verdict(self):
        original = {"bossKey": "ulatek",
                    "encounter": {"encounterID": 3492, "difficultyID": 16, "durationSec": 590.4},
                    "checks": [{"key": "heart_1", "status": "observed"}],
                    "observations": {"heartWindows": HEARTS},
                    "verdict": {"primary": "원래 판정 그대로"},
                    "collapseLink": {"status": "unknown"}}
        events = [{"event": "SPELL_CAST_SUCCESS", "spellID": 121471,
                   "sourceName": "테스트도적-테스트서버", "sec": sec} for sec in CASTS]
        result = _append_ulatek_shadow_blades_reference(original, events, source_kind="raw")
        self.assertEqual(result["verdict"]["primary"], "원래 판정 그대로")
        self.assertEqual(result["collapseLink"]["status"], "unknown")
        checks = [x for x in result["checks"] if x["key"].startswith("ulatek_sb_reference_")]
        self.assertEqual(len(checks), 3)
        self.assertEqual([x["referenceStatus"] for x in checks], ["ok", "ok", "cand"])
        self.assertEqual([x["rawStatus"] for x in checks], ["observed", "observed", "observed"])
        self.assertTrue(all(x["informational"] and x["observationOnly"] for x in checks))
        self.assertTrue(all(x["status"] != "failed" for x in checks))
        from live.boss_mechanics.engine import render_review
        self.assertIn("3심장", render_review(result))
        self.assertIn("관측", render_review(result))
        result = _append_ulatek_shadow_blades_reference(result, events, source_kind="raw")
        self.assertEqual(len([x for x in result["checks"] if x["key"].startswith("ulatek_sb_reference_")]), 3)

    def test_other_boss_and_heroic_do_not_change_review(self):
        events = [{"event": "SPELL_CAST_SUCCESS", "spellID": 121471,
                   "sourceName": "테스트도적", "sec": 7.0}]
        for boss, difficulty in [("kithix", 16), ("ulatek", 15)]:
            review = {"bossKey": boss, "encounter": {"encounterID": 3492, "difficultyID": difficulty},
                      "checks": [], "observations": {}}
            result = _append_ulatek_shadow_blades_reference(review, events, source_kind="raw")
            self.assertEqual(result["checks"], [])


if __name__ == "__main__":
    unittest.main()
